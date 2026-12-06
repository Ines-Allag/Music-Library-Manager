# Music-Library-Manager

**Projet Python — L3 Informatique — Année universitaire 2026–2027**

## 1. Présentation du projet

Music-Library-Manager est une application développée en Python dans le cadre du projet de la mineure Python de Licence 3 Informatique.

Elle permet de gérer une bibliothèque musicale composée de fichiers audio MP3 et FLAC, d'extraire et de modifier leurs métadonnées, d'explorer des dossiers contenant des fichiers musicaux et de créer des playlists au format XSPF.

L'application propose deux modes d'utilisation :

- **CLI** : interface en ligne de commande.
- **GUI** : interface graphique développée avec PyQt6.

## 2. Membres du projet

| Membre | Nom et prénom |
|---|---|
| Membre 1 | Ines ALLAG |
| Membre 2 | Youcef AREZKI |
| Membre 3 | Aris LAZRI |

**Groupe projet :** À compléter

## 3. Fonctionnalités

### 3.1 Gestion de la bibliothèque musicale

- [ ] Extraction des métadonnées des fichiers MP3 et FLAC.
- [ ] Vérification des fichiers (extension, type MIME et signature).
- [ ] Exploration récursive des dossiers et sous-dossiers.
- [ ] Génération et sauvegarde de playlists au format XSPF.
- [ ] Lecture des playlists enregistrées.

### 3.2 Interface en ligne de commande (CLI)

- [ ] Affichage de l'aide et des options disponibles.
- [ ] Analyse d'un fichier audio et affichage de ses métadonnées.
- [ ] Exploration d'un dossier et affichage des fichiers musicaux.
- [ ] Génération et sauvegarde d'une playlist XSPF.
- [ ] Lecture d'un morceau audio avec commandes de contrôle.
- [ ] Lecture d'une playlist avec commandes de navigation.
- [ ] Modification et sauvegarde des tags audio.
- [ ] Recherche d'informations complètes sur un album et récupération des paroles via une API Web.

### 3.3 Interface graphique (GUI)

- [ ] Exploration d'un dossier et affichage des métadonnées.
- [ ] Lecture audio (lecture, pause, reprise et morceau suivant).
- [ ] Ajout de morceaux par glisser-déposer (drag & drop).
- [ ] Création et ouverture de playlists.
- [ ] Recherche d'informations sur les albums via une API Web.
- [ ] Extraction et affichage des pochettes d'albums.
- [ ] Téléchargement et sauvegarde des pochettes.
- [ ] Modification des tags audio.

## 4. Technologies et bibliothèques

| Technologie | Utilisation |
|---|---|
| Python | Langage principal |
| Mutagen | Lecture et modification des métadonnées audio |
| PyQt6 | Interface graphique |
| Pygame | Lecture audio |
| Requests | Requêtes HTTP vers des API Web |
| XML / ElementTree | Manipulation des playlists XSPF |
| pdoc | Génération de la documentation Python |
| unittest | Tests automatiques |
| Git | Gestion des versions du projet |

## 5. Architecture du projet

```text
Music-Library-Manager/
│
├── .venv/
│
├── doc/
│
├── samples/
│
├── src/
│   ├── library/
│   │   ├── __init__.py
│   │   ├── api.py
│   │   ├── cover.py
│   │   ├── metadata.py
│   │   ├── player.py
│   │   ├── playlist.py
│   │   ├── playlist_player.py
│   │   ├── scanner.py
│   │   ├── tags.py
│   │   └── verification.py
│   │
│   ├── cli/
│   │   └── cli.py
│   │
│   ├── gui/
│   │   ├── controller.py
│   │   └── gui.py
│   │
│   └── tests-auto/
│       └── test_projet.py
│
├── README.md
├── requirements.txt
├── playlist.xspf
├── test1.xspf
└── .gitignore
```

### Rôle des principaux modules

