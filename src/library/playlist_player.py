
"""Gestion de la lecture successive des morceaux d'une playlist."""

from library.player import LecteurAudio


class LecteurPlaylist:
    """Gère la lecture et le contrôle d'une playlist."""

    def __init__(self):
        """Initialise le lecteur de playlist."""
        self.musiques = []
        self.index_actuel = 0
        self.audio = LecteurAudio()
        self.terminee = False

    def charger(self, musiques):
        """Charge une liste de morceaux dans le lecteur."""
        self.arreter()
        self.musiques = musiques
        self.index_actuel = 0
        self.terminee = False

    def jouer(self):
        """Lance la lecture du morceau actuellement sélectionné."""
        if not self.musiques:
            raise ValueError("La playlist est vide.")

        musique = self.musiques[self.index_actuel]

        self.audio.jouer(musique["path"])
        self.terminee = False

    def suivant(self):
        """Passe au morceau suivant."""
        if not self.musiques:
            return

        if self.index_actuel < len(self.musiques) - 1:
            self.index_actuel += 1
            self.jouer()
        else:
            self.arreter()
            self.terminee = True

    def precedent(self):
        """Revient au morceau précédent."""
        if not self.musiques:
            return

        if self.index_actuel > 0:
            self.index_actuel -= 1
            self.jouer()

    def pause(self):
        """Met le morceau actuel en pause."""
        self.audio.mettre_en_pause()

    def reprendre(self):
        """Reprend le morceau actuel."""
        self.audio.reprendre_lecture()

    def arreter(self):
        """Arrête la lecture de la playlist."""
        self.audio.arreter_lecture()
        self.terminee = False

    def verifier_fin(self):
        """Détecte la fin du morceau et lance automatiquement le suivant."""

        if self.audio.etat_lecture != "lecture":
            return

        if not self.audio.est_en_lecture():
            if self.index_actuel < len(self.musiques) - 1:
                self.suivant()
            else:
                self.terminee = True
