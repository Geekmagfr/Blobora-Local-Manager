# Feuille de route — Blobora Git Core

**Statut :** G0 est spécifié en version de conception 0.1.0. G1 dispose d'une première extraction du moteur dans une branche de travail ; il reste à valider par tests et revue. Une étape n'est terminée qu'après implémentation, tests exécutés et validation.

| Étape | Objectif | Résultat attendu | Dépendances |
|---|---|---|---|
| G0 | Stabiliser le contrat | Contrat JSON v1, opérations, résultats, codes d'erreur, schémas et règles de sécurité documentés | A0 existant — spécification 0.1.0 publiée |
| G1 | Découpler Local Manager | Première bibliothèque Git Core sans dépendance UI ; adaptateur CLI séparé ; résultats internes alignés sémantiquement sur G0 | G0 |
| G2 | Tests contractuels | Jeux de tests couvrant dépôts propres/sales, divergence, branche amont absente, erreurs et chemins | G0–G1 |
| G3 | Diagnostic local | Version Git, capacités, racines, permissions et état des dépôts | A1 |
| G4 | Préparer l'adaptateur Portal | Contrat d'exécution, configuration serveur, permissions et audit définis dans Portal | G0–G2 |
| G5 | Module Portal en lecture | Liste, état, diagnostic, historique et différences bornées | G4 + restriction d'environnement disponible dans Portal |
| G6 | Écritures contrôlées | Clone, fetch et fast-forward avec confirmation, permissions et audit | G5 |
| G7 | Fournisseurs distants | API GitHub/GitLab isolées et credentials à privilèges minimaux | G5 |
| G8 | Évaluer un moteur commun | Décider, sur preuves, si un exécutable autonome JSON vaut mieux que deux adaptateurs natifs | G2 + G5 |

## Précision sur G1\n\nLa première extraction expose une API interne Bash (fonctions et champs de résultat) afin de préserver la compatibilité macOS/Bash 3.2 sans ajouter de dépendance JSON. Elle n'est pas encore le transport JSON public décrit par G0. La sérialisation/désérialisation JSON, la validation par schémas et les tests contractuels inter-adaptateurs restent dans G2/G4 avant l'intégration Portal.\n\n## Règles de progression

- Une étape est terminée seulement après implémentation, tests exécutés et validation.
- Une PR par étape ou unité cohérente, sans mélanger refonte fonctionnelle et évolution graphique.
- Ne pas commencer G5 avant que Portal applique réellement la restriction environnements au niveau du noyau.
- La production est interdite pour le module Portal tant que cette règle est retenue.
- Les opérations d'écriture restent désactivées tant que permissions, racines autorisées, audit et tests de non-régression ne sont pas en place.

## Relation avec la feuille de route A0–A4 du Local Manager

Les étapes G0–G2 complètent le socle A0. G3 s'appuie sur A1 et A3. G4–G8 sont une trajectoire d'intégration distincte ; elles ne doivent pas retarder les fonctions locales prévues du Local Manager.
