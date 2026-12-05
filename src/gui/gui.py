"""DESIGN du GUI : toute l'interface est dans ce fichier (aucune fonctionnalité).

Contenu : palette et style, icônes, puis les zones de la fenêtre (barre latérale,
tableau des morceaux, panneau de détails, playlist, lecteur) et la fenêtre principale.
Ce fichier n'appelle jamais src/library : les fonctionnalités sont dans controller.py.
Le design émet des signaux (clics, sélection) et expose des méthodes d'affichage
(show_..., set_...) que le controller utilise.

Lancer l'application complète :   python3 src/gui/gui.py
Voir seulement le design :        python3 src/gui/gui.py --design
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PyQt6.QtCore import QPointF, QSize, Qt, pyqtSignal,QMimeData
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap, QPolygonF
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QButtonGroup, QFileDialog, QFrame,
    QHBoxLayout, QHeaderView, QLabel, QListWidget, QMainWindow, QMessageBox,
    QPushButton, QSlider, QTableWidget, QTableWidgetItem, QTextEdit,QListWidgetItem,
    QVBoxLayout, QWidget,QDialog, QDialogButtonBox, QFormLayout, QLineEdit,QMenu
)

from library.metadata import read_metadata




# ======================================================================
# PALETTE ET STYLE (QSS)
# ======================================================================

BG = "#0C090D"        # fond de la fenêtre
CARD = "#0B0A0C"      # cartes et barre latérale
BORDER = "#2E292E"    # bordures fines
ACCENT = "#B58AB0"    # mauve principal
ACCENT_LIGHT = "#E2A9D6"
TEXT = "#FFFFFF"
TEXT_MUTED = "#8E8890"

STYLE = f"""
QMainWindow, #root {{ background: {BG}; }}
QMessageBox, QDialog {{ background: {CARD}; }}
QWidget {{ color: {TEXT}; font-family: 'Poppins', 'Segoe UI', sans-serif; font-size: 13px; }}
QLineEdit {{
    background-color: #1A161B;
    color: #FFFFFF;
    border: 1px solid #8E8890;
    border-radius: 6px;
    padding: 6px;
}}
/* Cartes arrondies */
#card, #sidebar {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 18px;
}}

/* Texte */
QLabel {{ background: transparent; }}
#title {{ font-size: 20px; font-weight: 600; }}
#muted {{ color: {TEXT_MUTED}; }}
#brand {{ font-size: 16px; font-weight: 600; }}
#cardTitle {{ font-size: 15px; font-weight: 600; }}
#cover {{
    background: #1A161B;
    border: 1px dashed {BORDER};
    border-radius: 14px;
    color: {TEXT_MUTED};
}}

/* Boutons en forme de pilule */
QPushButton {{
    background: transparent;
    border: 1px solid {TEXT_MUTED};
    border-radius: 16px;
    padding: 6px 16px;
}}
QPushButton:hover {{ border-color: {ACCENT_LIGHT}; }}
QPushButton#primary {{
    background: {ACCENT};
    border-color: {ACCENT};
    color: #1A1418;
    font-weight: 600;
}}
QPushButton#play {{
    background: {ACCENT};
    border: none;
    border-radius: 20px;
    padding: 0px;
    min-width: 44px; max-width: 44px; min-height: 44px; max-height: 44px;
}}

/* Barre latérale : le bouton coché (page active) est en mauve */
QPushButton#nav {{
    text-align: left;
    padding: 10px 16px;
    border: none;
    border-radius: 14px;
    color: {TEXT_MUTED};
}}
QPushButton#nav:hover {{ color: {TEXT}; }}
QPushButton#nav:checked {{
    color: {TEXT};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8C6A88, stop:1 #1A1418);
}}

/* Modes de la playlist : le mode choisi est en mauve */
QPushButton#mode:checked {{
    background: {ACCENT};
    border-color: {ACCENT};
    color: #1A1418;
    font-weight: 600;
}}

/* Boutons-icônes du lecteur (précédent, suivant) */
QPushButton#iconBtn {{
    border: none;
    border-radius: 18px;
    padding: 0px;
    min-width: 36px; max-width: 36px; min-height: 36px; max-height: 36px;
}}
QPushButton#iconBtn:hover {{ background: #2A2029; }}

