"""FONCTIONNALITÉS du GUI (la logique ; le design est dans gui.py) : relie l'interface (design) aux fonctions de src/library.

Le controller écoute les signaux de la fenêtre (clic, sélection...), appelle
la bibliothèque (Scanner, API, pochettes), puis demande à la fenêtre d'afficher
le résultat avec ses méthodes show_... Il ne dessine aucun widget.
"""
import tempfile
import threading
from pathlib import Path

import pygame
from PyQt6.QtCore import QObject, pyqtSignal, QTimer, Qt

from cli.cli import format_duration
from library.api import album_complet, telecharger_image
from library.cover import chemin_cover, enregistrer_cover, extraire_cover
from library.metadata import read_metadata
from library.scanner import Scanner
from library.tags import EDITABLE_TAGS, modify_tags
from library.playlist import sauvPlaylist, lirePlaylist
from library.player import LecteurAudio
from library.playlist_player import LecteurPlaylist


TEMP_COVER = Path(tempfile.gettempdir()) / "music_library_cover_download.jpg"


def chercher_playlists(dossier):
    """Retourne les chemins des playlists .xspf du dossier et de ses sous-dossiers."""
    return sorted(str(fichier) for fichier in Path(dossier).rglob("*.xspf"))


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


        self.track = None
        self.audio = LecteurAudio()
        self.playlist_player = LecteurPlaylist()
        self.playlist_player.audio = self.audio
        self.playlist_active = False
        self.playlist_mode = "default"   # "default" : tout le dossier ; "custom" : drag & drop
        self.library_tracks = []         # morceaux du dossier ouvert
        self.dossier = None              # dossier ouvert (on y cherche les playlists)
        self.custom_tracks = []          # playlist personnalisée gardée de côté

        self.position_depart = 0

        self.timer = QTimer()
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.update_progress)

        self.has_cover = False   # une pochette est-elle affichée ?
        self.worker = None       # tâche réseau en cours (garder la référence)
        self.scan_worker = None  # exploration en cours
        self.cache = {}          # (artiste, album) -> infos déjà téléchargées

        window.sidebar.open_folder_button.clicked.connect(self.choose_folder)
        window.table.track_selected.connect(self.on_track_selected)
        window.table.selection_cleared.connect(self.on_selection_cleared)
        window.details.album_info_requested.connect(self.fetch_album_info)
        window.details.edit_tags_requested.connect(self.edit_tags)
        window.playlist.save_button.clicked.connect(self.save_playlist)
        window.playlist.open_button.clicked.connect(self.open_playlist)
        window.playlist.tracks.currentRowChanged.connect(self.on_playlist_track_selected)
        window.playlist.tracks.tracks_changed.connect(self.sync_playlist_player)
        window.playlist.mode_default.clicked.connect(lambda: self.set_playlist_mode("default"))
        window.playlist.mode_custom.clicked.connect(lambda: self.set_playlist_mode("custom"))
        window.playlist.clear_button.clicked.connect(self.clear_playlist)
        window.player.play_toggled.connect(self.toggle_playback)
        window.player.stop_button.clicked.connect(self.stop_playback)
        window.player.seek_requested.connect(self.seek_playback)
        window.player.prev_button.clicked.connect(self.previous_track)
        window.player.next_button.clicked.connect(self.next_track)
        window.playlists_page.playlist_activated.connect(self.play_playlist_file)

    # ---------- Exploration d'un dossier ----------


    def previous_track(self):
        """Lance le morceau précédent."""

        if self.playlist_active:
            ancien_index = self.playlist_player.index_actuel

            self.playlist_player.precedent()

            if self.playlist_player.index_actuel != ancien_index:
                self.afficher_morceau_playlist()
        else:
            self.change_track(-1)

    def next_track(self):
        """Lance le morceau suivant."""

        if self.playlist_active:
            ancien_index = self.playlist_player.index_actuel

            self.playlist_player.suivant()

            if self.playlist_player.terminee:
                self.timer.stop()
                self.window.player.play_button.setChecked(False)
                return

            if self.playlist_player.index_actuel != ancien_index:
                self.afficher_morceau_playlist()
        else:
            self.change_track(1)



    def afficher_morceau_playlist(self):
        """Actualise l'interface avec le morceau courant de la playlist."""

        self.track = self.playlist_player.musiques[
            self.playlist_player.index_actuel
        ]

        self.position_depart = 0

        self.window.player.set_track_duration(self.track["duration"])
        self.window.player.progress_slider.setValue(0)

        self.details.show_track_info(
            self.track["title"],
            f"{self.track['artist']} - {self.track['album']}"
        )

        self.details.show_location(self.track["path"])
        self.details.set_album_button_enabled(True)
        self._load_local_cover()

        self.window.player.play_button.blockSignals(True)
        self.window.player.play_button.setChecked(True)
        self.window.player.play_button.blockSignals(False)

        self.timer.start()


    def change_track(self, direction):
        """Sélectionne et lance le morceau précédent ou suivant."""
        rows = self.table.table.selectionModel().selectedRows()

        if not rows:
            return

        ligne = rows[0].row()
        nouvelle_ligne = ligne + direction

        if nouvelle_ligne < 0 or nouvelle_ligne >= self.table.table.rowCount():
            return

        # Sélectionne le nouveau morceau.
        self.table.table.selectRow(nouvelle_ligne)

        # Lance le nouveau morceau.
        try:
            self.audio.jouer(self.track["path"])
            self.position_depart = 0
            self.window.player.progress_slider.setValue(0)

            self.window.player.play_button.blockSignals(True)
            self.window.player.play_button.setChecked(True)
            self.window.player.play_button.blockSignals(False)

            self.timer.start()

        except Exception as erreur:
            self.window.player.play_button.setChecked(False)
            self.details.show_error(str(erreur))


    def update_progress(self):
        """Met à jour la barre et détecte la fin du morceau."""

        if self.audio.etat_lecture == "lecture" and self.track is not None:

            if self.playlist_active:

                ancien_index = self.playlist_player.index_actuel

                self.playlist_player.verifier_fin()

                if self.playlist_player.index_actuel != ancien_index:
                    self.afficher_morceau_playlist()
                    return

                if self.playlist_player.terminee:
                    self.timer.stop()

                    self.window.player.play_button.blockSignals(True)
                    self.window.player.play_button.setChecked(False)
                    self.window.player.play_button.blockSignals(False)

                    return

            position = pygame.mixer.music.get_pos()

            if position >= 0:
                secondes = self.position_depart + position / 1000
                duree = self.track["duration"]

                if duree > 0:
                    if secondes > duree:
                        secondes = duree

                    progression = int(secondes / duree * 100)

                    if not self.window.player.progress_slider.isSliderDown():
                        self.window.player.progress_slider.setValue(progression)

                    self.window.player.time_label.setText(
                        f"{format_duration(secondes)} / {format_duration(duree)}"
                    )

    def choose_folder(self):
        """Demande un dossier à l'utilisateur puis lance l'exploration."""
        dossier = self.window.ask_folder()
        if dossier:
            self.scan_folder(dossier)

    def scan_folder(self, dossier):
        """Explore le dossier et ses sous-dossiers sans bloquer la fenêtre."""
        self.dossier = dossier
        self.window.playlists_page.set_folder(dossier)
        self.table.set_message("Scanning...")
        worker = Worker(Scanner(dossier).scan)
        worker.done.connect(self.on_library_loaded)
        worker.failed.connect(lambda message: self.table.set_message(f"Error: {message}"))
        self.scan_worker = worker
        worker.start()

    # ---------- Morceau sélectionné ----------

    #creation d un playlist par default
    def on_library_loaded(self, musiques):
        """Remplit le tableau ; en mode "default", la playlist reçoit tout le dossier."""

        self.library_tracks = musiques
        self.table.set_tracks(musiques)
        if self.playlist_mode == "default":
            self.load_playlist(musiques)
        self.refresh_playlists()

    # ---------- Page Playlists ----------

    def refresh_playlists(self):
        """Met à jour la liste des playlists enregistrées dans le dossier ouvert."""
        if self.dossier:
            self.window.playlists_page.set_playlists(chercher_playlists(self.dossier))

    def play_playlist_file(self, chemin):
        """Double-clic sur la page Playlists : ouvre la playlist et la joue."""
        if self.open_playlist_file(chemin):
            self.play_current_track()

    def play_current_track(self):
        """Lance le morceau courant depuis le début et met le bouton lecture à jour."""
        if self.track is None:
            return
        try:
            self.audio.jouer(self.track["path"])
        except Exception as erreur:
            self.details.show_error(str(erreur))
            return
        self.position_depart = 0
        self.window.player.progress_slider.setValue(0)
        self.window.player.play_button.blockSignals(True)
        self.window.player.play_button.setChecked(True)
        self.window.player.play_button.blockSignals(False)
        self.timer.start()

    def load_playlist(self, musiques):
        """Remplace le contenu de la playlist (affichage et lecteur)."""
        self.window.playlist.set_tracks(musiques)
        self.playlist_player.charger(musiques)
        self.playlist_active = bool(musiques)

    def set_playlist_mode(self, mode):
        """Change de mode en gardant la playlist personnalisée de côté."""
        if mode == self.playlist_mode:
            return
        if self.playlist_mode == "custom":
            self.custom_tracks = self.window.playlist.get_tracks()
        self.playlist_mode = mode
        if mode == "default":
            self.load_playlist(self.library_tracks)
        else:
            self.load_playlist(self.custom_tracks)

    def clear_playlist(self):
        """Vide la playlist."""
        self.load_playlist([])

    def sync_playlist_player(self):
        """Met le lecteur à jour après un ajout par glisser-déposer, sans couper la lecture."""
        musiques = self.window.playlist.get_tracks()
        courant = None
        if self.playlist_player.musiques:
            courant = self.playlist_player.musiques[self.playlist_player.index_actuel]["path"]
        self.playlist_player.musiques = musiques
        self.playlist_player.index_actuel = 0
        for index, musique in enumerate(musiques):
            if musique["path"] == courant:
                self.playlist_player.index_actuel = index
        self.playlist_active = bool(musiques)

    def on_track_selected(self, track):
        """Affiche le morceau sélectionné et synchronise la playlist."""

        self.track = track
        if self.playlist_active:

            index_trouve = None

            for index, musique in enumerate(self.playlist_player.musiques):
                if musique["path"] == track["path"]:
                    index_trouve = index
                    break

            if index_trouve is not None:
                self.playlist_player.index_actuel = index_trouve

                self.window.playlist.tracks.setCurrentRow(index_trouve)

            else:
                self.playlist_active = False

        self.window.player.set_track_duration(track["duration"])

        self.details.show_track_info(
            track["title"],
            f"{track['artist']} - {track['album']}"
        )

        self.details.set_album_button_enabled(True)
        self._load_local_cover()

        infos = self.cache.get(self._album_key(track))

        if infos:
            self.details.show_album(infos)
        else:
            self.details.set_text(
                'Click "Album info" to load the album details and the lyrics.'
            )


    def on_playlist_track_selected(self, index):
        """Synchronise la sélection de la playlist avec la bibliothèque."""

        if index < 0:
            return

        item = self.window.playlist.tracks.item(index)
        track = item.data(Qt.ItemDataRole.UserRole)

        if track is None:
            return

        self.playlist_player.index_actuel = index
        self.playlist_active = True

        for ligne in range(self.table.table.rowCount()):

            item_table = self.table.table.item(ligne, 0)
            musique = item_table.data(Qt.ItemDataRole.UserRole)

            if musique["path"] == track["path"]:
                self.table.table.selectRow(ligne)
                return

        self.on_track_selected(track)

    def on_selection_cleared(self):
        """Remet le panneau de détails à zéro (nouveau scan : l'ancien morceau n'existe plus)."""
        self.track = None
        self.has_cover = False
        self.details.show_track_info("No track selected", "")
        self.details.show_placeholder()
        self.details.set_text("")
        self.details.set_album_button_enabled(False)

    def edit_tags(self):
        """Appelée quand l'utilisateur clique sur "Edit tags"."""
        if self.track is None:
            return
        if self.audio.etat_lecture == "lecture":
            self.window.player.play_button.setChecked(False)  # met la musique en pause
        actuels = {}
        for tag in EDITABLE_TAGS:
            valeur = self.track[tag]
            if valeur == "Inconnu":
                valeur = ""
            actuels[tag] = valeur
        nouveaux = self.window.ask_tags(actuels)
        if nouveaux is None:
            return
        changes = {}
        for tag in EDITABLE_TAGS:
            valeur = nouveaux[tag]
            if valeur != "" and valeur != actuels[tag]:
                changes[tag] = valeur
        if len(changes) == 0:
            return

        # Windows bloque un fichier encore ouvert par le lecteur (même en pause ou
        # arrêté) : on referme le lecteur avant d'écrire
        self.stop_playback()
        if pygame.mixer.get_init():
            pygame.mixer.music.unload()

        try:
            modify_tags(self.track["path"], changes)
            self.track = read_metadata(self.track["path"])
        except (FileNotFoundError, ValueError, OSError) as error:
            self.details.show_error(str(error))
            return
        self.table.update_selected(self.track)
        self.details.show_track_info(
            self.track["title"],
            f"{self.track['artist']} - {self.track['album']}"
        )

    def save_playlist(self):
        """Récupère les morceaux et sauvegarde la playlist au format XSPF."""

        # Récupérer les morceaux présents dans la playlist
        musiques = self.window.playlist.get_tracks()

        # Vérifier que la playlist n'est pas vide
        if len(musiques) == 0:
            self.window.show_message(
                "Playlist vide",
                "Ajoutez des morceaux avant de sauvegarder."
            )
            return

        # Demander où enregistrer le fichier
        nom = "default_playlist.xspf" if self.playlist_mode == "default" else "Playlist.xspf"
        if self.dossier:  # proposé dans le dossier ouvert : la page Playlists le retrouvera
            nom = str(Path(self.dossier) / nom)
        chemin = self.window.ask_save_playlist(nom)

        if not chemin:
            return

        # Ajouter l'extension si elle est absente
        if not chemin.lower().endswith(".xspf"):
            chemin = chemin + ".xspf"

        # Utiliser le nom du fichier comme titre de la playlist
        titre = Path(chemin).stem

        try:
            # Appeler la fonction de playlist.py
            sauvPlaylist(musiques, chemin=chemin, titre=titre)


            self.window.show_message(
                "Success",
                "Playlist saved successfully!"
            )
            self.refresh_playlists()

        except Exception as erreur:
            self.details.show_error(str(erreur))


    def open_playlist(self):
        """Bouton "Open playlist" : choisit un fichier XSPF puis l'affiche."""
        chemin = self.window.ask_open_playlist(self.dossier or "")
        if chemin:
            self.open_playlist_file(chemin)

    def open_playlist_file(self, chemin):
        """Charge une playlist XSPF dans le panneau Playlist. Retourne True si réussi."""
        try:
            chemins = lirePlaylist(chemin)

            musiques = []

            for musique in chemins:
                try:
                    musiques.append(read_metadata(musique["path"]))
                except (FileNotFoundError, ValueError, OSError):
                    continue  # morceau déplacé ou supprimé : on garde les autres
            if not musiques:
                raise ValueError("None of the tracks of this playlist can be found.")

            self.playlist_mode = "custom"
            self.window.playlist.mode_custom.setChecked(True)
            self.load_playlist(musiques)
            self.playlist_active = True
            self.playlist_player.index_actuel = 0

            if musiques:
                self.track = musiques[0]
                self.window.player.set_track_duration(self.track["duration"])
                self.details.show_track_info(
                    self.track["title"],
                    f"{self.track['artist']} - {self.track['album']}"
                )
                self.details.show_location(self.track["path"])
                self.details.set_album_button_enabled(True)
                self._load_local_cover()
            return bool(musiques)

        except Exception as erreur:
            self.details.show_error(str(erreur))
            return False
    
    def stop_playback(self):
        """Arrête complètement la lecture du morceau."""
        self.timer.stop()
        self.audio.arreter_lecture()
        self.window.player.play_button.setChecked(False)
        self.window.player.progress_slider.setValue(0)

        if self.track is not None:
            duree = self.track["duration"]
            self.window.player.time_label.setText(
                f"0:00 / {format_duration(duree)}"
            )
        self.position_depart = 0

    def toggle_playback(self, checked):
        """Lance ou met en pause le morceau sélectionné."""
        if self.track is None:
            self.window.player.play_button.setChecked(False)
            self.details.show_error("Sélectionnez un morceau avant de lancer la lecture.")
            return

        try:
            if checked:
                if (self.audio.etat_lecture == "pause"
                        and self.audio.chemin_fichier == self.track["path"]):
                    self.audio.reprendre_lecture()
                else:
                    self.audio.jouer(self.track["path"])
                    self.window.player.progress_slider.setValue(0)
                    self.position_depart = 0
                self.timer.start()

            else:
                self.audio.mettre_en_pause()
                self.timer.stop()

        except Exception as erreur:
            self.timer.stop()
            self.window.player.play_button.setChecked(False)
            self.details.show_error(str(erreur))

    def seek_playback(self, progression):
        """Change la position de lecture selon le curseur."""
        if self.track is None:
            return

        if self.audio.etat_lecture not in ("lecture", "pause"):
            return

        duree = self.track["duration"]

        if duree <= 0:
            return

        nouvelle_position = progression / 100 * duree

        try:
            pygame.mixer.music.play(start=nouvelle_position)

            # Mémorise le nouvel emplacement de départ.
            self.position_depart = nouvelle_position

            if self.audio.etat_lecture == "pause":
                pygame.mixer.music.pause()

            self.window.player.progress_slider.setValue(progression)
            self.window.player.time_label.setText(
                f"{format_duration(nouvelle_position)} / {format_duration(duree)}"
            )

        except pygame.error as erreur:
            self.details.show_error(
                f"Impossible de changer la position : {erreur}"
            )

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