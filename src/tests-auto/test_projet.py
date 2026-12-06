"""Tests automatiques du projet Music Library.

1. TestBibliotheque : fonctions de src/library (vérification, métadonnées, playlists).
2. TestCLI : la ligne de commande, avec les scénarios de la vidéo de démonstration
   (-h, sans paramètre, -f, -d, -f + -d, -o, --set, --api, -p et --playlist).
   Le programme est lancé comme dans un terminal et on vérifie ce qu'il affiche.
   Les musiques sont copiées dans un dossier temporaire : samples n'est jamais modifié.
3. TestAPI : l'API web (ignoré s'il n'y a pas d'Internet).

Lancer depuis la racine du projet :
    python -m pytest src/tests-auto
ou, sans pytest :
    python -m unittest discover -s src/tests-auto -v
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]      # dossier src
RACINE = SRC.parent                             # racine du projet
CLI = SRC / "cli" / "cli.py"
SAMPLES = RACINE / "samples"

sys.path.insert(0, str(SRC))

from library.metadata import read_metadata  # noqa: E402
from library.playlist import (creerPlaylist, dureeMs, lirePlaylist,  # noqa: E402
                              numeroPiste, sauvPlaylist)
from library.verification import est_musique  # noqa: E402


def trouver_musique(extension):
    """Cherche dans samples une vraie musique (.mp3 ou .flac) lisible."""
    if not SAMPLES.is_dir():
        return None
    for chemin in sorted(SAMPLES.rglob("*" + extension)):
        if est_musique(str(chemin)):
            try:
                read_metadata(str(chemin))
                return chemin
            except (FileNotFoundError, ValueError):
                pass
    return None


MP3 = trouver_musique(".mp3")
FLAC = trouver_musique(".flac")


def lancer_cli(*arguments, dossier=None, entree=None):
    """Lance cli.py avec des arguments et renvoie (code de retour, texte affiché)."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    resultat = subprocess.run(
        [sys.executable, str(CLI), *arguments],
        cwd=dossier, input=entree, capture_output=True,
        text=True, encoding="utf-8", env=env, timeout=120,
    )
    return resultat.returncode, resultat.stdout + resultat.stderr


class TestBibliotheque(unittest.TestCase):
    """Tests des fonctions de src/library."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---------- verification.py : est-ce un vrai MP3/FLAC ? ----------

    def test_faux_mp3_est_refuse(self):
        """Un fichier texte renommé en .mp3 n'est pas une musique."""
        faux = self.tmp / "faux.mp3"
        faux.write_text("ceci est du texte")
        self.assertFalse(est_musique(str(faux)))

    def test_extension_non_supportee_est_refusee(self):
        """Un fichier .txt n'est pas une musique."""
        fichier = self.tmp / "notes.txt"
        fichier.write_text("bonjour")
        self.assertFalse(est_musique(str(fichier)))

    def test_flac_avec_bonne_signature_est_accepte(self):
        """Un fichier .flac qui commence par 'fLaC' passe les contrôles."""
        flac = self.tmp / "test.flac"
        flac.write_bytes(b"fLaC" + b"\x00" * 10)
        self.assertTrue(est_musique(str(flac)))

    # ---------- metadata.py ----------

    def test_fichier_inexistant_leve_une_erreur(self):
        """Lire un fichier qui n'existe pas lève FileNotFoundError."""
        with self.assertRaises(FileNotFoundError):
            read_metadata("fichier_qui_n_existe_pas.mp3")

    # ---------- playlist.py ----------

    def test_numero_piste_avec_total(self):
        """"3/12" donne 3."""
        self.assertEqual(numeroPiste({"tracknumber": "3/12"}), 3)

    def test_numero_piste_inconnu(self):
        """Un numéro "Inconnu" donne None."""
        self.assertIsNone(numeroPiste({"tracknumber": "Inconnu"}))

    def test_duree_en_millisecondes(self):
        """185.4 secondes donnent 185400 millisecondes."""
        self.assertEqual(dureeMs({"duration": 185.4}), 185400)

    def test_playlist_vide_leve_une_erreur(self):
        """Une playlist sans musique lève ValueError."""
        with self.assertRaises(ValueError):
            creerPlaylist([])

    def test_playlist_xspf_est_bien_creee(self):
        """La playlist est enregistrée en .xspf et contient la musique."""
        musique = {"path": "musique.mp3", "title": "Titre", "artist": "Artiste",
                   "album": "Album", "tracknumber": "1", "duration": 60.0}
        chemin = sauvPlaylist([musique], self.tmp / "ma_playlist.xspf", "Test")
        self.assertTrue(Path(chemin).is_file())
        racine = ET.parse(chemin).getroot()
        titres = [t.text for t in racine.iter("{http://xspf.org/ns/0/}title")]
        self.assertIn("Test", titres)
        self.assertIn("Titre", titres)


