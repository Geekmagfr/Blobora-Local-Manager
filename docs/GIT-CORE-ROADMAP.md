# Feuille de route — Blobora Git Core

**Progression :** ☑ G0 · ☑ G1 · ☑ G2 · ☑ G3 · ☑ G4 · ◐ G5 · ☐ G6 · ☐ G7 · ☐ G8

**Statut :** G0 à G4 sont livrées et fusionnées dans `main`. G5 est en cours dans `Geekmagfr/Blobora-Portal` : GIT-01A est fusionnée (PR #95) ; GIT-01B est la prochaine tranche.

| État | Étape | Objectif | Résultat attendu | Dépendances |
|---|---|---|---|---|
| ☑ | G0 | Stabiliser le contrat | Contrat JSON v1, opérations, résultats, codes d'erreur, schémas et règles de sécurité documentés | A0 existant — fusionné |
| ☑ | G1 | Découpler Local Manager | Première bibliothèque Git Core sans dépendance UI ; adaptateur CLI séparé ; résultats internes alignés sémantiquement sur G0 | G0 — fusionné |
| ☑ | G2 | Tests contractuels | Jeux de tests couvrant dépôts propres/sales, divergence, branche amont absente, erreurs et chemins | G0–G1 — fusionné |
| ☑ | G3 | Diagnostic local | Version Git, capacités, racines, permissions, état des dépôts et inventaire des besoins déclarés | A1 + manifeste du template |
| ☑ | G4 | Préparer l'adaptateur Portal | Contrat PHP natif, configuration serveur, racines autorisées, permissions, audit, verrous et tests de sécurité spécifiés | G0–G3 — spécification livrée (PR #8) |
| ◐ | G5 | Module Portal en lecture | Liste, état, diagnostic, historique et différences bornées | G4 livré + noyau Portal 1.26.0 — GIT-01A livrée ; GIT-01B à réaliser |
| ☐ | G6 | Écritures contrôlées | Clone, fetch et fast-forward avec confirmation, permissions et audit | G5 |
| ☐ | G7 | Fournisseurs distants | API GitHub/GitLab isolées et credentials à privilèges minimaux | G5 |
| ☐ | G8 | Évaluer un moteur commun | Décider, sur preuves, si un exécutable autonome JSON vaut mieux que deux adaptateurs natifs | G2 + G5 |

## G4 — Périmètre Portal

**Statut :** spécification préparatoire terminée et fusionnée dans la PR #8. Le prérequis de restriction des environnements est désormais appliqué par le noyau Portal (ADR 0045, noyau 1.26.0). L'implémentation du module est suivie dans `Geekmagfr/Blobora-Portal`, roadmap `modules/git/ROADMAP.md` (GIT-01). GIT-01A est livrée et fusionnée (PR #95) ; GIT-01B reste à réaliser.

G4 définit un adaptateur PHP natif qui exécute Git sur le serveur Portal avec des arguments séparés. Il ne dépend pas du Local Manager Bash et ne crée pas de service HTTP ou de démon. G5 sera strictement en lecture seule ; fetch, clone et fast-forward sont reportés à G6. Le module est réservé aux environnements hors production via le manifeste Portal, filtré par le noyau.

## Précision sur G1

G1 expose une API interne Bash (fonctions et champs de résultat) afin de préserver la compatibilité macOS/Bash 3.2 sans ajouter de dépendance JSON. Elle n'est pas encore le transport JSON public décrit par G0. La sérialisation/désérialisation JSON, la validation par schémas et les tests contractuels inter-adaptateurs restent à réaliser avant l'adaptateur Portal.

## Nouvelle installation — instances Portal locales

Cette évolution concerne le **menu principal de Blobora Local Manager** et reste distincte du module Git Portal.

L'objectif est de permettre de créer et gérer plusieurs instances Portal locales, en réutilisant autant que possible l'environnement de développement existant dans le dépôt Blobora Portal (Apache/PHP, MariaDB et services associés).

### Moteurs de conteneurs : priorité Docker, option Apple Container

Le gestionnaire doit proposer le choix du moteur lors de la création ou de la configuration d'une instance :

1. **Docker — moteur de référence et choix prioritaire.** Il doit être privilégié pour la compatibilité multiplateforme (macOS, Linux et Windows), la disponibilité de Docker Compose et la réutilisation du stack de développement existant de Portal.
2. **Apple Container — moteur alternatif facultatif sur macOS.** Il doit être proposé uniquement lorsque l'outil est installé et que les capacités requises sont vérifiées. Il ne doit pas être présenté comme disponible sur Linux ou Windows.

L'architecture du gestionnaire doit isoler le moteur derrière un adaptateur/provider afin que les fonctions de gestion d'instances ne dépendent pas directement de commandes propres à Docker. Le provider Docker est le chemin de référence. Le provider Apple Container devra utiliser ses propres mécanismes et ne pourra réutiliser les fichiers Compose que si une compatibilité réelle est démontrée ; ne pas supposer une compatibilité complète avec Docker Compose.

Avant de proposer Apple Container pour un déploiement Portal, vérifier et tester la prise en charge effective des éléments nécessaires : images OCI, réseau entre services, publication des ports, montages persistants, démarrage coordonné Apache/PHP et SQL, contrôles de santé, arrêt/recréation et conservation des données. Si une capacité manque, l'interface doit l'indiquer clairement et proposer Docker plutôt que dégrader silencieusement l'environnement.

Le diagnostic des prérequis doit détecter les moteurs installés, leurs versions et les capacités utiles. Le choix du moteur est enregistré dans la configuration de chaque instance ; une instance existante ne doit jamais changer de moteur implicitement.

### Création d'une instance

Le menu « Nouvelle installation » doit permettre de :
- créer une instance avec un identifiant/dossier propre, choisi par l'utilisateur ;
- choisir le moteur : Docker (par défaut/recommandé) ou Apple Container (macOS uniquement, si compatible) ;
- choisir un profil : **installation prête à tester** (Portal installé et configuré) ou **préinstallation** (fichiers Portal déployés, serveur Apache/PHP prêt, base et utilisateur SQL créés, assistant d'installation à terminer dans le navigateur) ;
- vérifier les prérequis du moteur sélectionné, les ports et l'espace disponible avant déploiement ;
- attribuer des ports locaux disponibles sans collision avec les autres instances ;
- afficher l'URL locale et les informations nécessaires pour accéder à l'instance, sans exposer de secrets dans les journaux.

### Isolation et persistance obligatoires

Chaque instance est autonome et possède ses propres conteneurs, sa configuration et ses données persistantes. Les données doivent survivre à l'arrêt, à la suppression et à la recréation des conteneurs, ainsi qu'à la création d'autres instances de test.

- Un stockage SQL dédié par instance.
- Un stockage persistant dédié aux fichiers et données Portal (configuration, médias, extensions et autres fichiers générés).
- Des volumes nommés ou des répertoires hôtes dédiés, avec des noms et chemins déterministes propres à l'instance, selon les capacités du moteur choisi.
- Aucun volume ni répertoire de données partagé par défaut entre deux instances.
- Les fichiers de définition et la configuration de chaque instance sont conservés dans le workspace, dans un répertoire tel que `local-instances/<identifiant>/`.
- La suppression/recréation des conteneurs ne doit jamais supprimer implicitement les données. Les commandes de type `docker compose down -v` sont interdites dans les parcours ordinaires du gestionnaire ; les opérations équivalentes doivent être proscrites pour tout autre moteur.

### Gestion du cycle de vie

Un futur menu « Gestion des instances » devra permettre de lister, démarrer, arrêter, inspecter et ouvrir les instances dans le navigateur. Il devra distinguer clairement :
- la suppression/recréation des conteneurs, qui conserve les données ;
- la suppression d'une instance avec conservation éventuelle des données ;
- la suppression définitive des données persistantes, qui exige une confirmation explicite et non ambiguë.

La sauvegarde et la restauration d'une instance (base SQL et fichiers Portal cohérents) font partie du périmètre à prévoir. Les opérations destructives doivent être explicites, journalisées et protégées contre les erreurs de sélection d'instance.

### Principes d'implémentation

- Réutiliser et adapter les fichiers Compose et conventions du dépôt Portal pour le provider Docker ; ne pas copier aveuglément une configuration qui deviendrait obsolète.
- Garder chaque instance indépendante, afin qu'une instance principale puisse rester en fonctionnement pendant que des instances éphémères de test sont créées et détruites.
- Ne jamais exécuter des scripts ou commandes provenant d'un dépôt ou manifeste sans contrôle ; les modèles et définitions d'environnement utilisés doivent être issus du dépôt/version de confiance sélectionné.
- Conserver la compatibilité du gestionnaire avec macOS/Bash 3.2 ; les moteurs de conteneurs sont des dépendances facultatives, vérifiées au moment de cette fonctionnalité.
- Cette fonctionnalité doit être développée dans des PR dédiées, séparées des étapes Git Core G5 et suivantes.

## Règles de progression

- Une étape est terminée seulement après implémentation, tests exécutés et validation.
- Une PR par étape ou unité cohérente, sans mélanger refonte fonctionnelle et évolution graphique.
- Ne pas commencer G5 avant que Portal applique réellement la restriction environnements au niveau du noyau.
- La production est interdite pour le module Portal tant que cette règle est retenue.
- Les opérations d'écriture restent désactivées tant que permissions, racines autorisées, audit et tests de non-régression ne sont pas en place.

## Relation avec la feuille de route A0–A4 du Local Manager

Les étapes G0–G3 complètent le socle A0 et amorcent A1/A3. G4–G8 sont une trajectoire d'intégration distincte ; elles ne doivent pas retarder les fonctions locales prévues du Local Manager. La création et la gestion d'instances Portal locales constituent une piste fonctionnelle indépendante, qui sera planifiée et livrée séparément.


## LC1 — Diagnostic et maintenance d'Apple Container

**Statut :** terminée et fusionnée dans la PR #15 (commit `42133081d58dcaf0799cf75ef9cf412f7111983e`).

Cette étape concerne le **menu Outils de `blobora.sh`**. Elle constitue une fonction locale indépendante de Git Core et prépare l'utilisation future d'Apple Container comme moteur alternatif sur macOS. Elle ne met pas encore en œuvre le déploiement d'instances Portal.

### Informations de compatibilité matérielle et système

Le diagnostic doit afficher les sorties réelles des commandes suivantes, sans les réduire à une simple détection :

```bash
uname -m
sw_vers
```

Le résultat doit permettre d'identifier l'architecture matérielle et la version/build de macOS. Le gestionnaire doit ensuite confronter ces informations aux prérequis Apple Container documentés pour la version installée, et présenter un verdict explicite. Une architecture ou une version inconnue ne doit jamais être déclarée compatible par défaut.

### Vérification du fonctionnement Apple Container

Le menu doit distinguer au minimum les états suivants :

- **Non applicable** : système autre que macOS ou plateforme non prise en charge.
- **Non installé** : exécutable `container` absent du PATH.
- **Installé mais indisponible** : outil présent, mais service/système de conteneurs arrêté ou inaccessible.
- **Opérationnel** : contrôles de disponibilité réussis et test fonctionnel non destructif concluant.
- **Dégradé / non vérifié** : prérequis partiels, version inconnue ou test impossible.

Le contrôle doit vérifier la présence de l'outil, identifier sa version, vérifier l'état du système Apple Container et réaliser un test fonctionnel réel, non destructif et reproductible. Les commandes de diagnostic doivent être adaptées aux commandes effectivement exposées par la version installée : ne pas supposer que l'interface Apple Container est identique à Docker. Si le test nécessite de télécharger une image, l'indiquer clairement et isoler/nettoyer les ressources temporaires créées par le test. Ne jamais arrêter ou supprimer les conteneurs de l'utilisateur pendant un simple diagnostic.

### Mise à jour Apple Container

Ajouter une entrée explicite dans le menu Outils pour lancer la procédure de mise à jour demandée :

```bash
container system stop
/usr/local/bin/update-container.sh
```

Le gestionnaire doit :
- vérifier au préalable la présence et l'accessibilité du script de mise à jour ;
- expliquer que l'arrêt du système Apple Container peut interrompre les conteneurs en cours ;
- demander une confirmation explicite avant d'exécuter la séquence ;
- exécuter les deux commandes dans l'ordre indiqué et ne pas lancer le script si l'arrêt échoue ;
- afficher et journaliser le résultat de chaque étape, sans masquer les codes de retour ;
- relancer ensuite les contrôles de disponibilité et afficher le résultat post-mise à jour ;
- signaler clairement toute intervention manuelle nécessaire, sans prétendre qu'une mise à jour a réussi si le script retourne une erreur.

Le chemin du script est celui demandé à ce stade ; il devra être configurable ou vérifié explicitement si les installations cibles utilisent un autre emplacement.

### Critères d'acceptation

- Le menu Outils présente les informations `uname -m` et `sw_vers` sur macOS.
- Le verdict de compatibilité matérielle/système est distinct de l'état de fonctionnement du service.
- L'absence d'Apple Container ne bloque pas les autres fonctions de Blobora Local Manager.
- Le diagnostic n'arrête, ne met à jour et ne supprime aucune ressource utilisateur.
- La mise à jour requiert une confirmation et respecte strictement l'ordre arrêt puis script.
- Les erreurs et codes de retour sont visibles et consignés dans le journal.
- Les tests automatisés couvrent les cas macOS/non-macOS, outil absent, service indisponible, test fonctionnel réussi/échoué, script absent, échec de l'arrêt et échec de mise à jour ; ils utilisent des commandes simulées et n'exécutent pas de mise à jour réelle.
- La compatibilité Bash 3.2 est conservée pour le code d'interface et d'orchestration.

Cette étape devra être réalisée dans une PR dédiée. Elle ne doit pas rendre Apple Container obligatoire : Docker reste le moteur de référence multiplateforme et Apple Container demeure une option réservée aux environnements macOS compatibles.
