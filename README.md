# Blobora Local Manager

Gestionnaire local de l'environnement de travail de l'écosystème Blobora.

## Objectifs

- Centraliser le clonage, le contrôle et la mise à jour des dépôts Blobora.
- Préparer un environnement local cohérent pour le développement et les traitements déportés.
- Détecter progressivement les outils et dépendances nécessaires à chaque projet.
- Fournir des diagnostics lisibles et des instructions d'installation vérifiables.

## Prérequis A0

- macOS ou Linux avec Bash 3.2+.
- Git installé et accessible dans le `PATH`.
- Accès réseau à GitHub pour cloner et mettre à jour les dépôts.

Le socle vise prioritairement macOS et reste compatible avec Bash 3.2, fourni historiquement avec macOS.

## Installation et lancement

Clone le gestionnaire directement dans le dossier qui doit contenir les autres dépôts Blobora :

```bash
git clone https://github.com/Geekmagfr/Blobora-Local-Manager.git
cd Blobora-Local-Manager
bash ./blobora.sh
```

Par défaut, le workspace est automatiquement défini comme **le répertoire parent de Blobora-Local-Manager**. Les autres dépôts seront donc clonés à côté du gestionnaire, sur le même volume.

Cette détection fonctionne également lorsque le dossier parent se trouve sur un disque externe ou contient des espaces dans son nom. Aucun chemin absolu propre à une machine n'est codé en dur.

Pour choisir ponctuellement un autre workspace, la variable `BLOBORA_WORKSPACE` reste disponible :

```bash
BLOBORA_WORKSPACE="/Volumes/MonDisque/AutreDossier" bash ./blobora.sh
```

## Interface du terminal

L'interface utilise des couleurs ANSI et des symboles Unicode, sans dépendance supplémentaire. Les couleurs sont automatiquement désactivées lorsque la sortie n'est pas un terminal, lorsque `NO_COLOR` est défini ou lorsque `TERM=dumb`.

Si les symboles ne sont pas correctement rendus dans le terminal, le mode ASCII peut être forcé :

```bash
BLOBORA_ASCII=1 bash ./blobora.sh
```

Les couleurs peuvent être désactivées en lançant le programme avec `NO_COLOR=1`.

## Menu A0

1. **Cloner les dépôts** configurés qui ne sont pas encore présents.
2. **Vérifier les dépôts** : présence, branche, modifications locales et suivi distant.
3. **Mettre à jour les dépôts** : récupération distante et avance rapide uniquement.
4. **Outils et environnement local** : sous-menu préparé, diagnostic détaillé prévu en A1.

## Dépôts gérés

La liste est maintenue dans `config/repositories.conf`. Format :

```text
directory|display_name|clone_url
```

Les dépôts sont clonés dans des sous-répertoires du workspace. Le dépôt Local Manager lui-même n'est pas ajouté à cette liste.

## Sécurité Git

- Aucun `reset --hard`, nettoyage forcé ou écrasement de modifications locales.
- Une mise à jour est ignorée si le dépôt contient des modifications non commitées.
- Les mises à jour utilisent `git merge --ff-only` : aucune fusion automatique avec création de commit.
- Les dépôts absents, sans branche amont ou présentant une divergence sont signalés.

## Tests Git Core

La suite de régression de l'API interne est exécutable sans accès réseau :

```bash
bash ./tests/test_git_core.sh
```

Elle utilise des dépôts temporaires et couvre les scénarios de clonage, inspection, dépôt sale, branche amont, récupération distante, fast-forward et divergence. Voir [la documentation G2](docs/G2-TESTS.md) pour le périmètre et les limites.

## Architecture

- `blobora.sh` : point d'entrée et menus.
- `lib/ui.sh` : identité visuelle, couleurs, icônes et composants d'affichage.
- `lib/git_core.sh` : opérations Git indépendantes de l'interface et résultats normalisés internes.
- `lib/repositories.sh` : adaptateur CLI ; parcourt le catalogue et présente les résultats de Git Core.
- `config/repositories.conf` : catalogue des dépôts gérés.
- `docs/A0-SCOPE.md` : périmètre et critères d'acceptation.

## Feuille de route

- **A0 — Socle :** menus et gestion des dépôts Git.
- **A0.1 — Interface terminal :** identité visuelle, couleurs, icônes et affichage dégradé.
- **A1 — Diagnostic :** inventaire du système et des outils installés.
- **A2 — Installation assistée :** commandes et liens officiels d'installation.
- **A3 — Dépendances projets :** déclarations propres à chaque dépôt.
- **A4 — Traitements locaux :** orchestration des outils et tâches déportées.


## Évolution transversale — Blobora Git Core

Le gestionnaire local est le premier consommateur d'un contrat Git conçu pour pouvoir être réutilisé par un futur module de Blobora Portal.

- [Contrat fonctionnel v1 et schémas JSON](docs/GIT-CORE-CONTRACT.md) (`schemas/git-core-*.schema.json`)
- [Architecture de Blobora Git Core](docs/GIT-CORE-ARCHITECTURE.md)
- [Première extraction G1 et API interne](docs/G1-EXTRACTION.md)
- [Tests contractuels G2](docs/G2-TESTS.md)
- [Conception du futur module Git Portal](docs/PORTAL-GIT-MODULE.md)
- [Feuille de route Git Core](docs/GIT-CORE-ROADMAP.md)

La première extraction G1 conserve les menus et le comportement utilisateur. L'API interne Bash est une étape d'adaptation ; la suite G2 teste ses comportements, mais l'échange JSON de bout en bout et la validation des schémas restent à réaliser avant toute intégration Web.
