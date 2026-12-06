"""DESIGN du GUI : toute l'interface est dans ce fichier (aucune fonctionnalité).

Contenu : palette et style, icônes, puis les zones de la fenêtre (barre latérale,
tableau des morceaux, panneau de détails, playlist, lecteur), les trois pages
(Library, Playlists, Album info) et la fenêtre principale.
Ce fichier n'appelle pas src/library (seule exception : le glisser-déposer lit les
métadonnées du morceau déposé) : les fonctionnalités sont dans controller.py.
Le design émet des signaux (clics, sélection) et expose des méthodes d'affichage
(show_..., set_...) que le controller utilise.

Lancer l'application complète :   python3 src/gui/gui.py
Voir seulement le design :        python3 src/gui/gui.py --design
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PyQt6.QtCore import QMimeData, QPointF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPixmap, QPolygonF
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QButtonGroup, QDialog, QDialogButtonBox,
    QFileDialog, QFormLayout, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMainWindow, QMenu, QMessageBox, QPushButton,
    QSlider, QStackedWidget, QStyle, QTableWidget, QTableWidgetItem, QTextEdit,
    QVBoxLayout, QWidget,
)

from library.metadata import read_metadata


# ======================================================================
# PALETTE ET STYLE (QSS)
# ======================================================================

BG = "#0C090D"        # fond de la fenêtre
CARD = "#0B0A0C"      # cartes et barre latérale
SOFT = "#1A161B"      # fonds légèrement éclaircis (statistiques, pochette vide)
BORDER = "#2E292E"    # bordures fines
ACCENT = "#B58AB0"    # mauve principal
ACCENT_LIGHT = "#E2A9D6"
SELECTION = "#2A2029"
TEXT = "#FFFFFF"
TEXT_MUTED = "#8E8890"

STYLE = f"""
QMainWindow, #root {{ background: {BG}; }}
QMessageBox, QDialog {{ background: {CARD}; }}
QWidget {{ color: {TEXT}; font-family: 'Poppins', 'Segoe UI', sans-serif; font-size: 13px; }}
QLineEdit {{
    background-color: {SOFT};
    color: {TEXT};
    border: 1px solid {TEXT_MUTED};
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
#bigTitle {{ font-size: 26px; font-weight: 700; }}
#muted {{ color: {TEXT_MUTED}; }}
#small {{ color: {TEXT_MUTED}; font-size: 11px; }}
#accent {{ color: {ACCENT_LIGHT}; }}
#brand {{ font-size: 16px; font-weight: 600; }}
#cardTitle {{ font-size: 15px; font-weight: 600; }}
#section {{ color: {ACCENT}; font-size: 11px; font-weight: 700; letter-spacing: 1px; }}
#empty {{ color: {TEXT_MUTED}; font-size: 14px; }}
#cover {{
    background: {SOFT};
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
QPushButton:disabled {{ color: {TEXT_MUTED}; border-color: {BORDER}; }}
QPushButton#primary {{
    background: {ACCENT};
    border-color: {ACCENT};
    color: #1A1418;
    font-weight: 600;
}}
QPushButton#primary:disabled {{ background: {SELECTION}; border-color: {SELECTION}; color: {TEXT_MUTED}; }}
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
QPushButton#iconBtn:hover {{ background: {SELECTION}; }}

/* Tableau */
QTableWidget {{
    background: transparent;
    border: none;
    gridline-color: transparent;
    selection-background-color: {SELECTION};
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
    selection-background-color: {SELECTION};
}}
QListWidget::item {{ padding: 6px 8px; border-radius: 8px; }}
QListWidget::item:selected {{ background: {SELECTION}; color: {ACCENT_LIGHT}; }}
QListWidget#playlists::item {{ padding: 10px 12px; border-bottom: 1px solid {BORDER}; border-radius: 0px; }}
QListWidget#playlists::item:selected {{ background: {SELECTION}; border-radius: 10px; }}
QTextEdit#lyrics {{ font-size: 14px; }}

