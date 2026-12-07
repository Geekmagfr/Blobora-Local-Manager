# Feuille de route — Blobora Git Core

**Statut :** G0, G1 et G2 sont fusionnées dans `main`. G3 ajoute le diagnostic local et la lecture sûre des manifestes d'environnement.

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

## Nouvelle installation — instances Portal locales

Cette évolution concerne le **menu principal de Blobora Local Manager** et reste distincte du module Git Portal.

L'objectif est de permettre de créer et gérer plusieurs instances Portal locales de test, en s'appuyant en priorité sur l'environnement Docker Compose de développement déjà présent dans le dépôt Blobora Portal (Apache/PHP, MariaDB et services associés), plutôt que de maintenir un second stack technique divergent.

### Création d'une instance

Le menu « Nouvelle installation » doit permettre de :
- créer une instance avec un identifiant/dossier propre, choisi par l'utilisateur ;
- choisir un profil : **installation prête à tester** (Portal installé et configuré) ou **préinstallation** (fichiers Portal déployés, serveur Apache/PHP prêt, base et utilisateur SQL créés, assistant d'installation à terminer dans le navigateur) ;
- vérifier les prérequis Docker et Docker Compose, les ports et l'espace disponible avant déploiement ;
- attribuer des ports locaux disponibles sans collision avec les autres instances ;
- afficher l'URL locale et les informations nécessaires pour accéder à l'instance, sans exposer de secrets dans les journaux.

### Isolation et persistance obligatoires

Chaque instance est autonome et possède ses propres conteneurs, sa configuration et ses données persistantes. Les données doivent survivre à l'arrêt, à la suppression et à la recréation des conteneurs, ainsi qu'à la création d'autres instances de test.

- Un stockage SQL dédié par instance.
- Un stockage persistant dédié aux fichiers et données Portal (configuration, médias, extensions et autres fichiers générés).
- Des volumes Docker nommés ou des répertoires hôtes dédiés, avec des noms et chemins déterministes propres à l'instance.
- Aucun volume ni répertoire de données partagé par défaut entre deux instances.
- Les fichiers Compose et la configuration de chaque instance sont conservés dans le workspace, dans un répertoire tel que `local-instances/<identifiant>/`.
- La suppression/recréation des conteneurs ne doit jamais supprimer implicitement les données. Les commandes de type `docker compose down -v` sont interdites dans les parcours ordinaires du gestionnaire.

### Gestion du cycle de vie

Un futur menu « Gestion des instances » devra permettre de lister, démarrer, arrêter, inspecter et ouvrir les instances dans le navigateur. Il devra distinguer clairement :
- la suppression/recréation des conteneurs, qui conserve les données ;
- la suppression d'une instance avec conservation éventuelle des données ;
- la suppression définitive des données persistantes, qui exige une confirmation explicite et non ambiguë.

La sauvegarde et la restauration d'une instance (base SQL et fichiers Portal cohérents) font partie du périmètre à prévoir. Les opérations destructives doivent être explicites, journalisées et protégées contre les erreurs de sélection d'instance.

### Principes d'implémentation

- Réutiliser et adapter les fichiers Compose et conventions du dépôt Portal ; ne pas copier aveuglément une configuration qui deviendrait obsolète.
- Garder chaque instance indépendante, afin qu'une instance principale puisse rester en fonctionnement pendant que des instances éphémères de test sont créées et détruites.
- Ne jamais exécuter des scripts ou commandes provenant d'un dépôt ou manifeste sans contrôle ; les modèles Compose utilisés doivent être issus du dépôt/version de confiance sélectionné.
- Conserver la compatibilité du gestionnaire avec macOS/Bash 3.2 ; Docker est une dépendance facultative, vérifiée au moment de cette fonctionnalité.
- Cette fonctionnalité doit être développée dans des PR dédiées, séparées des étapes Git Core G5 et suivantes.

## Règles de progression

- Une étape est terminée seulement après implémentation, tests exécutés et validation.
- Une PR par étape ou unité cohérente, sans mélanger refonte fonctionnelle et évolution graphique.
- Ne pas commencer G5 avant que Portal applique réellement la restriction environnements au niveau du noyau.
- La production est interdite pour le module Portal tant que cette règle est retenue.
- Les opérations d'écriture restent désactivées tant que permissions, racines autorisées, audit et tests de non-régression ne sont pas en place.

## Relation avec la feuille de route A0–A4 du Local Manager

Les étapes G0–G3 complètent le socle A0 et amorcent A1/A3. G4–G8 sont une trajectoire d'intégration distincte ; elles ne doivent pas retarder les fonctions locales prévues du Local Manager. La création et la gestion d'instances Portal locales constituent une piste fonctionnelle indépendante, qui sera planifiée et livrée séparément.