@unittest.skipIf(MP3 is None or FLAC is None,
                 "il faut au moins un vrai .mp3 et un vrai .flac dans le dossier samples")
class TestCLI(unittest.TestCase):

    def setUp(self):
        """Prépare un petit dossier de test :
            dossier/
              musique.mp3
              notes.txt              (pas une musique)
              faux.mp3               (texte renommé en .mp3)
              sous_dossier/
                sous_sous_dossier/
                  musique.flac
        """
        self.tmp = Path(tempfile.mkdtemp())
        self.dossier = self.tmp / "dossier"
        profond = self.dossier / "sous_dossier" / "sous_sous_dossier"
        profond.mkdir(parents=True)
        self.mp3 = self.dossier / "musique.mp3"
        self.flac = profond / "musique.flac"
        shutil.copy(MP3, self.mp3)
        shutil.copy(FLAC, self.flac)
        (self.dossier / "notes.txt").write_text("pas une musique")
        (self.dossier / "faux.mp3").write_text("ceci est du texte")
        self.vide = self.tmp / "vide"
        self.vide.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---------- sans paramètre et -h ----------

    def test_sans_parametre_affiche_une_erreur(self):
        code, sortie = lancer_cli()
        self.assertEqual(code, 1)
        self.assertIn("aucun paramètre", sortie)

    def test_aide(self):
        code, sortie = lancer_cli("-h")
        self.assertEqual(code, 0)
        for option in ["-f", "-d", "-o", "--set", "--api", "-p", "--playlist"]:
            self.assertIn(option, sortie)

    # ---------- -f : métadonnées d'un fichier ----------

    def test_f_affiche_les_metadonnees_mp3(self):
        code, sortie = lancer_cli("-f", str(self.mp3))
        self.assertEqual(code, 0)
        self.assertIn("Format    : MP3", sortie)
        for champ in ["Titre", "Artiste", "Album", "Date", "Genre", "Durée"]:
            self.assertIn(champ, sortie)

    def test_f_affiche_les_metadonnees_flac(self):
        code, sortie = lancer_cli("-f", str(self.flac))
        self.assertEqual(code, 0)
        self.assertIn("Format    : FLAC", sortie)

    def test_f_fichier_introuvable(self):
        code, sortie = lancer_cli("-f", str(self.tmp / "absent.mp3"))
        self.assertEqual(code, 1)
        self.assertIn("introuvable", sortie)

    def test_f_faux_fichier_mp3(self):
        code, sortie = lancer_cli("-f", str(self.dossier / "faux.mp3"))
        self.assertEqual(code, 1)
        self.assertIn("Erreur", sortie)

    # ---------- -d : exploration récursive ----------

    def test_d_trouve_les_musiques_dans_les_sous_dossiers(self):
        code, sortie = lancer_cli("-d", str(self.dossier))
        self.assertEqual(code, 0)
        # seules les 2 vraies musiques sont gardées (pas notes.txt ni faux.mp3)
        self.assertIn("2 musique(s) trouvée(s)", sortie)
        self.assertIn("musique.flac", sortie)
        self.assertNotIn("faux.mp3", sortie)
        self.assertNotIn("notes.txt", sortie)

    def test_d_dossier_sans_musique(self):
        code, sortie = lancer_cli("-d", str(self.vide))
        self.assertEqual(code, 0)
        self.assertIn("0 musique(s) trouvée(s)", sortie)

    def test_d_dossier_introuvable(self):
        code, sortie = lancer_cli("-d", str(self.tmp / "absent"))
        self.assertEqual(code, 1)
        self.assertIn("introuvable", sortie)

    def test_f_et_d_ensemble_sont_refuses(self):
        code, sortie = lancer_cli("-f", str(self.mp3), "-d", str(self.dossier))
        self.assertEqual(code, 2)          # code d'erreur d'argparse
        self.assertIn("not allowed", sortie)

    # ---------- -o : playlist XSPF ----------

    def test_o_enregistre_la_playlist(self):
        sortie_xspf = self.tmp / "ma_playlist.xspf"
        code, sortie = lancer_cli("-d", str(self.dossier), "-o", str(sortie_xspf))
        self.assertEqual(code, 0)
        self.assertIn("Playlist enregistrée", sortie)
        self.assertTrue(sortie_xspf.is_file())
        # le fichier est un XML valide qui contient les 2 morceaux
        racine = ET.parse(sortie_xspf).getroot()
        pistes = racine.findall("{http://xspf.org/ns/0/}trackList/{http://xspf.org/ns/0/}track")
        self.assertEqual(len(pistes), 2)
        # et on peut le relire
        self.assertEqual(len(lirePlaylist(sortie_xspf)), 2)

    def test_o_sans_nom_utilise_le_nom_par_defaut(self):
        code, sortie = lancer_cli("-d", str(self.dossier), "-o", dossier=self.tmp)
        self.assertEqual(code, 0)
        self.assertTrue((self.tmp / "playlist.xspf").is_file())

    def test_o_ajoute_l_extension_xspf(self):
        code, sortie = lancer_cli("-d", str(self.dossier), "-o", str(self.tmp / "sans_extension"))
        self.assertEqual(code, 0)
        self.assertTrue((self.tmp / "sans_extension.xspf").is_file())

    # ---------- --set : modification des tags ----------

    def test_set_modifie_et_sauvegarde_les_tags(self):
        code, sortie = lancer_cli("-f", str(self.mp3), "--set", "genre=Rock", "--set", "date=2000")
        self.assertEqual(code, 0)
        self.assertIn("Tags modifiés.", sortie)
        self.assertIn("Genre     : Rock", sortie)
        # les tags sont bien écrits dans le fichier
        tags = read_metadata(str(self.mp3))
        self.assertEqual(tags["genre"], "Rock")
        self.assertEqual(tags["date"], "2000")

    def test_set_fonctionne_aussi_sur_un_flac(self):
        code, sortie = lancer_cli("-f", str(self.flac), "--set", "title=Nouveau titre")
        self.assertEqual(code, 0)
        self.assertEqual(read_metadata(str(self.flac))["title"], "Nouveau titre")

    def test_set_tag_non_autorise(self):
        code, sortie = lancer_cli("-f", str(self.mp3), "--set", "couleur=bleu")
        self.assertEqual(code, 1)
        self.assertIn("Erreur", sortie)

    def test_set_mauvais_format(self):
        code, sortie = lancer_cli("-f", str(self.mp3), "--set", "genre")
        self.assertEqual(code, 1)
        self.assertIn("TAG=VALEUR", sortie)

    def test_set_sans_f_est_refuse(self):
        code, sortie = lancer_cli("-d", str(self.dossier), "--set", "genre=Rock")
        self.assertEqual(code, 1)
        self.assertIn("--set", sortie)

    # ---------- --api ----------

    def test_api_sans_f_est_refuse(self):
        code, sortie = lancer_cli("-d", str(self.dossier), "--api")
        self.assertEqual(code, 1)
        self.assertIn("--api", sortie)

    # ---------- -p et --playlist : lecture ----------

    def test_p_sans_f_est_refuse(self):
        code, sortie = lancer_cli("-d", str(self.dossier), "-p")
        self.assertEqual(code, 1)
        self.assertIn("-p", sortie)

    def test_p_lecture_pause_reprise_arret(self):
        # on tape au clavier : p (pause), r (reprendre), s (arrêter)
        code, sortie = lancer_cli("-f", str(self.mp3), "-p", entree="p\nr\ns\n")
        if "Erreur de lecture" in sortie:
            self.skipTest("pas de sortie audio disponible sur cette machine")
        self.assertIn("Lecture démarrée.", sortie)
        self.assertIn("Lecture mise en pause.", sortie)
        self.assertIn("Reprise de la lecture.", sortie)
        self.assertIn("Lecture arrêtée.", sortie)

    def test_playlist_introuvable(self):
        code, sortie = lancer_cli("--playlist", str(self.tmp / "absente.xspf"))
        self.assertIn("introuvable", sortie)


class TestAPI(unittest.TestCase):
    """Test de l'API web (a besoin d'Internet, sinon il est ignoré)."""

    def test_album_et_paroles(self):
        from library.api import album_complet
        try:
            infos = album_complet("Coldplay", "Parachutes", "Don't Panic")
        except ConnectionError:
            self.skipTest("pas de connexion Internet")
        self.assertIn("Parachutes", infos["title"])
        self.assertGreater(len(infos["tracks"]), 0)


if __name__ == "__main__":
    unittest.main(verbose=True)