/* Barres de défilement fines */
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 4px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {BORDER}; border-radius: 4px; min-width: 24px; }}
QScrollBar::handle:horizontal:hover {{ background: {ACCENT}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0px; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}

/* Menu clic droit */
QMenu {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 4px;
}}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {SELECTION}; color: {ACCENT_LIGHT}; }}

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


def make_label(text="", name=None, wrap=False):
    """Crée un QLabel avec un style (objectName) et, si besoin, le retour à la ligne."""
    label = QLabel(text)
    if name:
        label.setObjectName(name)
    label.setWordWrap(wrap)
    return label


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
    elif kind == "library":   # trois barres verticales (étagère de disques)
        painter.drawRoundedRect(10, 12, 9, 42, 3, 3)
        painter.drawRoundedRect(25, 12, 9, 42, 3, 3)
        painter.drawPolygon(QPolygonF([QPointF(40, 16), QPointF(48, 13), QPointF(58, 50), QPointF(50, 53)]))
    elif kind == "playlist":  # trois lignes et une note
        painter.drawRoundedRect(8, 12, 34, 7, 3, 3)
        painter.drawRoundedRect(8, 27, 34, 7, 3, 3)
        painter.drawRoundedRect(8, 42, 20, 7, 3, 3)
        painter.drawEllipse(36, 40, 14, 12)
        painter.drawRoundedRect(46, 14, 5, 34, 2, 2)
    elif kind == "album":     # disque avec un trou au centre
        painter.drawEllipse(6, 6, 52, 52)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        painter.drawEllipse(26, 26, 12, 12)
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
# BARRE LATERALE : navigation entre les pages
# ======================================================================

class Sidebar(QFrame):
    """Barre latérale : logo, navigation entre les 3 pages, ouverture de dossier.

    Signal :
        page_requested(int) : 0 = Library, 1 = Playlists, 2 = Album info.
    """

    PAGES = [("Library", "library"), ("Playlists", "playlist"), ("Album info", "album")]
    page_requested = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(210)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 20, 16, 20)
        layout.setSpacing(6)

        layout.addWidget(make_label("Music Library", "brand"))
        layout.addSpacing(16)

        # Boutons cochables, un seul actif à la fois (comme des onglets)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        for index, (text, icon) in enumerate(self.PAGES):
            button = QPushButton(text)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setIcon(self._nav_icon(icon))
            button.setIconSize(QSize(16, 16))
            self.group.addButton(button, index)
            layout.addWidget(button)
        self.group.button(0).setChecked(True)
        self.group.idClicked.connect(self.page_requested.emit)

        layout.addStretch()
        self.open_folder_button = QPushButton("Open folder")
        self.open_folder_button.setObjectName("primary")
        layout.addWidget(self.open_folder_button)

    @staticmethod
    def _nav_icon(kind):
        """Icône grise au repos, blanche sur la page active."""
        icon = QIcon()
        icon.addPixmap(make_icon(kind, TEXT_MUTED), QIcon.Mode.Normal, QIcon.State.Off)
        icon.addPixmap(make_icon(kind, TEXT), QIcon.Mode.Normal, QIcon.State.On)
        return icon

    def set_page(self, index):
        """Coche le bouton de la page affichée (sans émettre de signal)."""
        self.group.button(index).setChecked(True)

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
            musique = self.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
            mime.setText(musique["path"])
        return mime