/* Tableau */
QTableWidget {{
    background: transparent;
    border: none;
    gridline-color: transparent;
    selection-background-color: #2A2029;
    selection-color: {ACCENT_LIGHT};
    outline: none;
}}
QTableWidget::item {{ padding: 6px; border-bottom: 1px solid {BORDER}; }}
QHeaderView {{ background: transparent; border: none; }}
QTableCornerButton::section {{ background: transparent; border: none; }}
QHeaderView::section {{
    background: transparent;
    color: {TEXT_MUTED};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 6px;
    text-align: left;
}}

QListWidget, QTextEdit {{
    outline: none;
    background: transparent;
    border: none;
    selection-background-color: #2A2029;
}}

/* Menu clic droit */
QMenu {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: #2A2029; color: {ACCENT_LIGHT}; }}

/* Barre de progression */
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    width: 12px; height: 12px; margin: -4px 0;
    background: {ACCENT_LIGHT}; border-radius: 6px;
}}
"""


def make_card(layout):
    """Crée un cadre arrondi (carte) contenant le layout donné."""
    card = QFrame()
    card.setObjectName("card")
    card.setLayout(layout)
    return card


# ======================================================================
# OUTILS
# ======================================================================

def format_duration(seconds):
    """Transforme des secondes en 'minutes:secondes' (ex. 185.4 -> 3:05)."""
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


# ======================================================================
# ICONES
# ======================================================================

def make_icon(kind, color=TEXT):
    """Dessine une icône de lecteur (play, pause, prev, next) sans dépendre d'une police."""
    pix = QPixmap(64, 64)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    if kind == "play":
        painter.drawPolygon(QPolygonF([QPointF(18, 8), QPointF(18, 56), QPointF(56, 32)]))
    elif kind == "pause":
        painter.drawRoundedRect(14, 10, 14, 44, 3, 3)
        painter.drawRoundedRect(36, 10, 14, 44, 3, 3)
    elif kind == "stop":
        painter.drawRoundedRect(14, 14, 36, 36, 3, 3)
    elif kind == "next":
        painter.drawPolygon(QPolygonF([QPointF(10, 10), QPointF(10, 54), QPointF(42, 32)]))
        painter.drawRoundedRect(46, 10, 8, 44, 3, 3)
    elif kind == "prev":
        painter.drawPolygon(QPolygonF([QPointF(54, 10), QPointF(54, 54), QPointF(22, 32)]))
        painter.drawRoundedRect(10, 10, 8, 44, 3, 3)
    painter.end()
    return pix


def icon_button(kind):
    """Bouton rond sans texte, avec une icône (précédent / suivant)."""
    button = QPushButton()
    button.setObjectName("iconBtn")
    button.setIcon(QIcon(make_icon(kind)))
    button.setIconSize(QSize(18, 18))
    return button


# ======================================================================
# BARRE LATERALE
# ======================================================================

class Sidebar(QFrame):
    """Barre latérale : logo et navigation."""

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(210)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(6)

        brand = QLabel("Music Library")
        brand.setObjectName("brand")
        layout.addWidget(brand)
        layout.addSpacing(16)

        # Boutons cochables, un seul actif à la fois (comme des onglets)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for text in ["Library", "Playlists", "Album info"]:
            button = QPushButton(text)
            button.setObjectName("nav")
            button.setCheckable(True)
            self.group.addButton(button)
            layout.addWidget(button)
        self.group.buttons()[0].setChecked(True)

        layout.addStretch()
        self.open_folder_button = QPushButton("Open folder")
        layout.addWidget(self.open_folder_button)


# ======================================================================
# TABLEAU DES MORCEAUX
# ======================================================================

class DurationItem(QTableWidgetItem):
    """Case de durée : affichée en m:ss mais triée sur les secondes."""

    def __lt__(self, other):
        return self.data(Qt.ItemDataRole.UserRole) < other.data(Qt.ItemDataRole.UserRole)

class DraggableTableWidget(QTableWidget):
    """Tableau permettant de glisser des morceaux."""

    def mimeData(self, items):
        """Prépare les données du morceau sélectionné pour le glisser-déposer."""
        rows = self.selectionModel().selectedRows()
        mime = QMimeData()

        if rows:
            row = rows[0].row()
            item = self.item(row, 0)
            musique = item.data(Qt.ItemDataRole.UserRole)

            mime.setText(musique["path"])

        return mime


