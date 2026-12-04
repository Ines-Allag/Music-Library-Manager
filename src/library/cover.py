"""Pochette (cover) d'un album : lecture dans un fichier MP3/FLAC et enregistrement.

Le module n'affiche rien : l'affichage est fait par l'appelant (CLI ou GUI).
"""
import os
import re
from pathlib import Path

import mutagen
from mutagen.flac import FLAC
from mutagen.id3 import ID3

UNKNOWN = "Inconnu"  # même valeur que dans metadata.py


def extraire_cover(chemin):
    """Extrait l'image de pochette intégrée à un fichier MP3 ou FLAC.

    Un MP3 stocke l'image dans un tag ID3 "APIC", un FLAC dans un bloc "picture".

    Paramètre :
        chemin : chemin du fichier audio.

    Retourne les octets de l'image, ou None s'il n'y en a pas (ou si le
    fichier est illisible).
    """
    extension = os.path.splitext(chemin)[1].lower()
    try:
        if extension == ".flac":
            images = FLAC(chemin).pictures
            return images[0].data if images else None
        if extension == ".mp3":
            images = ID3(chemin).getall("APIC")
            return images[0].data if images else None
    except mutagen.MutagenError:
        return None
    return None


def nom_fichier_cover(album):
    """Donne le nom du fichier image d'un album (ex. "Save Your Tears" -> "Save Your Tears.jpg").

    Les caractères interdits dans un nom de fichier sont remplacés par "_".

    Retourne None si l'album est vide ou "Inconnu" : on ne sait pas à quel album
    appartient le morceau, donc on ne lui attribue aucune image.
    """
    album = str(album or "").strip()
    if album == "" or album == UNKNOWN:
        return None
    nom = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", album).strip(" .")
    return f"{nom}.jpg" if nom else None


def chemin_cover(chemin_musique, album):
    """Retourne le chemin de l'image de l'album, dans le dossier du morceau.

    Une image par album (et non par dossier) : un dossier qui mélange plusieurs
    albums garde une image pour chacun.

    Paramètres :
        chemin_musique : chemin d'un morceau de l'album.
        album : nom de l'album (tag "album").

    Retourne un Path, ou None si l'album est inconnu.
    """
    nom = nom_fichier_cover(album)
    if nom is None:
        return None
    return Path(chemin_musique).parent / nom


def enregistrer_cover(octets, chemin_musique, album):
    """Enregistre une image dans le dossier du morceau, sous le nom de l'album.

    Paramètres :
        octets : contenu de l'image.
        chemin_musique : chemin d'un morceau de l'album.
        album : nom de l'album (tag "album").

    Retourne le chemin (Path) du fichier créé.
    Lève ValueError si l'album est inconnu, OSError si l'écriture échoue.
    """
    destination = chemin_cover(chemin_musique, album)
    if destination is None:
        raise ValueError("Album inconnu : impossible de nommer l'image de la pochette.")
    try:
        destination.write_bytes(octets)
    except OSError as erreur:
        raise OSError(f"Impossible d'écrire la pochette : {destination} ({erreur})")
    return destination