class DropPlaylistWidget(QListWidget):
    """Liste permettant de recevoir des morceaux par glisser-déposer."""
    tracks_changed = pyqtSignal()  # émis quand un morceau est ajouté ou retiré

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
        if not path:
            return

        # Vérifie si le morceau est déjà dans la playlist.
        for index in range(self.count()):
            musique = self.item(index).data(Qt.ItemDataRole.UserRole)
            if musique is not None and musique["path"] == path:
                event.ignore()
                return

        # Un fichier illisible ou qui n'est pas de la musique est simplement refusé
        try:
            musique = read_metadata(path)
        except (FileNotFoundError, ValueError, OSError):
            event.ignore()
            return

        if self.count() == 1 and self.item(0).text() == "Drop tracks here":
            self.clear()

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

    Signaux :
        track_selected(dict) : émis quand l'utilisateur sélectionne un morceau,
            avec le dictionnaire complet renvoyé par Scanner (path, title...).
        selection_cleared() : émis quand le tableau est vidé avant un nouveau remplissage.
    """

    HEADERS = ["Title", "Artist", "Album", "Duration", "Format"]
    track_selected = pyqtSignal(dict)
    selection_cleared = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)

        header = QHBoxLayout()
        self.title = make_label("Tracks", "cardTitle")
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(make_label("Drag a track to the playlist ↓", "small"))
        layout.addLayout(header)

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
                item.setToolTip(musique["path"])  # emplacement visible au survol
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
        """Rafraîchit la ligne sélectionnée après une modification des tags."""
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return
        row = rows[0].row()
        self.table.item(row, 0).setText(musique["title"])
        self.table.item(row, 0).setData(Qt.ItemDataRole.UserRole, musique)
        self.table.item(row, 1).setText(musique["artist"])
        self.table.item(row, 2).setText(musique["album"])


# ======================================================================
# PANNEAU DE DETAILS (morceau sélectionné)
# ======================================================================

COVER_SIZE = 268


class DetailsPanel(QFrame):
    """Panneau de détails du morceau sélectionné (page Library).

    Signaux émis quand l'utilisateur clique :
        album_info_requested : bouton "Album info".
        edit_tags_requested : bouton "Edit tags".
    Signaux internes au design (la page Album info recopie ce panneau) :
        cover_changed(QPixmap) : nouvelle pochette (pixmap vide = pas de pochette).
        info_changed(str, str) : nouveau titre et sous-titre.
        album_loaded(dict) : infos complètes de l'album reçues.
        message_changed(str) : message à afficher (recherche en cours, erreur...).
        album_enabled_changed(bool) : bouton "Album info" activé ou non.
    """

    album_info_requested = pyqtSignal()
    edit_tags_requested = pyqtSignal()
    cover_changed = pyqtSignal(QPixmap)
    info_changed = pyqtSignal(str, str)
    album_loaded = pyqtSignal(dict)
    message_changed = pyqtSignal(str)
    album_enabled_changed = pyqtSignal(bool)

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

        self.title = make_label("No track selected", "title", wrap=True)
        layout.addWidget(self.title)
        self.subtitle = make_label("", "muted", wrap=True)
        layout.addWidget(self.subtitle)
        self.location = make_label("", "small")  # emplacement du fichier
        layout.addWidget(self.location)

        buttons = QHBoxLayout()
        self.edit_button = QPushButton("Edit tags")
        self.edit_button.clicked.connect(self.edit_tags_requested.emit)
        buttons.addWidget(self.edit_button)
        self.album_button = QPushButton("Album info")
        self.album_button.clicked.connect(self.album_info_requested.emit)
        self.album_button.setEnabled(False)
        buttons.addWidget(self.album_button)
        layout.addLayout(buttons)

        # Petit message d'état ; le détail de l'album est sur la page "Album info"
        self.text = make_label("", "muted", wrap=True)
        self.text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.text)
        layout.addStretch()

        self.show_placeholder()

    # ---------- Méthodes d'affichage (appelées par le controller) ----------

    def show_track_info(self, title, subtitle):
        """Affiche le titre et la ligne 'artiste - album'."""
        self.title.setText(title)
        self.subtitle.setText(subtitle)
        self.info_changed.emit(title, subtitle)

    def show_location(self, path):
        """Affiche l'emplacement du fichier (raccourci au milieu, complet au survol)."""
        metrics = QFontMetrics(self.location.font())
        self.location.setText(metrics.elidedText(path, Qt.TextElideMode.ElideMiddle, COVER_SIZE))
        self.location.setToolTip(path)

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
        self.cover_changed.emit(QPixmap())

    def set_text(self, text):
        """Affiche un message (recherche en cours, erreur...) ici et sur la page Album info."""
        self.text.setText(text)
        self.message_changed.emit(text)

    def set_album_button_enabled(self, enabled):
        self.album_button.setEnabled(enabled)
        self.album_enabled_changed.emit(enabled)

    def show_album(self, infos):
        """Résumé ici ; le détail (pistes, paroles) est affiché sur la page Album info."""
        self.text.setText(f"{infos['title']} ({infos['date']})\n"
                          "Details and lyrics on the Album info page.")
        self.album_loaded.emit(infos)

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
        self.cover_changed.emit(pixmap)  # pixmap d'origine : nette en grand
        return True


