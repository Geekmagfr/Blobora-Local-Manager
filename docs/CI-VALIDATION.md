# CI — Contrôles automatisés de Blobora Local Manager

## Objectif

La CI vérifie les contrôles déterministes du gestionnaire sur des runners GitHub Actions. Elle complète les essais locaux et la revue humaine ; elle ne remplace pas les essais sur le poste réel du mainteneur.

## Déclencheurs et périmètre

- Toutes les pull requests sont qualifiées dans le workflow ; cela permet de conserver un contrôle documentaire visible sans déclencher la matrice applicative pour un changement Markdown seul.
- Les pushes sur les branches déclenchent les tests applicatifs uniquement pour les familles de fichiers exécutables, de configuration, de schéma, de test ou de workflow.
- Déclenchement manuel via `workflow_dispatch`.

Le job de qualification distingue trois familles : application, documentation/outillage documentaire et workflows GitHub Actions. Une PR exclusivement documentaire lance le contrôle léger des liens locaux, des clôtures de blocs Markdown et compile le vérificateur documentaire ; les jobs Bash/macOS et Python sont ignorés. Une modification limitée aux workflows déclenche une analyse syntaxique YAML dédiée, sans lancer la matrice applicative. Une PR mixte lance toutes les familles pertinentes. Les filtres de déclenchement des pushes restent limités aux fichiers qui justifient les tests applicatifs.

## Contrôles exécutés

| Job | Matrice | Contrôles |
|---|---|---|
| Git Core | Ubuntu et macOS | Versions Bash/Git, syntaxe Bash, tests de régression Git Core sur dépôts temporaires |
| Manifestes, catalogue et preuves CI | Python 3.11 et 3.13 sur Ubuntu ; Python 3.11 sur macOS | Parse JSON, compilation Python, tests des lecteurs de manifestes/catalogues et du collecteur GitHub Actions (HTTP simulé) et politique d'attestation du laboratoire (API et gh simulés) |

Les commandes de référence sont :

```bash
bash -n blobora.sh lib/*.sh tests/*.sh
bash ./tests/test_git_core.sh
python -m json.tool .blobora-environment.json
python -m json.tool schemas/git-core-request.schema.json
python -m json.tool schemas/git-core-response.schema.json
python -m py_compile tools/environment_manifest.py tools/validation_catalog.py tools/github_actions_evidence.py tools/verify_checkout_lab.py tests/test_verify_checkout_lab.py tests/test_environment_manifest.py tests/test_validation_catalog.py tests/test_github_actions_evidence.py
python -m unittest discover -s tests -p 'test_environment_manifest.py' -v
python -m unittest discover -s tests -p 'test_validation_catalog.py' -v
python -m unittest discover -s tests -p 'test_github_actions_evidence.py' -v
python -m unittest discover -s tests -p 'test_verify_checkout_lab.py' -v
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

Le parseur du rapport de stockage Portal (test_storage_report.py) est contrôlé dans la matrice Python Linux/macOS : schéma versionné, valeurs inconnues, rejet des rapports invalides. Ces tests ne lancent aucun moteur de conteneurs.

Le collecteur de stockage approuvé est testé par `test_collect_storage.py` (empreinte, refus, paramètres isolés, rapports et erreurs simulés). Les tests Bash vérifient également la confirmation et les arguments depuis le menu. Aucun fournisseur Portal réel ni moteur n'est lancé en CI.
