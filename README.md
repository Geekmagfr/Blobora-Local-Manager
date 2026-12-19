# Blobora Local Manager

Gestionnaire local de l'environnement de travail de l'écosystème Blobora.

## Objectifs

- Centraliser le clonage, le contrôle et la mise à jour des dépôts Blobora.
- Préparer un environnement local cohérent pour le développement et les traitements déportés.
- Lire les manifestes d'environnement des projets et diagnostiquer leurs prérequis.
- Lire les catalogues déclaratifs de validations et collecter les preuves GitHub Actions du HEAD exact, sans exécuter les contrôles déclarés.
- Fournir des diagnostics lisibles sans installer ni exécuter de commandes déclarées par les projets.

## Prérequis

- macOS ou Linux avec Bash 3.2+.
- Git installé et accessible dans le \`PATH\`.
- Python 3.11+ facultatif pour l'analyse des manifestes JSON ; sans Python, les fonctions Git restent disponibles.

Le socle vise prioritairement macOS et reste compatible avec Bash 3.2, fourni historiquement avec macOS.

## Installation et lancement

Clone le gestionnaire directement dans le dossier qui doit contenir les autres dépôts Blobora :

\`\`\`bash
git clone https://github.com/Geekmagfr/Blobora-Local-Manager.git
cd Blobora-Local-Manager
bash ./blobora.sh
\`\`\`

Par défaut, le workspace est automatiquement défini comme **le répertoire parent de Blobora Local Manager**. Les autres dépôts seront donc clonés à côté du gestionnaire, sur le même volume.

Cette détection fonctionne également lorsque le dossier parent se trouve sur un disque externe ou contient des espaces dans son nom. Aucun chemin absolu propre à une machine n'est codé en dur.

Pour choisir ponctuellement un autre workspace, la variable \`BLOBORA_WORKSPACE\` reste disponible :

\`\`\`bash
BLOBORA_WORKSPACE="/Volumes/MonDisque/AutreDossier" bash ./blobora.sh
\`\`\`

## Interface du terminal

L'interface utilise des couleurs ANSI et des symboles Unicode, sans dépendance supplémentaire. Les couleurs sont automatiquement désactivées lorsque la sortie n'est pas un terminal, lorsque \`NO_COLOR\` est défini ou lorsque \`TERM=dumb\`.

Si les symboles ne sont pas correctement rendus dans le terminal, le mode ASCII peut être forcé :

\`\`\`bash
BLOBORA_ASCII=1 bash ./blobora.sh
\`\`\`

Les couleurs peuvent être désactivées en lançant le programme avec \`NO_COLOR=1\`.

## Fonctionnalités

1. **Cloner les dépôts** configurés qui ne sont pas encore présents.
2. **Vérifier les dépôts** : présence, branche, modifications locales et suivi distant.
3. **Mettre à jour les dépôts** : récupération distante et avance rapide uniquement.
4. **Diagnostic de l'environnement** : Git, Bash, droits du workspace et des dépôts, état Git local, lecture des manifestes \`.blobora-environment.json\` et des catalogues de validations \`.blobora-validation.json\` facultatifs des dépôts configurés.

Dans **Outils et environnement local → Vérifier et mettre à jour Apple Container (macOS)** (choix 7), le Manager compare la version installée à la dernière version stable officielle et propose la maintenance uniquement si elle est plus récente. Cette vérification nécessite curl et Python 3.

Le diagnostic des manifestes utilise Python 3.11+ et sa bibliothèque standard. Python reste facultatif pour le fonctionnement général du gestionnaire.

## Sécurité Git et manifestes

- Aucun \`reset --hard\`, nettoyage forcé ou écrasement de modifications locales.
- Une mise à jour est ignorée si le dépôt contient des modifications non commitées.
- Les mises à jour utilisent \`git merge --ff-only\` : aucune fusion automatique avec création de commit.
- Les manifestes et catalogues sont des données non fiables : aucune commande, script, URL ou installateur qu'ils contiennent n'est exécuté.
- Les résultats GitHub Actions sont rapprochés du SHA local exact, du workflow et du nom exact du job ; une preuve absente ou inaccessible n'est jamais assimilée à un succès.
- La collecte API est en lecture seule et facultative ; les dépôts publics fonctionnent sans jeton, les dépôts privés peuvent utiliser GH_TOKEN ou GITHUB_TOKEN.
- Une validation manuelle reste explicitement marquée comme requise.
- Les sondes de version proviennent d'un registre interne fermé.
- Les chemins de fichiers déclarés sont vérifiés pour rester dans la racine du dépôt.
- Aucune installation automatique n'est proposée.

## CI et validations

La stratégie et le périmètre des contrôles GitHub Actions sont décrits dans [docs/CI-VALIDATION.md](docs/CI-VALIDATION.md). Les validations nécessitant un moteur de conteneurs ou le matériel réel restent distinctes des tests exécutés sur les runners.

## Tests Apple Container simulés

Les commandes Apple Container sont simulées : aucun moteur réel, arrêt de service ou téléchargement d'image n'est requis.

```bash
bash ./tests/test_apple_container.sh
```

Voir [la documentation LC1](docs/LC1-APPLE-CONTAINER.md).

## Tests Git Core

\`\`\`bash
bash ./tests/test_git_core.sh
\`\`\`

La suite utilise des dépôts temporaires et ne nécessite aucun accès réseau. Voir [la documentation G2](docs/G2-TESTS.md).

## Tests du diagnostic d'environnement

\`\`\`bash
python3 -m unittest discover -s tests -p 'test_environment_manifest.py'
\`\`\`

Voir [la documentation G3](docs/G3-ENVIRONMENT-DIAGNOSTICS.md) pour le périmètre et les limites.

## Tests du catalogue de validations

```bash
python3 -m unittest discover -s tests -p 'test_validation_catalog.py'
```

Voir [docs/VALIDATION-CATALOG.md](docs/VALIDATION-CATALOG.md) pour le contrat pris en charge et [docs/GITHUB-ACTIONS-EVIDENCE.md](docs/GITHUB-ACTIONS-EVIDENCE.md) pour la collecte des preuves. Les tests du collecteur sont lancés avec `python3 -m unittest discover -s tests -p 'test_github_actions_evidence.py'`.

## Instances locales Blobora Portal

La gestion des instances Portal locales est spécifiée dans [CONTAINER-03](docs/CONTAINER-03-LOCAL-INSTANCES.md). Cette architecture prévoit un contrat CLI JSON versionné entre Local Manager et les providers du dépôt Portal, des données isolées par instance, ainsi que des sauvegardes/restaurations cohérentes. Le découpage distingue le contrat, le cycle de vie, les sauvegardes et la validation croisée ; la spécification ne signifie pas que ces commandes sont déjà implémentées.

## Architecture

- \`blobora.sh\` : point d'entrée et menus.
- \`lib/ui.sh\` : identité visuelle, couleurs, icônes et composants d'affichage.
- \`lib/git_core.sh\` : opérations Git indépendantes de l'interface et résultats normalisés internes.
- \`lib/repositories.sh\` : adaptateur CLI ; parcourt le catalogue et présente les résultats de Git Core.
- \`lib/environment.sh\` : diagnostic du système et orchestration des manifestes et catalogues.
- \`tools/environment_manifest.py\` : lecteur sûr des manifestes d'environnement v1.
- \`tools/validation_catalog.py\` : lecteur strict du catalogue CI-03 et présentation des preuves.
- \`tools/github_actions_evidence.py\` : collecteur GitHub Actions en lecture seule, lié au HEAD local exact.
- \`tools/environment_manifest.py\` : lecteur et contrôleur sûr des manifestes v1.
- \`config/repositories.conf\` : catalogue des dépôts gérés.

## Évolution transversale — Blobora Git Core

Le gestionnaire local est le premier consommateur d'un contrat Git conçu pour pouvoir être réutilisé par un futur module de Blobora Portal.

- [Contrat fonctionnel v1 et schémas JSON](docs/GIT-CORE-CONTRACT.md) (\`schemas/git-core-*.schema.json\`)
- [Architecture de Blobora Git Core](docs/GIT-CORE-ARCHITECTURE.md)
- [Première extraction G1 et API interne](docs/G1-EXTRACTION.md)
- [Tests contractuels G2](docs/G2-TESTS.md)
- [Conception du futur module Git Portal](docs/PORTAL-GIT-MODULE.md)
- [Contrat détaillé de l'adaptateur Portal G4](docs/G4-PORTAL-ADAPTER.md)
- [Feuille de route Git Core](docs/GIT-CORE-ROADMAP.md)

La première extraction G1 conserve les menus et le comportement utilisateur. L'API interne Bash est une étape d'adaptation ; l'échange JSON de bout en bout et la validation des schémas restent à réaliser avant toute intégration Web.

## Boîte à idées

Propositions à conserver et à étudier avant toute planification. Leur présence ici ne vaut pas validation d'un jalon.

- [Gestionnaire de sauvegardes de jeux et passeport numérique (macOS)](docs/boite-a-idees/gestionnaire-sauvegardes-jeux.md) — inventaire par Title ID, conservation des archives et étude des solutions open source existantes.
