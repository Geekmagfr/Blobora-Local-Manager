# A0 — Socle du gestionnaire local

## Objectif

Fournir un point d'entrée Bash simple et sûr pour gérer les dépôts Git de l'écosystème Blobora sur un poste local.

## Inclus dans A0

- Menu principal et sous-menu Outils.
- Workspace configurable par variable d'environnement.
- Catalogue de dépôts centralisé.
- Clonage des dépôts absents.
- Vérification de la présence, de la branche, de l'état local et de la branche amont.
- Mise à jour par avance rapide uniquement.
- Journalisation horodatée.
- Documentation d'installation et d'utilisation.

## Hors périmètre

- Inventaire des versions des logiciels.
- Installation assistée des outils.
- Dépendances spécifiques à chaque projet.
- Orchestration des traitements locaux.

Ces fonctions seront traitées dans A1 à A4.

## Règles de sécurité

1. Ne jamais écraser un dossier existant qui n'est pas un dépôt Git reconnu.
2. Ne jamais écraser des modifications locales.
3. Ignorer une mise à jour si le répertoire de travail n'est pas propre.
4. Utiliser exclusivement une mise à jour en avance rapide (`--ff-only`).
5. Ne jamais exécuter de reset forcé ou de nettoyage destructif.
6. Signaler les dépôts absents, les branches amont manquantes et les divergences.

## Critères d'acceptation

- Le script démarre avec Bash 3.2+ et Git.
- Le workspace par défaut est `~/Developer/Blobora`.
- `BLOBORA_WORKSPACE` permet de choisir un autre workspace.
- Les quatre dépôts déclarés peuvent être clonés sans recloner ceux déjà présents.
- La vérification distingue dépôts absents, dépôts présents et modifications locales.
- La mise à jour ne modifie pas un dépôt sale et ne crée pas de commit de merge.
- Le menu Outils indique clairement les fonctions réservées aux étapes futures.
- Les chemins contenant des espaces sont pris en charge.
