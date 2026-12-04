"""FONCTIONNALITÉS du GUI (la logique ; le design est dans gui.py) : relie l'interface (design) aux fonctions de src/library.

Le controller écoute les signaux de la fenêtre (clic, sélection...), appelle
la bibliothèque (Scanner, API, pochettes), puis demande à la fenêtre d'afficher
le résultat avec ses méthodes show_... Il ne dessine aucun widget.
"""
import tempfile
import threading
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from library.api import album_complet, telecharger_image
from library.cover import chemin_cover, enregistrer_cover, extraire_cover
from library.scanner import Scanner

TEMP_COVER = Path(tempfile.gettempdir()) / "music_library_cover_download.jpg"


class Worker(QObject):
    """Lance une fonction dans un thread et renvoie le résultat par un signal.

    Signaux :
        done(object) : émis avec la valeur retournée par la fonction.
        failed(str)  : émis avec le message si la fonction lève une exception.

    Le thread est "daemon" : il ne bloque pas la fermeture de l'application.
    Garder une référence au Worker tant qu'il travaille.
    """

    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fonction, *args):
        super().__init__()
        self.fonction = fonction
        self.args = args

    def start(self):
        """Démarre le travail en arrière-plan."""
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            resultat = self.fonction(*self.args)
        except Exception as erreur:  # noqa: BLE001 : on transmet toute erreur à l'interface
            self.failed.emit(str(erreur))
        else:
            self.done.emit(resultat)


class Controller:
    """Branche les signaux de la fenêtre sur les fonctionnalités.

    Paramètre :
        window : la MainWindow (design). Garder une référence au Controller.
    """

    def __init__(self, window):
        self.window = window
        self.table = window.table
        self.details = window.details

        self.track = None        # morceau sélectionné (dictionnaire de Scanner)
        self.has_cover = False   # une pochette est-elle affichée ?
        self.worker = None       # tâche réseau en cours (garder la référence)
        self.scan_worker = None  # exploration en cours
        self.cache = {}          # (artiste, album) -> infos déjà téléchargées

        window.sidebar.open_folder_button.clicked.connect(self.choose_folder)
        window.table.track_selected.connect(self.on_track_selected)
        window.table.selection_cleared.connect(self.on_selection_cleared)
        window.details.album_info_requested.connect(self.fetch_album_info)

    # ---------- Exploration d'un dossier ----------

    def choose_folder(self):
        """Demande un dossier à l'utilisateur puis lance l'exploration."""
        dossier = self.window.ask_folder()
        if dossier:
            self.scan_folder(dossier)

    def scan_folder(self, dossier):
        """Explore le dossier et ses sous-dossiers sans bloquer la fenêtre."""
        self.table.set_message("Scanning...")
        worker = Worker(Scanner(dossier).scan)
        worker.done.connect(self.table.set_tracks)
        worker.failed.connect(lambda message: self.table.set_message(f"Error: {message}"))
        self.scan_worker = worker
        worker.start()

    # ---------- Morceau sélectionné ----------

    def on_track_selected(self, track):
        """Affiche le morceau sélectionné et sa pochette locale."""
        self.track = track
        self.details.show_track_info(track["title"], f"{track['artist']} - {track['album']}")
        self.details.set_album_button_enabled(True)
        self._load_local_cover()

        infos = self.cache.get(self._album_key(track))
        if infos:
            self.details.show_album(infos)
        else:
            self.details.set_text('Click "Album info" to load the album details and the lyrics.')

    def on_selection_cleared(self):
        """Remet le panneau de détails à zéro (nouveau scan : l'ancien morceau n'existe plus)."""
        self.track = None
        self.has_cover = False
        self.details.show_track_info("No track selected", "")
        self.details.show_placeholder()
        self.details.set_text("")
        self.details.set_album_button_enabled(False)

    @staticmethod
    def _album_key(track):
        return (track["artist"], track["album"])

    def _load_local_cover(self):
        """Pochette du fichier, sinon image déjà enregistrée pour CET album, sinon image par défaut."""
        chemin = self.track["path"]
        album = self.track["album"]
        destination = chemin_cover(chemin, album)  # None si l'album est inconnu

        data = extraire_cover(chemin)
        if data and self.details.show_cover_bytes(data):
            self.has_cover = True
            if destination is not None and not destination.is_file():
                try:
                    enregistrer_cover(data, chemin, album)  # enregistrée dans le dossier de l'album
                except OSError:
                    pass  # dossier en lecture seule : on affiche quand même
            return
        if destination is not None and destination.is_file() and self.details.show_cover_file(destination):
            self.has_cover = True
            return
        self.details.show_placeholder()
        self.has_cover = False

    # ---------- Infos d'album, paroles, pochette téléchargée (API) ----------

    def fetch_album_info(self):
        """Cherche l'album et ses paroles en arrière-plan."""
        track = self.track
        if track is None:
            return
        self.details.set_album_button_enabled(False)
        self.details.set_text("Searching the album and the lyrics... (this can take a few seconds)")

        worker = Worker(album_complet, track["artist"], track["album"], track["title"])
        worker.done.connect(lambda infos: self._on_album_found(infos, track))
        worker.failed.connect(lambda message: self._on_album_error(message, track))
        self.worker = worker
        worker.start()

    def _on_album_found(self, infos, track):
        self.cache[self._album_key(track)] = infos
        if track is not self.track:
            return  # l'utilisateur a changé de morceau entre-temps
        self.details.set_album_button_enabled(True)
        self.details.show_album(infos)

        # Pas de pochette locale : on télécharge celle de l'API, puis on la fait valider
        if not self.has_cover and infos.get("cover_url"):
            worker = Worker(telecharger_image, infos["cover_url"], TEMP_COVER)
            worker.done.connect(lambda path: self._on_cover_downloaded(path, track))
            worker.failed.connect(lambda message: None)  # sans pochette, l'image par défaut reste
            self.worker = worker
            worker.start()

    def _on_album_error(self, message, track):
        if track is not self.track:
            return
        self.details.set_album_button_enabled(True)
        self.details.set_text(f"Error: {message}")

    def _on_cover_downloaded(self, path, track):
        """Affiche la pochette téléchargée, la fait valider, puis l'enregistre."""
        if track is not self.track:
            return
        if not self.details.show_cover_file(path):
            return
        if self.details.ask_cover_validation():
            try:
                enregistrer_cover(Path(path).read_bytes(), track["path"], track["album"])
                self.has_cover = True
            except (OSError, ValueError) as error:
                self.details.show_error(str(error))
        else:
            self.details.show_placeholder()