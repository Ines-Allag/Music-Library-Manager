"""Point d'entrée en ligne de commande (CLI).

Exemples :
    python3 src/cli/cli.py -h
    python3 src/cli/cli.py -f samples/musique_test/sousDossier1/Classical.mp3
    python3 src/cli/cli.py -f music.mp3 --api
"""
import argparse
import sys
from pathlib import Path
BLEU = "\033[94m"
RESET = "\033[0m"
# Permet d'importer le dossier src/library depuis src/cli
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from library.metadata import read_metadata  # noqa: E402
from library.scanner import Scanner  # noqa: E402
from library.playlist import sauvPlaylist, lirePlaylist, DEFAULT_OUTPUT  # noqa: E402
from library.tags import modify_tags  # noqa: E402
from library.api import album_complet  # noqa: E402
import time
import msvcrt
from library.player import LecteurAudio
#lecteur playlist
from library.playlist_player import LecteurPlaylist


def build_parser():
    """Définit les options de la ligne de commande."""
    parser = argparse.ArgumentParser(
        description="Lit les métadonnées de fichiers MP3/FLAC, explore des dossiers "
                    "et génère des playlists XSPF.",
        epilog="exemples :\n"
               "  python3 src/cli/cli.py -f music.mp3\n"
               "  python3 src/cli/cli.py -f music.mp3 --api\n"
               "  python3 src/cli/cli.py -d ./music/\n"
               "  python3 src/cli/cli.py -d ./music/ -o playlist.xspf",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # -f et -d sont exclusives : on ne peut pas utiliser les deux en même temps
    source = parser.add_mutually_exclusive_group()
    source.add_argument("-f", "--file",
                        help="fichier MP3 ou FLAC dont on affiche les métadonnées")
    source.add_argument("-d", "--directory",
                        help="dossier à explorer avec ses sous-dossiers : "
                             "affiche les fichiers MP3/FLAC trouvés")

    parser.add_argument(
        "-o", "--output", nargs="?", const=DEFAULT_OUTPUT,
        help=f"enregistre le résultat dans une playlist XSPF "
             f"(nom du fichier facultatif, défaut : {DEFAULT_OUTPUT})"
    )
    parser.add_argument(
        "--set", action="append", metavar="TAG=VALEUR",
        help="modifie un tag du fichier donné avec -f (option répétable), "
             "ex. --set \"title=Mon titre\" --set \"artist=Mon artiste\""
    )
    parser.add_argument(
        "--api", action="store_true",
        help="avec -f : affiche les infos complètes de l'album et les paroles (API web)"
    )

    parser.add_argument(
        "-p", dest="play", action="store_true",
        help="avec -f : lance la lecture du fichier audio"
    )

    source.add_argument(
    "--playlist",
    help="fichier XSPF à lire"
    )   

    return parser


def format_duration(seconds):
    """Transforme des secondes en 'minutes:secondes' (ex. 185.4 -> 3:05)."""
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}:{secs:02d}"


def display_metadata(metadata):
    """Affiche les métadonnées dans la console."""
    print(f"Fichier   : {metadata['path']}")
    print(f"Format    : {metadata['format']}")
    print(f"Titre     : {metadata['title']}")
    print(f"Artiste   : {metadata['artist']}")
    print(f"Album     : {metadata['album']}")
    print(f"Date      : {metadata['date']}")
    print(f"Genre     : {metadata['genre']}")
    print(f"Piste n°  : {metadata['tracknumber']}")
    print(f"Durée     : {format_duration(metadata['duration'])}")
    print(f"Débit     : {metadata['bitrate']} kbit/s")


def display_musiques(musiques):
    """Affiche la liste des musiques trouvées dans un dossier."""
    print(f"{len(musiques)} musique(s) trouvée(s) :")
    for musique in musiques:
        duree = format_duration(musique["duration"])
        print(f"- {musique['artist']} - {musique['title']} ({duree})")
        print(f"  {musique['path']}")
        print(f"{BLEU}  {musique['format']} {RESET}")


def display_album(infos):
    """Affiche les infos d'un album et les paroles de ses pistes."""
    print(f"\nAlbum : {infos['title']} - {infos['artist']} ({infos['date']})")
    if infos["genres"]:
        print(f"Genres : {', '.join(infos['genres'])}")
    for piste in infos["tracks"]:
        print(f"\n{piste['number']}. {piste['title']} ({format_duration(piste['duration'])})")
        print(piste["lyrics"] or "  (paroles non disponibles)")


def generer_playlist(musiques, sortie, titre):
    """Sauvegarde la playlist XSPF et affiche le résultat."""
    try:
        chemin = sauvPlaylist(musiques, sortie, titre)
    except (ValueError, OSError) as error:
        print(f"Erreur : {error}")
        sys.exit(1)
    print(f"Playlist enregistrée : {chemin}")


def parse_changes(pairs):
    """Transforme ["title=Mon titre", ...] en {"title": "Mon titre"}."""
    changes = {}
    for pair in pairs:
        if "=" not in pair:
            print(f"Erreur : '{pair}' n'est pas de la forme TAG=VALEUR.")
            sys.exit(1)
        tag, value = pair.split("=", 1)
        changes[tag.strip().lower()] = value
    return changes

