# Catalogue déclaratif de validations

## Lecture par Local Manager

Blobora Local Manager reconnaît le fichier facultatif `.blobora-validation.json` à la racine d'un dépôt. Il applique le contrat CI-03 v1 défini par le dépôt Blobora Project Template.

La lecture est indépendante du manifeste d'environnement `.blobora-environment.json`. Un projet peut déclarer ses besoins techniques sans déclarer de contrôles, et inversement. Le catalogue est facultatif et son format est défini par CI-03 dans `Blobora-Project-Template`.

## Comportement actuel

- Fichier absent : information affichée, sans rendre le diagnostic global invalide.
- JSON illisible ou contrat invalide : erreur de diagnostic avec détails.
- Catalogue valide : affichage du projet, du nombre de contrôles, de leur niveau, de leur gate, de leur applicabilité à la plateforme et de la référence workflow/job éventuelle.
- Contrôle manuel : état `MANUAL REQUIRED`.
- Contrôle GitHub Actions : état `PREUVE NON COLLECTÉE`.

**Aucun état de réussite n'est calculé dans cette étape.** Local Manager ne contacte pas GitHub, n'inspecte pas les workflows, n'interprète pas les noms de jobs et n'exécute aucun contenu du catalogue. Les références workflow/job sont affichées comme de simples localisateurs.

## Sécurité

Le lecteur utilise uniquement la bibliothèque standard Python. Il rejette les propriétés inconnues, les identifiants dupliqués, les modes incohérents, les références workflow mal formées et les tentatives de traversée de chemin. Le fichier catalogue lui-même ne peut pas être un lien symbolique.

Aucun champ de commande, script, argument, shell, installateur ou URL d'exécution n'est accepté. Les workflows versionnés restent la seule source de vérité des commandes et conditions exécutées.

## Contrat et évolution

La version prise en charge est `schema_version: 1`. Une version inconnue est refusée ; le lecteur ne tente pas d'interprétation permissive. Les règles de validation sont couvertes par les tests unitaires de `tests/test_validation_catalog.py`.

Cette première intégration ne collecte pas encore les résultats CI. Une étape ultérieure pourra ajouter un fournisseur de preuves GitHub Actions, en reliant obligatoirement les exécutions au commit exact et en conservant les statuts normalisés CI-01.