# ======================================================================
# PLAYLIST (page Library)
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
        header.addWidget(make_label("Playlist", "cardTitle"))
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
        self.tracks.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.tracks.addItem("Drop tracks here")
        layout.addWidget(self.tracks)

    def get_tracks(self):
        """Retourne la liste des morceaux présents dans la playlist."""
        musiques = []
        for index in range(self.tracks.count()):
            musique = self.tracks.item(index).data(Qt.ItemDataRole.UserRole)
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
# PAGE PLAYLISTS : playlists enregistrées dans le dossier ouvert
# ======================================================================

class PlaylistsPage(QFrame):
    """Liste des playlists (.xspf) enregistrées dans le dossier ouvert.

    Signal :
        playlist_activated(str) : double-clic sur une playlist (chemin du .xspf).
    """

    playlist_activated = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(10)

        layout.addWidget(make_label("Saved playlists", "bigTitle"))
        self.subtitle = make_label("Open a folder to see its playlists", "muted")
        layout.addWidget(self.subtitle)

        self.list = QListWidget()
        self.list.setObjectName("playlists")
        self.list.itemDoubleClicked.connect(self._on_double_click)
        layout.addWidget(self.list, stretch=1)
        layout.addWidget(make_label("Double-click a playlist to open and play it.", "small"))

    # ---------- Méthodes d'affichage (appelées par le controller) ----------

    def set_folder(self, dossier):
        """Indique le dossier dans lequel les playlists sont cherchées."""
        self.subtitle.setText(f"In {dossier}")

    def _on_double_click(self, item):
        chemin = item.data(Qt.ItemDataRole.UserRole)
        if chemin:  # le message "No playlist..." n'a pas de chemin
            self.playlist_activated.emit(chemin)

    def set_playlists(self, chemins):
        """Affiche le nom de chaque playlist trouvée (chemin rangé dans l'élément)."""
        self.list.clear()
        for chemin in chemins:
            item = QListWidgetItem(Path(chemin).stem)
            item.setData(Qt.ItemDataRole.UserRole, chemin)
            self.list.addItem(item)
        if not chemins:
            self.list.addItem("No playlist in this folder yet. Save one from the Library page.")


# ======================================================================
# PAGE ALBUM INFO : grande pochette, pistes et paroles
# ======================================================================

ALBUM_COVER_SIZE = 300


