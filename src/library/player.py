
"""Lecture et contrôle des fichiers audio MP3 et FLAC."""

import os
import pygame

from library.verification import est_musique


class LecteurAudio:
    """Permet de lire et de contrôler un fichier audio."""

    def __init__(self):
        """Prépare le lecteur sans démarrer la lecture."""
        self.chemin_fichier = None
        self.etat_lecture = "arrete"

    def jouer(self, chemin_fichier):
        """Vérifie un fichier audio puis démarre sa lecture.

        Lève :
            FileNotFoundError : si le fichier est introuvable.
            ValueError : si le fichier n'est pas un MP3 ou FLAC valide.
            RuntimeError : si le système audio ne peut pas lire le fichier.
        """

        if not os.path.isfile(chemin_fichier):
            raise FileNotFoundError(
                f"Fichier introuvable : {chemin_fichier}"
            )

        if not est_musique(chemin_fichier):
            raise ValueError(
                f"Fichier MP3/FLAC invalide : {chemin_fichier}"
            )

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()

            pygame.mixer.music.stop()
            pygame.mixer.music.load(chemin_fichier)
            pygame.mixer.music.play()

            self.chemin_fichier = chemin_fichier
            self.etat_lecture = "lecture"

        except pygame.error as erreur:
            self.chemin_fichier = None
            self.etat_lecture = "arrete"

            raise RuntimeError(
                f"Impossible de lire le fichier : {erreur}"
            )

    def mettre_en_pause(self):
        """Met en pause le morceau actuellement joué."""

        if self.est_en_lecture():
            pygame.mixer.music.pause()
            self.etat_lecture = "pause"

    def reprendre_lecture(self):
        """Relance un morceau qui avait été mis en pause."""

        if self.etat_lecture == "pause":
            pygame.mixer.music.unpause()
            self.etat_lecture = "lecture"

    def arreter_lecture(self):
        """Arrête le morceau et réinitialise les informations du lecteur."""

        if pygame.mixer.get_init():
            pygame.mixer.music.stop()

        self.chemin_fichier = None
        self.etat_lecture = "arrete"

    def est_en_lecture(self):
        """Vérifie si le morceau est toujours en cours de lecture."""

        if self.etat_lecture != "lecture":
            return False

        # Le morceau peut se terminer sans intervention de l'utilisateur.
        if not pygame.mixer.music.get_busy():
            self.chemin_fichier = None
            self.etat_lecture = "arrete"
            return False

        return True

    def est_actif(self):
        """Indique si le lecteur est en lecture ou en pause."""

        if self.etat_lecture == "lecture":
            return self.est_en_lecture()

        return self.etat_lecture == "pause"

    def fermer(self):
        """Arrête la lecture et libère le moteur audio."""

        # On ne laisse pas le lecteur tourner inutilement en arrière-plan.
        self.arreter_lecture()

        if pygame.mixer.get_init():
            pygame.mixer.quit()
