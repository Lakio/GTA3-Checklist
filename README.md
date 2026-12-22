# GTA III Checklist

Checklist du 100 % de **GTA III** (version PC classique), avec une carte interactive.

**[⬇ Télécharger GTA3_Checklist.exe](https://github.com/Lakio/GTA3-Checklist/releases/latest/download/GTA3_Checklist.exe)**. C'est un fichier unique qui fonctionne sans Python. Toutes les versions sont sur la [page des releases](https://github.com/Lakio/GTA3-Checklist/releases). Le launcher [GTA Checklist](https://github.com/Lakio/GTA-Checklist-Launcher) peut aussi la télécharger et la mettre à jour.

## Ce que l'appli suit (161 éléments)

- **Histoire** : les missions de Portland, Staunton Island et Shoreside Vale, classées par contact.
- **Missions annexes** : les voitures télécommandées, les courses en 4x4 et Multistorey Mayhem.
- **Missions de véhicule** :
  - Ambulancier : niveau 12, puis 35 et 70 patients sauvés.
  - Pompier.
  - Justicier, sur chaque île.
  - Taxi : 100 courses.
- **Import / Export** :
  - les 16 voitures du garage de Portland ;
  - les 16 voitures du garage de Shoreside ;
  - les 7 véhicules de la grue d'urgence.
- **Rampages** (20), **Sauts uniques** (20) et **Paquets cachés** (100).

## D'où viennent les informations

L'appli lit l'état du jeu de deux façons :

1. **En direct**, quand `gta3.exe` tourne. Elle lit la mémoire du jeu et ne la modifie jamais.
2. **Depuis la dernière sauvegarde** de `Documents\GTA3 User Files`, quand le jeu n'est pas lancé.

Au premier lancement, la carte et toutes les positions sont tirées de **tes fichiers de jeu** :

- la carte radar vient de `models\gta3.img` ;
- les paquets, les rampages et les sauts viennent de `data\main.scm`.

Aucune image du jeu n'est incluse dans le projet. Les données générées sont rangées dans `%APPDATA%\GTA3_Checklist`.

Tu peux cocher ou décocher un élément à la main avec un clic droit. Ce réglage est enregistré dans `progress.json`.

## Lancer

- Version .exe : [télécharge `GTA3_Checklist.exe`](https://github.com/Lakio/GTA3-Checklist/releases/latest/download/GTA3_Checklist.exe) et lance-le.
- Depuis les sources : `Lancer.bat`. Au premier lancement, il crée l'environnement Python.
- Pour créer un exécutable : `build_exe.bat`, qui produit `dist\GTA3_Checklist.exe`.

Le launcher **GTA Checklist** trouve ce dossier tout seul.