class AlbumPage(QFrame):
    """Infos complètes de l'album du morceau sélectionné.

    Remplie automatiquement à partir du panneau de détails (voir MainWindow).
    Signal :
        load_requested : bouton "Load album info".
    """

    load_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        self.track_title = ""
        self.album = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(28)

        # Colonne de gauche : pochette et identité de l'album
        left = QVBoxLayout()
        left.setSpacing(8)
        self.cover = QLabel("No cover")
        self.cover.setObjectName("cover")
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setFixedSize(ALBUM_COVER_SIZE, ALBUM_COVER_SIZE)
        left.addWidget(self.cover)
        left.addSpacing(6)
        self.kicker = make_label("SELECTED TRACK", "section")
        left.addWidget(self.kicker)
        self.title = make_label("No track selected", "bigTitle", wrap=True)
        left.addWidget(self.title)
        self.subtitle = make_label("", "muted", wrap=True)
        left.addWidget(self.subtitle)
        self.meta = make_label("", "accent", wrap=True)
        left.addWidget(self.meta)
        left.addStretch()
        self.load_button = QPushButton("Load album info and lyrics")
        self.load_button.setObjectName("primary")
        self.load_button.setEnabled(False)
        self.load_button.clicked.connect(self.load_requested.emit)
        left.addWidget(self.load_button)
        holder = QWidget()
        holder.setLayout(left)
        holder.setFixedWidth(ALBUM_COVER_SIZE)
        layout.addWidget(holder)

        # Colonne de droite : message, ou pistes + paroles
        self.stack = QStackedWidget()
        self.message = make_label('Select a track, then click "Album info".', "empty", wrap=True)
        self.message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(self.message)

        content = QWidget()
        right = QVBoxLayout(content)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(8)
        right.addWidget(make_label("TRACKS", "section"))
        self.tracks = QListWidget()
        self.tracks.currentRowChanged.connect(self._show_lyrics)
        right.addWidget(self.tracks, stretch=2)
        right.addSpacing(6)
        self.lyrics_title = make_label("LYRICS", "section")
        right.addWidget(self.lyrics_title)
        self.lyrics = QTextEdit()
        self.lyrics.setObjectName("lyrics")
        self.lyrics.setReadOnly(True)
        right.addWidget(self.lyrics, stretch=3)
        self.stack.addWidget(content)
        layout.addWidget(self.stack, stretch=1)

    # ---------- Recopie du panneau de détails ----------

    def set_cover(self, pixmap):
        if pixmap.isNull():
            self.cover.clear()
            self.cover.setText("No cover")
            self.cover.setStyleSheet("")
            return
        self.cover.setPixmap(pixmap.scaled(
            ALBUM_COVER_SIZE, ALBUM_COVER_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        self.cover.setStyleSheet("border: none;")

    def set_track_info(self, title, subtitle):
        """Nouveau morceau sélectionné : on repart de ses propres infos."""
        self.track_title = title
        self.album = None
        self.kicker.setText("SELECTED TRACK")
        self.title.setText(title)
        self.subtitle.setText(subtitle)
        self.meta.setText("")

    def show_message(self, text):
        self.message.setText(text)
        self.stack.setCurrentWidget(self.message)

    def show_album(self, infos):
        """Affiche l'album : en-tête, pistes, et les paroles de la piste choisie."""
        self.album = infos
        self.kicker.setText("ALBUM")
        self.title.setText(infos["title"])
        self.subtitle.setText(infos["artist"])
        meta = [str(infos["date"])] if infos.get("date") else []
        if infos.get("genres"):
            meta.append(", ".join(infos["genres"]))
        self.meta.setText(" · ".join(meta))

        self.tracks.clear()
        courant = 0
        for index, piste in enumerate(infos["tracks"]):
            self.tracks.addItem(f"{piste['number']}.  {piste['title']}   "
                                f"{format_duration(piste['duration'])}")
            if piste["title"].strip().lower() == self.track_title.strip().lower():
                courant = index
        self.stack.setCurrentIndex(1)
        if infos["tracks"]:
            self.tracks.setCurrentRow(courant)  # paroles du morceau sélectionné en premier

    def _show_lyrics(self, row):
        if self.album is None or row < 0:
            return
        piste = self.album["tracks"][row]
        self.lyrics_title.setText(f"LYRICS · {piste['title'].upper()}")
        self.lyrics.setPlainText(piste.get("lyrics") or "Lyrics not available for this track.")


# ======================================================================
# BARRE DE LECTURE
# ======================================================================

class SeekSlider(QSlider):
    """Barre de progression : cliquer ou glisser place le curseur sous la souris.

    Signal :
        seek(int) : émis au relâchement de la souris, avec la position choisie (0 à 100).
    """

    seek = pyqtSignal(int)

    def _suivre_souris(self, event):
        self.setSliderDown(True)  # le controller ne bouge plus la barre pendant le geste
        x = int(event.position().x())
        self.setValue(QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), x, self.width()))

    def mousePressEvent(self, event):
        self._suivre_souris(event)

    def mouseMoveEvent(self, event):
        self._suivre_souris(event)

    def mouseReleaseEvent(self, event):
        self._suivre_souris(event)
        self.setSliderDown(False)
        self.seek.emit(self.value())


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
        self.progress_slider = SeekSlider(Qt.Orientation.Horizontal)
        self.progress_slider.setRange(0, 100)
        self.progress_slider.setValue(0)
        self.progress_slider.seek.connect(self.seek_requested.emit)
        layout.addWidget(self.progress_slider)

        # Ligne du bas : temps à gauche, contrôles au centre, morceau en cours à droite.
        # Les deux côtés ont le même poids (stretch=1), donc le centre reste centré.
        controls = QHBoxLayout()
        controls.setSpacing(0)

        self.time_label = make_label("0:00 / 0:00", "muted")
        controls.addWidget(self.time_label, stretch=1)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.prev_button = icon_button("prev")
        buttons.addWidget(self.prev_button)

        # Bouton lecture/pause : cochable, l'icône change selon l'état
        self.play_button = QPushButton()
        play = self.play_button
        play.setObjectName("play")
        play.setCheckable(True)
        icon = QIcon()
        icon.addPixmap(make_icon("play", "#1A1418"), QIcon.Mode.Normal, QIcon.State.Off)
        icon.addPixmap(make_icon("pause", "#1A1418"), QIcon.Mode.Normal, QIcon.State.On)
        play.setIcon(icon)
        play.setIconSize(QSize(18, 18))
        play.toggled.connect(self.play_toggled.emit)
        buttons.addWidget(play)

        self.stop_button = icon_button("stop")
        buttons.addWidget(self.stop_button)
        self.next_button = icon_button("next")
        buttons.addWidget(self.next_button)
        controls.addLayout(buttons)

        self.now_playing = make_label("", "muted")
        self.now_playing.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        controls.addWidget(self.now_playing, stretch=1)
        layout.addLayout(controls)

    def set_track_duration(self, duration):
        """Affiche la durée totale du morceau."""
        self.time_label.setText(f"0:00 / {format_duration(duration)}")

    def set_now_playing(self, title, subtitle):
        """Rappelle à droite le morceau chargé dans le lecteur."""
        if not subtitle:  # aucun morceau sélectionné
            self.now_playing.setText("")
            return
        texte = f"{title}  ·  {subtitle.split(' - ')[0]}"
        metrics = QFontMetrics(self.now_playing.font())
        self.now_playing.setText(metrics.elidedText(texte, Qt.TextElideMode.ElideRight, 260))