#plyer
def controler_lecture(chemin_fichier):
    """Permet de contrôler la lecture d'un morceau depuis la console."""

    lecteur = LecteurAudio()

    try:
        lecteur.jouer(chemin_fichier)

        print("\nLecture démarrée.")
        print("p : pause | r : reprendre | s : arrêter | q : quitter")

        while True:
            commande = input("\nVotre commande : ").strip().lower()

            if commande == "p":
                lecteur.mettre_en_pause()
                print("Lecture mise en pause.")

            elif commande == "r":
                lecteur.reprendre_lecture()
                print("Reprise de la lecture.")

            elif commande == "s":
                lecteur.arreter_lecture()
                print("Lecture arrêtée.")
                break

            elif commande == "q":
                print("Fermeture du lecteur.")
                break

            else:
                print("Commande inconnue.")

            if not lecteur.est_actif():
                print("Le morceau est terminé.")
                break

    except (FileNotFoundError, ValueError, RuntimeError) as error:
        print(f"Erreur de lecture : {error}")

    finally:
        lecteur.fermer()


def controler_playlist(chemin):
    """Permet de contrôler la lecture d'une playlist depuis la console."""

    lecteur = LecteurPlaylist()

    try:
        musiques = lirePlaylist(chemin)
        lecteur.charger(musiques)

        print(f"\nPlaylist chargée : {len(musiques)} morceau(x)")

        for i, musique in enumerate(musiques):
            print(f"{i + 1}. {Path(musique['path']).name}")

        lecteur.jouer()

        print("\nLecture de la playlist démarrée.")
        print("p : pause | r : reprendre | n : suivant")
        print("b : précédent | s : arrêter | q : quitter")

        while not lecteur.terminee:
            lecteur.verifier_fin()

            if lecteur.terminee:
                break

            if msvcrt.kbhit():
                commande = msvcrt.getwch().lower()

                if commande == "p":
                    lecteur.pause()
                    print("\nLecture en pause.")

                elif commande == "r":
                    lecteur.reprendre()
                    print("\nReprise de la lecture.")

                elif commande == "n":
                    lecteur.suivant()
                    if not lecteur.terminee:
                        print("\nMorceau suivant.")

                elif commande == "b":
                    lecteur.precedent()
                    print("\nMorceau précédent.")

                elif commande == "s":
                    lecteur.arreter()
                    print("\nLecture arrêtée.")
                    break

                elif commande == "q":
                    lecteur.arreter()
                    print("\nFermeture du lecteur.")
                    break

            time.sleep(0.1)

        if lecteur.terminee:
            print("\nFin de la playlist.")

    except (FileNotFoundError, ValueError, RuntimeError) as erreur:
        print(f"\nErreur : {erreur}")

    finally:
        lecteur.arreter()
        lecteur.audio.fermer()



def main():
    parser = build_parser()
    args = parser.parse_args()

    # Vérifier qu'une source a été fournie.
    if not args.file and not args.directory and not args.playlist:
        print("Erreur : aucun paramètre. Tapez -h (ou --help) pour obtenir de l'aide.")
        sys.exit(1)

    # Vérifier les options réservées à un fichier individuel.
    if args.set and not args.file:
        print("Erreur : --set s'utilise avec -f (un fichier).")
        sys.exit(1)

    if args.api and not args.file:
        print("Erreur : --api s'utilise avec -f (un fichier).")
        sys.exit(1)

    if args.play and not args.file:
        print("Erreur : -p s'utilise avec -f (un fichier).")
        sys.exit(1)

    # CAS 1 : traitement d'un seul fichier audio.
    if args.file:
        if args.set:
            try:
                modify_tags(args.file, parse_changes(args.set))
            except (FileNotFoundError, ValueError) as error:
                print(f"Erreur : {error}")
                sys.exit(1)

            print("Tags modifiés.")

        try:
            metadata = read_metadata(args.file)
        except (FileNotFoundError, ValueError) as error:
            print(f"Erreur : {error}")
            sys.exit(1)

        display_metadata(metadata)

        if args.api:
            try:
                infos = album_complet(
                    metadata["artist"],
                    metadata["album"],
                    metadata["title"]
                )
            except (ValueError, ConnectionError) as error:
                print(f"Erreur : {error}")
                sys.exit(1)

            display_album(infos)

        if args.output:
            generer_playlist(
                [metadata],
                args.output,
                Path(args.file).stem
            )

        if args.play:
            controler_lecture(args.file)

    # CAS 2 : exploration d'un dossier.
    elif args.directory:
        if not Path(args.directory).is_dir():
            print(f"Erreur : dossier introuvable : {args.directory}")
            sys.exit(1)

        musiques = Scanner(args.directory).scan()
        display_musiques(musiques)

        if args.output:
            generer_playlist(
                musiques,
                args.output,
                Path(args.directory).name
            )

    # CAS 3 : lecture d'une playlist XSPF.
    elif args.playlist:
        controler_playlist(args.playlist)


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()