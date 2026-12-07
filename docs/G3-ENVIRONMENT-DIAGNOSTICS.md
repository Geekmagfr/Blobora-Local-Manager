# G3 — Diagnostic de l'environnement et des manifestes

## Objectif

G3 ajoute un premier inventaire local des prérequis déclarés dans les dépôts Blobora. Le diagnostic est en lecture seule : il n'installe, ne modifie et ne lance aucun outil déclaré par un manifeste.

## Architecture

- \`lib/environment.sh\` orchestre le diagnostic depuis l'interface Bash.
- \`tools/environment_manifest.py\` lit et contrôle les manifestes avec la bibliothèque standard Python.
- \`.blobora-environment.json\` décrit les prérequis propres à Local Manager.
- \`tests/test_environment_manifest.py\` couvre la validation, les contraintes de version et la protection des chemins.

Bash 3.2 ne disposant pas d'un parseur JSON natif, Python 3.11+ est un outil facultatif pour cette fonction. Son absence désactive uniquement l'analyse des manifestes ; les fonctions Git et les menus existants restent utilisables. Aucune dépendance Python externe n'est requise.

## Contrôles effectués

- Structure de base du manifeste v1, champs requis, catégories, scopes, plateformes, identifiants uniques et types de détection.
- Présence des exécutables via une recherche dans le PATH.
- Vérification de version uniquement via un registre fermé de sondes : \`git.version\`, \`python.version\`, \`mkdocs.version\`, \`node.version\`.
- Comparaison des contraintes \`numeric\`, \`semver\` et \`opaque\` (égalité exacte).
- État Git local : branche, HEAD, propreté du worktree et branche amont, sans fetch réseau.
- Droits de lecture, parcours et écriture sur le workspace et les dépôts accessibles.
- Existence des fichiers projet après résolution et contrôle de confinement dans la racine du dépôt.
- Détection manuelle pour les services, matériels et composants non sondables automatiquement.

## Sécurité

Le manifeste est une entrée non fiable. Le lecteur :
- ne construit aucune commande shell depuis ses valeurs ;
- n'exécute jamais de script, installateur, URL ou commande arbitraire ;
- ne passe à \`subprocess\` que des exécutables et arguments prédéfinis dans le registre de sondes ;
- refuse les chemins absolus, les traversées parent et les liens symboliques qui sortent du dépôt ;
- ne suit pas les liens symboliques des répertoires de dépôt configurés par le Local Manager.

Les contrôles de schéma sont une validation structurelle ciblée du contrat v1, pas encore une validation générique complète par un moteur JSON Schema.

## Exécution des tests

\`\`\`bash
python3 -m unittest discover -s tests -p 'test_environment_manifest.py'
\`\`\`

Les tests n'installent rien et utilisent uniquement des répertoires temporaires. La version minimale retenue est Python 3.11, version maintenue au moment de cette étape ; l'exécution effective est vérifiée par CI.

## Limites

- Les sondes de version sont limitées à un registre interne ; une sonde inconnue rend la version non vérifiable.
- La comparaison semver/numeric est une comparaison de segments numériques ; les règles complexes de préversion semver ne sont pas interprétées.
- Les dépendances transitives et les lockfiles ne sont pas analysés.
- Les services et matériels nécessitent une confirmation humaine.
- Aucune installation assistée n'est incluse dans G3.