# ======================================================================
# FENETRE D'EDITION DES TAGS
# ======================================================================

class TagEditDialog(QDialog):
    """Petite fenêtre avec un champ par tag. values() renvoie le texte des champs."""

    LABELS = {"title": "Title", "artist": "Artist", "album": "Album",
              "date": "Date", "genre": "Genre", "tracknumber": "Track number"}

    def __init__(self, parent, values):
        super().__init__(parent)
        self.setWindowTitle("Edit tags")
        self.setMinimumWidth(380)
        self.fields = {}
        form = QFormLayout(self)
        form.setSpacing(10)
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
    """Fenêtre principale : barre latérale + 3 pages + lecteur toujours visible.

    Pages (window.pages) : 0 = Library, 1 = Playlists, 2 = Album info.
    Le controller relie les zones à la bibliothèque ; les liaisons ci-dessous ne
    concernent que l'affichage (changer de page, recopier la pochette...).
    """

    LIBRARY, PLAYLISTS, ALBUM = 0, 1, 2

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Music Library")
        self.resize(1180, 740)
        self.setMinimumSize(1080, 680)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        self.sidebar = Sidebar()
        self.table = TrackTable()
        self.details = DetailsPanel()
        self.playlist = PlaylistPanel()
        self.player = PlayerBar()
        self.playlists_page = PlaylistsPage()
        self.album_page = AlbumPage()

        # Page 0 : Library (tableau + playlist à gauche, détails à droite)
        library_page = QWidget()
        top = QHBoxLayout(library_page)
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(14)
        center = QVBoxLayout()
        center.setSpacing(14)
        center.addWidget(self.table, stretch=1)
        center.addWidget(self.playlist)
        top.addLayout(center, stretch=1)
        top.addWidget(self.details)

        self.pages = QStackedWidget()
        self.pages.addWidget(library_page)
        self.pages.addWidget(self.playlists_page)
        self.pages.addWidget(self.album_page)

        outer = QHBoxLayout(root)
        outer.setContentsMargins(16, 16, 16, 16)
        outer.setSpacing(14)
        outer.addWidget(self.sidebar)
        right = QVBoxLayout()
        right.setSpacing(14)
        right.addWidget(self.pages, stretch=1)
        right.addWidget(self.player)
        outer.addLayout(right, stretch=1)

        # --- Liaisons purement visuelles ---
        self.sidebar.page_requested.connect(self.pages.setCurrentIndex)
        self.details.album_info_requested.connect(lambda: self.go_to(self.ALBUM))
        self.album_page.load_requested.connect(self.details.album_info_requested.emit)
        self.details.cover_changed.connect(self.album_page.set_cover)
        self.details.info_changed.connect(self.album_page.set_track_info)
        self.details.info_changed.connect(self.player.set_now_playing)
        self.details.album_loaded.connect(self.album_page.show_album)
        self.details.message_changed.connect(self.album_page.show_message)
        self.details.album_enabled_changed.connect(self.album_page.load_button.setEnabled)
        self.table.track_selected.connect(lambda track: self.details.show_location(track["path"]))
        self.playlists_page.playlist_activated.connect(lambda _path: self.go_to(self.LIBRARY))

        # Pas de rectangle pointillé de focus quand on clique sur un bouton
        for button in self.findChildren(QPushButton):
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def go_to(self, index):
        """Affiche une page et coche le bouton correspondant de la barre latérale."""
        self.pages.setCurrentIndex(index)
        self.sidebar.set_page(index)

    def ask_folder(self):
        """Ouvre la fenêtre de choix de dossier. Retourne le chemin, ou "" si annulé."""
        return QFileDialog.getExistingDirectory(self, "Choose a music folder")

    def ask_save_playlist(self, nom="Playlist.xspf"):
        """Demande à l'utilisateur où enregistrer la playlist (nom ou chemin proposé : nom)."""
        chemin, _ = QFileDialog.getSaveFileName(self, "Save playlist", nom, "XSPF playlist (*.xspf)")
        return chemin

    def ask_open_playlist(self, dossier=""):
        """Demande à l'utilisateur de choisir une playlist XSPF."""
        chemin, _ = QFileDialog.getOpenFileName(self, "Open playlist", dossier, "XSPF playlist (*.xspf)")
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