class DropPlaylistWidget(QListWidget):
    """Liste permettant de recevoir des morceaux par glisser-déposer."""
    tracks_changed = pyqtSignal()  # émis quand un morceau est ajouté par drop

    def dragEnterEvent(self, event):
        """Autorise le glissement d'un morceau vers la playlist."""
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        """Autorise le déplacement du morceau au-dessus de la playlist."""
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        """Récupère le morceau déposé et l'ajoute à la playlist."""
        path = event.mimeData().text()

        if path:
            # Vérifie si le morceau est déjà dans la playlist.
            for index in range(self.count()):
                item = self.item(index)
                musique = item.data(Qt.ItemDataRole.UserRole)

                if musique is not None and musique["path"] == path:
                    event.ignore()
                    return

            if self.count() == 1 and self.item(0).text() == "Drop tracks here":
                self.clear()

            musique = read_metadata(path)
            item = QListWidgetItem(musique["title"])
            item.setData(Qt.ItemDataRole.UserRole, musique)
            self.addItem(item)

            event.acceptProposedAction()
            self.tracks_changed.emit()


    def remove_selected(self):
        """Retire de la playlist le morceau sélectionné (il pourra être rajouté ensuite)."""
        items = [item for item in self.selectedItems()
                 if item.data(Qt.ItemDataRole.UserRole) is not None]
        if not items:
            return

        # Signaux bloqués : sinon le morceau voisin serait sélectionné et affiché tout seul
        self.blockSignals(True)
        for item in items:
            self.takeItem(self.row(item))
        if self.count() == 0:
            self.addItem("Drop tracks here")
        self.blockSignals(False)

        self.tracks_changed.emit()  # le controller met le lecteur à jour

    def keyPressEvent(self, event):
        """La touche Suppr retire le morceau sélectionné."""
        if event.key() == Qt.Key.Key_Delete:
            self.remove_selected()
        else:
            super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        """Clic droit sur un morceau : propose de le retirer de la playlist."""
        item = self.itemAt(event.pos())
        if item is None or item.data(Qt.ItemDataRole.UserRole) is None:
            return  # clic dans le vide ou sur le texte d'aide

        item.setSelected(True)

        menu = QMenu(self)
        retirer = menu.addAction("Remove from playlist")
        if menu.exec(event.globalPos()) == retirer:
            self.remove_selected()