**library/** : contient la logique métier et les fonctionnalités principales de gestion de la bibliothèque musicale.

- `metadata.py` : extraction des métadonnées des fichiers audio.
- `scanner.py` : exploration récursive des dossiers.
- `verification.py` : vérification des fichiers musicaux.
- `tags.py` : modification des métadonnées.
- `playlist.py` : création et lecture des playlists XSPF.
- `player.py` : lecture audio.
- `playlist_player.py` : gestion de la lecture des playlists.
- `cover.py` : extraction et gestion des pochettes.
- `api.py` : récupération d'informations et d'images via une API Web.

**cli/** : contient l'interface en ligne de commande et la gestion des arguments transmis au programme.

**gui/** : contient l'interface graphique et son contrôleur, qui assurent les interactions entre l'utilisateur et la logique métier.

**tests-auto/** : contient les tests automatiques du projet.

**doc/** : contient la documentation et les livrables du projet.

## 6. Installation

### Prérequis

- Python 3 installé.
- pip.
- Windows (la CLI utilise notamment le module `msvcrt`).

### Création de l'environnement virtuel

```powershell
python -m venv .venv
```

Activation sous Windows PowerShell :

```powershell
.\.venv\Scripts\Activate.ps1
```

### Installation des dépendances

```powershell
python -m pip install -r requirements.txt
```

## 7. Utilisation

Les commandes suivantes sont à exécuter depuis la racine du projet.

### 7.1 Mode CLI — Interface en ligne de commande

Le programme CLI est accessible depuis :

```text
src/cli/cli.py
```

#### Afficher l'aide

```powershell
python src/cli/cli.py -h
```

#### Analyser un fichier audio

L'option `-f` permet de sélectionner un fichier MP3 ou FLAC et d'afficher ses métadonnées.

```powershell
python src/cli/cli.py -f "samples/musique.mp3"
```

Les informations affichées comprennent notamment le titre, l'artiste, l'album, la date, le genre, le numéro de piste, la durée et le débit.

#### Explorer un dossier

L'option `-d` permet d'explorer récursivement un dossier et ses sous-dossiers.

```powershell
python src/cli/cli.py -d "samples/"
```

Les fichiers musicaux trouvés sont affichés avec leurs informations principales.

#### Générer une playlist XSPF

L'option `-o` permet de sauvegarder le résultat dans une playlist XSPF.

```powershell
python src/cli/cli.py -d "samples/" -o "playlist.xspf"
```

Il est également possible d'utiliser `-o` sans préciser de nom de fichier : le nom de sortie par défaut est alors utilisé.

```powershell
python src/cli/cli.py -d "samples/" -o
```

#### Modifier les tags d'un fichier audio

L'option `--set` permet de modifier un ou plusieurs tags. Elle peut être répétée pour modifier plusieurs informations lors d'une même exécution.

```powershell
python src/cli/cli.py -f "samples/musique.mp3" --set "title=Nouveau titre" --set "artist=Nouvel artiste"
```

Les modifications sont enregistrées dans le fichier audio.

#### Récupérer les informations d'un album via l'API Web

L'option `--api` permet de rechercher les informations complètes de l'album correspondant au fichier audio, notamment les informations des pistes et leurs paroles lorsqu'elles sont disponibles.

```powershell
python src/cli/cli.py -f "samples/musique.mp3" --api
```

#### Lire un morceau audio

L'option `-p` permet de lancer la lecture d'un fichier audio.

```powershell
python src/cli/cli.py -f "samples/musique.mp3" -p
```

Pendant la lecture, les commandes suivantes sont disponibles :

| Touche | Action |
|---|---|
| `p` | Mettre en pause |
| `r` | Reprendre la lecture |
| `s` | Arrêter la lecture |
| `q` | Quitter le lecteur |

#### Lire une playlist XSPF

L'option `--playlist` permet de charger et de lire une playlist enregistrée.

```powershell
python src/cli/cli.py --playlist "playlist.xspf"
```

Pendant la lecture, les commandes suivantes sont disponibles :

| Touche | Action |
|---|---|
| `p` | Mettre en pause |
| `r` | Reprendre la lecture |
| `n` | Passer au morceau suivant |
| `b` | Revenir au morceau précédent |
| `s` | Arrêter la lecture |
| `q` | Quitter le lecteur |

#### Récapitulatif des options CLI

| Option | Description |
|---|---|
| `-h`, `--help` | Affiche l'aide |
| `-f`, `--file` | Sélectionne un fichier MP3 ou FLAC |
| `-d`, `--directory` | Sélectionne un dossier à explorer |
| `-o`, `--output` | Enregistre une playlist XSPF |
| `--set TAG=VALEUR` | Modifie un tag (option répétable) |
| `--api` | Recherche les informations de l'album et les paroles |
| `-p` | Lance la lecture du fichier audio |
| `--playlist` | Charge et lit une playlist XSPF |

Les options `-f`, `-d` et `--playlist` sont mutuellement exclusives.

Les options `--set`, `--api` et `-p` sont réservées au traitement d'un fichier individuel avec `-f`.

### 7.2 Mode GUI — Interface graphique

L'interface graphique est accessible depuis :

```text
src/gui/gui.py
```

Pour la lancer depuis la racine du projet sous PowerShell :

```powershell
$env:PYTHONPATH = "$PWD\src"
python src/gui/gui.py
```

Elle permet d'interagir avec la bibliothèque musicale à travers une interface graphique.

## 8. Répartition des tâches

La répartition suivante reprend les responsabilités attribuées à chaque membre dans le diagramme de Gantt.

| Membre | Travail réalisé / responsabilités |
|---|---|
| Ines Allag | Extraction des métadonnées, options CLI, exploration GUI, recherche API Web et documentation associée |
| Aris LAZRI | Vérification des fichiers, exploration récursive, exploration CLI, modification des tags, drag & drop et gestion des tags dans la GUI |
| Youcef AREZKI | Génération des playlists XSPF, sauvegarde CLI, lecture audio CLI et GUI, gestion des pochettes, gestion des playlists |
| Tous les membres | Conception, intégration, tests d'ensemble, communication, rapport, README, vidéo et diaporama |

Les tâches transversales ont été réalisées collectivement selon la répartition et le calendrier du diagramme de Gantt.

## 9. Tests automatiques

Le projet comprend un ensemble de tests automatiques situé dans :

```text
src/tests-auto/test_projet.py
```

Pour lancer les tests depuis la racine du projet :

```powershell
$env:PYTHONPATH = "$PWD\src"
python -m unittest discover -s src/tests-auto -p "test_*.py" -v
```

Les tests permettent de vérifier le fonctionnement des principales fonctionnalités du projet.

## 10. Documentation

La documentation du code Python est générée avec **pdoc**.

Pour installer pdoc :

```powershell
python -m pip install pdoc
```

La documentation HTML générée est destinée à être placée dans :

```text
doc/documentation/
```

## 11. Livrables

- [ ] Code source Python complet.
- [ ] README.md.
- [ ] Documentation du code.
- [ ] Tests automatiques.
- [ ] Rapport de projet (format ODT et PDF).
- [ ] Vidéo de démonstration (MP4, durée maximale de 5 minutes).
- [ ] Diaporama de soutenance.
- [ ] Diagramme de Gantt.

---

**Projet Python — L3 Informatique — 2026–2027**