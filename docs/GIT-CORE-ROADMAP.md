# Feuille de route — Blobora Git Core

**Statut :** G0, G1 et G2 sont fusionnées dans \`main\`. G3 ajoute le diagnostic local et la lecture sûre des manifestes d'environnement.

| Étape | Objectif | Résultat attendu | Dépendances |
|---|---|---|---|
| G0 | Stabiliser le contrat | Contrat JSON v1, opérations, résultats, codes d'erreur, schémas et règles de sécurité documentés | A0 existant — fusionné |
| G1 | Découpler Local Manager | Première bibliothèque Git Core sans dépendance UI ; adaptateur CLI séparé ; résultats internes alignés sémantiquement sur G0 | G0 — fusionné |
| G2 | Tests contractuels | Jeux de tests couvrant dépôts propres/sales, divergence, branche amont absente, erreurs et chemins | G0–G1 — fusionné |
| G3 | Diagnostic local | Version Git, capacités, racines, permissions, état des dépôts et inventaire des besoins déclarés | A1 + manifeste du template |
| G4 | Préparer l'adaptateur Portal | Contrat PHP natif, configuration serveur, racines autorisées, permissions, audit, verrous et tests de sécurité spécifiés | G0–G3 — en cours |
| G5 | Module Portal en lecture | Liste, état, diagnostic, historique et différences bornées | G4 + restriction d'environnement disponible dans Portal |
| G6 | Écritures contrôlées | Clone, fetch et fast-forward avec confirmation, permissions et audit | G5 |
| G7 | Fournisseurs distants | API GitHub/GitLab isolées et credentials à privilèges minimaux | G5 |
| G8 | Évaluer un moteur commun | Décider, sur preuves, si un exécutable autonome JSON vaut mieux que deux adaptateurs natifs | G2 + G5 |

## G4 — Périmètre Portal

G4 définit un adaptateur PHP natif qui exécute Git sur le serveur Portal avec des arguments séparés. Il ne dépend pas du Local Manager Bash et ne crée pas de service HTTP ou de démon. G5 sera strictement en lecture seule ; fetch, clone et fast-forward sont reportés à G6. Le module est réservé aux environnements hors production via le manifeste Portal, filtré par le noyau.

## Précision sur G1

G1 expose une API interne Bash (fonctions et champs de résultat) afin de préserver la compatibilité macOS/Bash 3.2 sans ajouter de dépendance JSON. Elle n'est pas encore le transport JSON public décrit par G0. La sérialisation/désérialisation JSON, la validation par schémas et les tests contractuels inter-adaptateurs restent à réaliser avant l'adaptateur Portal.

## Règles de progression

- Une étape est terminée seulement après implémentation, tests exécutés et validation.
- Une PR par étape ou unité cohérente, sans mélanger refonte fonctionnelle et évolution graphique.
- Ne pas commencer G5 avant que Portal applique réellement la restriction environnements au niveau du noyau.
- La production est interdite pour le module Portal tant que cette règle est retenue.
- Les opérations d'écriture restent désactivées tant que permissions, racines autorisées, audit et tests de non-régression ne sont pas en place.

## Relation avec la feuille de route A0–A4 du Local Manager

Les étapes G0–G3 complètent le socle A0 et amorcent A1/A3. G4–G8 sont une trajectoire d'intégration distincte ; elles ne doivent pas retarder les fonctions locales prévues du Local Manager.