class TrackTable(QFrame):
    """Carte contenant le tableau. Une ligne = un morceau.

    Signal :
        track_selected(dict) : émis quand l'utilisateur sélectionne un morceau,
            avec le dictionnaire complet renvoyé par Scanner (path, title...).
        selection_cleared() : émis quand le tableau est vidé avant un nouveau remplissage.
    """

    HEADERS = ["Title", "Artist", "Album", "Duration", "Format"]
    track_selected = pyqtSignal(dict)
    selection_cleared = pyqtSignal()  # émis quand le tableau est vidé (nouveau scan)

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)

        self.title = QLabel("Tracks")
        self.title.setObjectName("cardTitle")
        layout.addWidget(self.title)

        self.table = DraggableTableWidget(0, len(self.HEADERS))
        self.table.setDragEnabled(True)
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self.table)

    def set_message(self, text):
        """Change le titre de la carte (ex. 'Scanning...')."""
        self.title.setText(text)

    def set_tracks(self, musiques):
        """Remplit le tableau avec la liste de dictionnaires de Scanner.scan()."""
        self.table.setSortingEnabled(False)  # sinon les lignes bougent pendant le remplissage
        # On vide d'abord l'ancienne sélection : sinon la ligne 0 resterait "déjà
        # sélectionnée", selectRow(0) ne changerait rien et le panneau de détails
        # garderait l'ancien morceau.
        self.table.clearSelection()
        self.table.setRowCount(0)
        self.selection_cleared.emit()
        self.table.setRowCount(len(musiques))
        for row, musique in enumerate(musiques):
            values = [musique["title"], musique["artist"], musique["album"],
                      format_duration(musique["duration"]), musique["format"]]
            for column, value in enumerate(values):
                if column == 3:
                    item = DurationItem(value)
                    item.setData(Qt.ItemDataRole.UserRole, musique["duration"])
                else:
                    item = QTableWidgetItem(value)
                if column == 0:
                    # le dictionnaire du morceau est rangé dans la 1re case de la ligne
                    item.setData(Qt.ItemDataRole.UserRole, musique)
                self.table.setItem(row, column, item)
        self.table.setSortingEnabled(True)

        if musiques:
            self.set_message(f"Tracks ({len(musiques)})")
            self.table.selectRow(0)
        else:
            self.set_message("No MP3 or FLAC file found in this folder")

    def _on_selection_changed(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            item = self.table.item(rows[0].row(), 0)
            self.track_selected.emit(item.data(Qt.ItemDataRole.UserRole))

    def update_selected(self, musique):
        rows = self.table.selectionModel().selectedRows()

        if not rows:
            return

        row = rows[0].row()

        self.table.item(row, 0).setText(musique["title"])
        self.table.item(row, 1).setText(musique["artist"])
        self.table.item(row, 2).setText(musique["album"])
# ======================================================================
# PANNEAU DE DETAILS (pochette, infos d'album, paroles)
# ======================================================================

COVER_SIZE = 268


class DetailsPanel(QFrame):
    """Panneau de détails du morceau sélectionné.

    Signaux (émis quand l'utilisateur clique) :
        album_info_requested : bouton "Album info".
        edit_tags_requested : bouton "Edit tags".
    """

    album_info_requested = pyqtSignal()
    edit_tags_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setFixedWidth(300)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        self.cover = QLabel()
        self.cover.setObjectName("cover")
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setFixedSize(COVER_SIZE, COVER_SIZE)
        layout.addWidget(self.cover, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.title = QLabel("No track selected")
        self.title.setObjectName("title")
        self.title.setWordWrap(True)
        layout.addWidget(self.title)
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("muted")
        self.subtitle.setWordWrap(True)
        layout.addWidget(self.subtitle)

        buttons = QHBoxLayout()
        self.edit_button = QPushButton("Edit tags")
        self.edit_button.clicked.connect(self.edit_tags_requested.emit)
        buttons.addWidget(self.edit_button)
        self.album_button = QPushButton("Album info")
        self.album_button.clicked.connect(self.album_info_requested.emit)
        self.album_button.setEnabled(False)
        buttons.addWidget(self.album_button)
        layout.addLayout(buttons)

        self.text = QTextEdit()
        self.text.setReadOnly(True)
        layout.addWidget(self.text)

        self.show_placeholder()

    # ---------- Méthodes d'affichage (appelées par le controller) ----------

    def show_track_info(self, title, subtitle):
        """Affiche le titre et la ligne 'artiste - album'."""
        self.title.setText(title)
        self.subtitle.setText(subtitle)

    def show_cover_bytes(self, data):
        """Affiche une image donnée en octets. Retourne False si elle est invalide."""
        pixmap = QPixmap()
        pixmap.loadFromData(data)
        return self._show_pixmap(pixmap)

    def show_cover_file(self, path):
        """Affiche une image lue dans un fichier. Retourne False si elle est invalide."""
        return self._show_pixmap(QPixmap(str(path)))

    def show_placeholder(self):
        """Affiche l'image par défaut quand il n'y a pas de pochette."""
        self.cover.clear()
        self.cover.setText("No cover")
        self.cover.setStyleSheet("")

    def set_text(self, text):
        """Écrit un texte dans la zone du bas (message, erreur...)."""
        self.text.setPlainText(text)

    def set_album_button_enabled(self, enabled):
        self.album_button.setEnabled(enabled)

    def show_album(self, infos):
        """Écrit les infos de l'album et les paroles de chaque piste."""
        lines = [f"{infos['title']} - {infos['artist']} ({infos['date']})"]
        if infos["genres"]:
            lines.append("Genres: " + ", ".join(infos["genres"]))
        for piste in infos["tracks"]:
            lines.append("")
            lines.append(f"{piste['number']}. {piste['title']} ({format_duration(piste['duration'])})")
            lines.append(piste.get("lyrics") or "(lyrics not available)")
        self.text.setPlainText("\n".join(lines))

    def ask_cover_validation(self):
        """Demande à l'utilisateur de valider la pochette affichée. Retourne True/False."""
        answer = QMessageBox.question(
            self, "Album cover",
            "This cover was downloaded from the internet.\n"
            "Use it and save it in the album folder?",
        )
        return answer == QMessageBox.StandardButton.Yes

    def show_error(self, message):
        """Affiche une fenêtre d'erreur."""
        QMessageBox.warning(self, "Error", message)

    def _show_pixmap(self, pixmap):
        if pixmap.isNull():
            return False
        self.cover.setPixmap(pixmap.scaled(
            COVER_SIZE, COVER_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        self.cover.setStyleSheet("border: none;")
        return True


# ======================================================================
# PLAYLIST
# ======================================================================

class PlaylistPanel(QFrame):
    """Zone de la playlist (cible du drag and drop)."""

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setFixedHeight(170)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)

        header = QHBoxLayout()
        title = QLabel("Playlist")
        title.setObjectName("cardTitle")
        header.addWidget(title)
        header.addStretch()

        # deux modes : playlist par défaut (tout un dossier) ou personnalisée (drag & drop)
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.mode_default = QPushButton("Default")
        self.mode_custom = QPushButton("Custom")
        for bouton in (self.mode_default, self.mode_custom):
            bouton.setCheckable(True)
            bouton.setObjectName("mode")
            self.mode_group.addButton(bouton)
            header.addWidget(bouton)
        self.mode_default.setChecked(True)

        self.clear_button = QPushButton("Clear")
        header.addWidget(self.clear_button)


        self.open_button = QPushButton("Open playlist")
        header.addWidget(self.open_button)

        self.save_button = QPushButton("Save playlist")
        self.save_button.setObjectName("primary")
        header.addWidget(self.save_button)
        layout.addLayout(header)

        self.tracks = DropPlaylistWidget()
        self.tracks.setAcceptDrops(True)
        self.tracks.setDragDropMode(
            QAbstractItemView.DragDropMode.DropOnly
        )
        self.tracks.addItem("Drop tracks here")
        layout.addWidget(self.tracks)

    def get_tracks(self):
        """Retourne la liste des morceaux présents dans la playlist."""
        musiques = []

        for index in range(self.tracks.count()):
            item = self.tracks.item(index)
            musique = item.data(Qt.ItemDataRole.UserRole)

            if musique is not None:
                musiques.append(musique)

        return musiques


    def set_tracks(self, musiques):
        """Affiche les morceaux reçus dans la liste de lecture."""

        self.tracks.clear()

        for musique in musiques:
            item = QListWidgetItem(musique["title"])
            item.setData(Qt.ItemDataRole.UserRole, musique)
            self.tracks.addItem(item)

        if not musiques:
            self.tracks.addItem("Drop tracks here")
# ======================================================================
# BARRE DE LECTURE
# ======================================================================

class PlayerBar(QFrame):
    """Barre de lecture style YouTube : progression au-dessus, contrôles dessous."""

    play_toggled = pyqtSignal(bool)
    seek_requested = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.setFixedHeight(92)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 12, 20, 10)
        layout.setSpacing(4)

        # Ligne du haut : barre de progression sur toute la largeur
        self.progress_slider = QSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setRange(0, 100)
        self.progress_slider.setValue(0)
        self.progress_slider.setTracking(False)

        self.progress_slider.sliderReleased.connect(
            lambda: self.seek_requested.emit(self.progress_slider.value())
        )

        layout.addWidget(self.progress_slider)

        # Ligne du bas : temps à gauche, contrôles au centre, vide à droite.
        # Les deux côtés ont le même poids (stretch=1), donc le centre reste centré.
        controls = QHBoxLayout()
        controls.setSpacing(0)

        self.time_label = QLabel("0:00 / 0:00")
        self.time_label.setObjectName("muted")
        controls.addWidget(self.time_label, stretch=1)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.prev_button = icon_button("prev")
        buttons.addWidget(self.prev_button)

        # Bouton lecture/pause : cochable, l'icône change selon l'état
        self.play_button = QPushButton()
        play = self.play_button
        play.setIconSize(QSize(18, 18))
        play.toggled.connect(self.play_toggled.emit)
        play.setObjectName("play")
        play.setCheckable(True)
        icon = QIcon()
        icon.addPixmap(make_icon("play", "#1A1418"), QIcon.Mode.Normal, QIcon.State.Off)
        icon.addPixmap(make_icon("pause", "#1A1418"), QIcon.Mode.Normal, QIcon.State.On)
        play.setIcon(icon)
        play.setIconSize(QSize(18, 18))
        buttons.addWidget(play)

        self.stop_button = icon_button("stop")
        buttons.addWidget(self.stop_button)

        self.next_button = icon_button("next")
        buttons.addWidget(self.next_button)
        controls.addLayout(buttons)

        controls.addStretch(1)
        layout.addLayout(controls)

    def set_track_duration(self, duration):
        """Affiche la durée totale du morceau."""
        self.time_label.setText(f"0:00 / {format_duration(duration)}")

class TagEditDialog(QDialog):
    """Petite fenêtre avec un champ par tag. values() renvoie le texte des champs."""

    LABELS = {"title": "Title", "artist": "Artist", "album": "Album",
              "date": "Date", "genre": "Genre", "tracknumber": "Track number"}

    def __init__(self, parent, values):
        super().__init__(parent)
        self.setWindowTitle("Edit tags")
        self.fields = {}
        form = QFormLayout(self)
        for tag, label in self.LABELS.items():
            field = QLineEdit(values.get(tag, ""))
            self.fields[tag] = field
            form.addRow(label, field)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self):
        return {tag: field.text().strip() for tag, field in self.fields.items()}

# ======================================================================
# FENETRE PRINCIPALE
# ======================================================================

class MainWindow(QMainWindow):
    """Fenêtre principale : place les zones. Le controller les relie à la bibliothèque."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Music Library")
        self.resize(1180, 740)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        self.sidebar = Sidebar()
        self.table = TrackTable()
        self.details = DetailsPanel()
        self.playlist = PlaylistPanel()
        self.player = PlayerBar()

        outer = QHBoxLayout(root)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.setSpacing(14)
        outer.addWidget(self.sidebar)

        center = QVBoxLayout()
        center.setSpacing(14)
        center.addWidget(self.table, stretch=1)
        center.addWidget(self.playlist)

        top = QHBoxLayout()
        top.setSpacing(14)
        top.addLayout(center, stretch=1)
        top.addWidget(self.details)

        right = QVBoxLayout()
        right.setSpacing(14)
        right.addLayout(top, stretch=1)
        right.addWidget(self.player)
        outer.addLayout(right, stretch=1)

        # Pas de rectangle pointillé de focus quand on clique sur un bouton
        for button in self.findChildren(QPushButton):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def ask_folder(self):
        """Ouvre la fenêtre de choix de dossier. Retourne le chemin, ou "" si annulé."""
        return QFileDialog.getExistingDirectory(self, "Choose a music folder")

    def ask_save_playlist(self, nom="Playlist.xspf"):
        """Demande à l'utilisateur où enregistrer la playlist (nom proposé : nom)."""
        chemin, _ = QFileDialog.getSaveFileName(
            self,
            "Save playlist",
            nom,
            "XSPF playlist (*.xspf)"
        )

        return chemin


    def ask_open_playlist(self):
        """Demande à l'utilisateur de choisir une playlist XSPF."""

        chemin, _ = QFileDialog.getOpenFileName(
            self,
            "Open playlist",
            "",
            "XSPF playlist (*.xspf)"
        )

        return chemin



    def show_message(self, titre, message):
        """Affiche un message d'information."""
        QMessageBox.information(self, titre, message)

    def ask_tags(self, values):
        """Ouvre la fenêtre d'édition. Retourne le dictionnaire saisi, ou None si annulé."""
        dialog = TagEditDialog(self, values)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog.values()
        return None


def create_window(with_logic=True):
    """Crée l'application et la fenêtre. Branche le controller si with_logic est vrai.

    Retourne (app, window, controller) ; controller vaut None sans les fonctionnalités.
    """
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = MainWindow()
    controller = None
    if with_logic:
        # Permet d'importer le dossier src/library depuis src/gui
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from controller import Controller
        controller = Controller(window)  # garder la référence
    else:
        # Aperçu du design seul : données d'exemple
        window.table.set_tracks([
            {"title": "Title one", "artist": "Artist A", "album": "Album X", "duration": 221, "format": "MP3"},
            {"title": "Title two", "artist": "Artist A", "album": "Album X", "duration": 206, "format": "FLAC"},
            {"title": "Title three", "artist": "Artist B", "album": "Album Y", "duration": 242, "format": "MP3"},
        ])
        window.details.show_track_info("Title one", "Artist A - Album X")
        window.details.set_text("Lyrics and album info will appear here.")
    return app, window, controller


def main():
    app, window, controller = create_window(with_logic="--design" not in sys.argv)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()