# ======================================================================
# LANCEMENT
# ======================================================================

def _sample_data(window):
    """Remplit la fenêtre avec des données d'exemple (mode --design)."""
    tracks = [
        {"path": "/music/Coldplay/Parachutes/05 Yellow.mp3", "title": "Yellow", "artist": "Coldplay",
         "album": "Parachutes", "duration": 269, "format": "MP3"},
        {"path": "/music/Coldplay/Parachutes/01 Don't Panic.flac", "title": "Don't Panic", "artist": "Coldplay",
         "album": "Parachutes", "duration": 137, "format": "FLAC"},
        {"path": "/music/The Weeknd/After Hours/11 Save Your Tears.mp3", "title": "Save Your Tears",
         "artist": "The Weeknd", "album": "After Hours", "duration": 215, "format": "MP3"},
    ]
    window.table.set_tracks(tracks)
    window.playlist.set_tracks(tracks[:2])
    window.details.set_album_button_enabled(True)
    window.details.show_album({
        "title": "Parachutes", "artist": "Coldplay", "date": "2000-07-10", "genres": ["Alternative"],
        "tracks": [
            {"number": 1, "title": "Don't Panic", "duration": 137, "lyrics": "Lyrics would appear here."},
            {"number": 5, "title": "Yellow", "duration": 269, "lyrics": None},
        ],
    })
    window.playlists_page.set_folder("/music")
    window.playlists_page.set_playlists(["/music/default_playlist.xspf", "/music/road_trip.xspf"])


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
        _sample_data(window)
    return app, window, controller


def main():
    app, window, controller = create_window(with_logic="--design" not in sys.argv)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()