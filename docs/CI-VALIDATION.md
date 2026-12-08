# CI — Contrôles automatisés de Blobora Local Manager

## Objectif

La CI vérifie les contrôles déterministes du gestionnaire sur des runners GitHub Actions. Elle complète les essais locaux et la revue humaine ; elle ne remplace pas les essais sur le poste réel du mainteneur.

## Déclencheurs et périmètre

- Chaque pull request qui modifie le code, les tests, les schémas, la configuration, les manifestes, la documentation ou les workflows concernés.
- Les pushes sur les branches, limités aux mêmes familles de fichiers.
- Déclenchement manuel via `workflow_dispatch`.

Les filtres de chemins sont maintenus dans `.github/workflows/git-core-tests.yml`. Toute nouvelle famille de fichiers qui influence les contrôles doit être ajoutée aux filtres dans la même PR.

## Contrôles exécutés

| Job | Matrice | Contrôles |
|---|---|---|
| Git Core | Ubuntu et macOS | Versions Bash/Git, syntaxe Bash, tests de régression Git Core sur dépôts temporaires |
| Manifestes, catalogue et preuves CI | Python 3.11 et 3.13 sur Ubuntu ; Python 3.11 sur macOS | Parse JSON, compilation Python, tests des lecteurs de manifestes/catalogues et du collecteur GitHub Actions (HTTP simulé) |

Les commandes de référence sont :

```bash
bash -n blobora.sh lib/*.sh tests/*.sh
bash ./tests/test_git_core.sh
python -m json.tool .blobora-environment.json
python -m json.tool schemas/git-core-request.schema.json
python -m json.tool schemas/git-core-response.schema.json
python -m py_compile tools/environment_manifest.py tools/validation_catalog.py tools/github_actions_evidence.py tests/test_environment_manifest.py tests/test_validation_catalog.py tests/test_github_actions_evidence.py
python -m unittest discover -s tests -p 'test_environment_manifest.py' -v
python -m unittest discover -s tests -p 'test_validation_catalog.py' -v
python -m unittest discover -s tests -p 'test_github_actions_evidence.py' -v
```

## Sécurité et coût

- Les workflows disposent uniquement de `contents: read`.
- Les jobs ont un délai maximal explicite et les exécutions obsolètes d'une même branche peuvent être annulées.
- Les tests Git utilisent des dépôts temporaires et ne nécessitent pas d'accès réseau.
- Les tests de manifestes utilisent la bibliothèque standard Python ; aucun paquet tiers n'est installé.
- Les moteurs de conteneurs et outils listés dans les manifestes ne sont jamais installés ni exécutés par cette CI. Les tests du collecteur GitHub Actions utilisent un client HTTP simulé : aucun accès réseau ni jeton n'est requis.

Le fonctionnement et les états de la collecte réelle sont décrits dans [docs/GITHUB-ACTIONS-EVIDENCE.md](GITHUB-ACTIONS-EVIDENCE.md).

## Limites et validations manuelles

La CI ne prouve pas le comportement sur chaque Mac, disque externe, configuration Bash, moteur de conteneurs ou installation réelle. Les tests Apple Container, Docker, les interfaces graphiques et les opérations sur les données du poste restent des validations locales distinctes. Un test simulé n'est pas présenté comme un test matériel réel.
