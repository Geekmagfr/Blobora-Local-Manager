# CONTAINER-03 — Gestion des instances Portal locales

**Statut :** spécification d'intégration  
**Dépendances :** ADR 0050 et CONTAINER-01/02 dans `Geekmagfr/Blobora-Portal`  
**Consommateur :** Blobora Local Manager

## 1. Objectif et responsabilités

CONTAINER-03 relie le gestionnaire local aux providers de la stack Portal, sans déplacer la définition des services ni réimplémenter les commandes des moteurs.

- **Blobora Local Manager** possède l'interface utilisateur, le catalogue des instances, les confirmations, les journaux et les parcours de sauvegarde/restauration.
- **Blobora Portal** reste propriétaire de `docker/stack.json`, de son schéma, des Dockerfiles/configurations et des adaptateurs de runtime.
- **Docker Compose** reste le provider de référence et le choix recommandé.
- **Apple Container** reste facultatif, réservé à macOS Apple Silicon compatible. Le gestionnaire ne doit jamais le proposer si le diagnostic du provider échoue.

Le gestionnaire ne construit pas lui-même des commandes Docker ou Apple Container. Il appelle une interface CLI versionnée et documentée fournie par le dépôt Portal. Il n'exécute jamais de commande issue d'un manifeste ou d'une configuration d'instance.

## 2. Contrat entre les dépôts

Le contrat CLI du provider Portal doit être indépendant du moteur et produire des résultats structurés JSON sur stdout. Les diagnostics destinés à l'humain et les erreurs techniques vont sur stderr. Les codes de sortie sont stables : succès, avertissement/résultat partiel, erreur de prérequis, erreur d'opération et conflit d'état.

Actions attendues :

| Action | Effet |
|---|---|
| `doctor` | Détecter le moteur, sa version, la plateforme et les capacités requises, sans modifier l'environnement |
| `plan` | Afficher les ressources et opérations prévues, sans les créer |
| `list` | Lister les instances gérées et leur moteur |
| `create` | Préparer une instance isolée depuis une version/révision Portal de confiance |
| `start` / `stop` | Démarrer ou arrêter les conteneurs sans toucher aux données |
| `status` | État des services, ports, URL et santé |
| `backup` | Produire une sauvegarde cohérente de la base et des fichiers persistants |
| `restore` | Vérifier puis restaurer une sauvegarde après confirmation explicite |
| `recreate` | Recréer les conteneurs en conservant toutes les données persistantes |
| `remove` | Retirer les conteneurs et la configuration de gestion, avec choix distinct de conservation des données |

Chaque requête précise un identifiant d'instance et une version de contrat. Le provider valide strictement les champs, les identifiants, les chemins et les options autorisées. Le gestionnaire transmet les arguments séparément, sans shell, et ne compose jamais une ligne de commande à partir de données saisies.

Le contrat doit permettre de détecter une incompatibilité de version avant toute opération. Une version de provider inconnue ou une capacité non prise en charge entraîne un refus explicite et une recommandation Docker si Apple Container est sélectionné.

## 3. Catalogue et stockage des instances

Le répertoire par défaut est `<workspace>/local-instances/<instance-id>/`. Chaque instance possède au minimum :

```text
local-instances/
  portail-test/
    instance.json
    source/
    runtime/
    data/
      database/
      portal-files/
    backups/
    logs/
```

- `instance.json` est un fichier de métadonnées géré par Local Manager : ID, nom, moteur, version du contrat, révision Portal, profil, ports, dates et chemins relatifs.
- `source/` contient une copie de travail isolée de Portal, associée à une révision précise. Une instance ne doit pas monter directement le répertoire de travail principal du dépôt Portal.
- `runtime/` contient les fichiers générés propres à l'instance (configuration runtime, projet Compose ou ressources équivalentes). Ils ne sont jamais la source de vérité des services.
- `data/database/` et `data/portal-files/` sont persistants et propres à l'instance.
- `backups/` contient les archives produites si l'utilisateur choisit de les conserver dans le workspace.
- `logs/` contient les journaux expurgés des secrets.

Les chemins sont canoniques, relatifs au dossier de l'instance lorsque possible, et ne doivent pas sortir de la racine autorisée. Les liens symboliques sortants sont refusés.

Les noms de projet, réseaux, volumes, conteneurs et ressources Apple Container sont dérivés de l'ID normalisé de l'instance. Deux instances ne partagent aucune ressource de données par défaut. Le moteur est enregistré à la création et ne peut pas être modifié implicitement.

## 4. Profils d'installation

Deux profils sont requis :

1. **Prête à tester** : code Portal déployé, base initialisée, configuration locale terminée et URL disponible.
2. **Préinstallation** : code Portal déployé, Apache/PHP et base disponibles, base/utilisateur SQL créés, mais assistant d'installation Portal laissé à terminer dans le navigateur.

Les valeurs par défaut et secrets de développement doivent être propres à l'instance. Les identifiants de démonstration ne sont jamais réutilisés entre instances sans décision explicite.

Avant création, le gestionnaire présente le plan : moteur, compatibilité, révision Portal, profil, ports, espace estimé et emplacements persistants. Il vérifie les collisions de ports et ne commence aucune création si les prérequis obligatoires ne sont pas satisfaits.

## 5. Cycle de vie et invariants de persistance

Les opérations ordinaires `stop`, `start`, `recreate` et la mise à jour des conteneurs ne suppriment jamais les données.

- Interdiction d'utiliser `docker compose down -v` dans les parcours ordinaires.
- Une suppression de conteneurs et une suppression de données sont deux opérations distinctes.
- La suppression définitive des données nécessite une confirmation explicite mentionnant l'ID de l'instance et le volume/répertoire concerné.
- Une erreur partielle ne doit pas déclencher un nettoyage destructif automatique.
- L'arrêt ou la suppression d'une instance ne doit pas interrompre une autre instance ni l'environnement principal.
- Les opérations concurrentes sur une même instance sont verrouillées.

Les ressources doivent être identifiées par labels/métadonnées d'instance et contrôlées avant toute suppression. Le provider ne doit jamais supprimer une ressource simplement parce que son nom ressemble à un nom Blobora.

## 6. Sauvegarde cohérente

Une sauvegarde exploitable comprend au minimum :

- un dump SQL cohérent de toutes les bases de l'instance ;
- les fichiers Portal persistants : configuration, médias, extensions et fichiers générés ;
- les métadonnées d'instance, la révision du code Portal et la version du contrat ;
- un manifeste d'archive avec tailles, empreintes SHA-256, date et moteur d'origine.

Les sauvegardes sont réalisées via les mécanismes du provider, sans copier directement les fichiers internes d'une base en fonctionnement. Le dump SQL doit être cohérent et les fichiers doivent être figés ou capturés dans une fenêtre de cohérence documentée. L'archive est écrite dans un fichier temporaire, vérifiée, puis renommée atomiquement.

Les secrets ne doivent jamais apparaître dans les journaux, les sorties CLI ou les métadonnées non protégées. Le format de sauvegarde doit prévoir la protection des éléments sensibles ; si le mécanisme de chiffrement requis n'est pas disponible, le gestionnaire doit avertir clairement et ne pas présenter une archive non chiffrée comme une sauvegarde sécurisée.

## 7. Restauration

Avant toute écriture, `restore` vérifie l'intégrité de l'archive, son format, sa version, ses chemins et sa compatibilité avec le provider cible.

- La restauration dans une instance existante exige confirmation et sauvegarde préalable ou choix explicite d'une destination vide.
- Une restauration vers une nouvelle instance est privilégiée pour les essais.
- Les données sont restaurées dans un espace temporaire propre à l'instance, contrôlées, puis activées.
- En cas d'échec, l'état précédent doit rester récupérable ; aucune suppression préalable irréversible n'est autorisée.
- Une sauvegarde issue d'Apple Container peut être restaurée sous Docker et inversement si le format applicatif est compatible. Le changement de moteur est une migration explicite, jamais une bascule automatique.

## 8. Sécurité et journalisation

- Aucun shell, script, commande, URL ou chemin arbitraire transmis par l'utilisateur ou le dépôt n'est exécuté.
- Les exécutables des moteurs sont résolus depuis un environnement de confiance et invoqués avec arguments séparés.
- Les sorties et durées sont bornées.
- Les secrets sont masqués dans les journaux et diagnostics.
- Les opérations de sauvegarde, restauration, suppression et migration sont auditées.
- Les archives sont traitées comme des entrées non fiables : protection contre traversée de chemins, liens symboliques malveillants, fichiers spéciaux et bombes de décompression.
- Les permissions des répertoires contenant données, secrets et sauvegardes sont restrictives.

## 9. Compatibilité et tests

Le socle Local Manager reste compatible Bash 3.2+ sur macOS/Linux. Python 3.11+ est une dépendance facultative du gestionnaire dans son ensemble, mais requise pour le futur client structuré du provider. Docker et Apple Container sont des dépendances facultatives.

Les tests doivent couvrir :

- contrat CLI, version inconnue, JSON invalide et codes de sortie ;
- isolation de deux instances et collisions de ports ;
- arrêt, redémarrage et recréation sans perte de données ;
- sauvegarde/restauration SQL + fichiers et validation des empreintes ;
- archives malformées, chemins sortants, liens symboliques et secrets ;
- refus d'une suppression sans confirmation ;
- restauration/migration entre moteurs avec fixtures communes ;
- provider Docker en CI lorsque disponible ;
- provider Apple Container par tests simulés et, dès qu'un runner Apple Silicon macOS 26+ est disponible, tests réels dédiés.

Aucun test simulé ne doit être présenté comme une validation réelle du moteur.

## 10. Découpage d'implémentation proposé

1. **CONTAINER-03A — Contrat provider et catalogue d'instances** : CLI JSON versionnée dans Portal, client Local Manager, détection Docker/Apple, métadonnées et commandes doctor/plan/list.
2. **CONTAINER-03B — Création et cycle de vie** : profils d'installation, isolation des sources/ports/volumes, start/stop/status/recreate.
3. **CONTAINER-03C — Sauvegarde et restauration** : format d'archive, cohérence SQL/fichiers, intégrité, sécurité et migration explicite entre moteurs.
4. **CONTAINER-03D — Validation croisée** : tests communs Docker/Apple, tests de non-régression, documentation utilisateur et CI.

Chaque sous-étape donne lieu à une PR dédiée ou à une unité cohérente. Aucune fusion n'est automatique.

## Critères complémentaires issus du retour d'expérience Apple Container (09/12/2026)

Source : [rapport de dépannage Portal, version de référence](https://github.com/Geekmagfr/Blobora-Portal/blob/41027c41f5c9984d365b259e33da7431c7914e56/docs/development/troubleshooting/apple-container-exfat-virtiofs.md) ([PR Portal #127](https://github.com/Geekmagfr/Blobora-Portal/pull/127)). Les essais matériels manuels ont validé le stockage natif des écritures et la récupération après changement d'IP ; les automatismes ci-dessous restent à développer/valider dans CONTAINER-03, en coordination avec CONTAINER-02.

| Scénario | Critère d'acceptation proposé |
| --- | --- |
| Préflight sans mutation | Identifier le provider et sa version, le système de fichiers du projet, capacité, points de montage (lien/répertoire), volumes et réseau. Ne pas réduire le diagnostic à un test de permissions. |
| Sonde active, sur demande | Tester avec l'UID applicatif dans un espace dédié et non destructif : écriture, réouverture immédiate, contenu, rename, verrou et persistance. Distinguer une sonde non exécutée d'une sonde réussie. |
| exFAT/VirtioFS affecté | Exposer le diagnostic et la remédiation supportée par le fournisseur Portal : var/vendor natifs, code en lecture seule pour le développement protégé. Ne pas modifier le code source ni proposer chmod 777 ou un délai de contournement. |
| Installation déjà existante | Avant changement de montages, inventorier et sauvegarder les données, confirmer la migration, vérifier intégrité, droits et restauration. Jamais de volume vide substitué silencieusement. |
| Dépendances | Installation Composer depuis le lock, point de montage réel, signalement du lien symbolique bloquant ; ne pas supprimer un vendor existant sans décision. |
| Redémarrage de la DB | Le provider redécouvre l'adresse correcte dans le bon réseau, met à jour les dépendants si nécessaire, préserve les volumes et vérifie PDO/HTTP. Manager affiche l'état réel et le diagnostic, pas seulement running. |
| Profil de mise à jour | Installation isolée inscriptible, distincte du développement protégé ; tester backup, restauration, remplacement de code et secours. |
| Régression | Tests unitaires simulés en CI pour les états et réponses JSON ; campagne matérielle Apple, puis Docker/Compose. Aucun moteur déclaré compatible sur simple simulation. |

Le Manager orchestre le CLI versionné du fournisseur Portal via une interface explicite et des réponses structurées, sans réimplémenter sa logique réseau ou de montage ; ne jamais exécuter des commandes arbitraires lues dans un manifeste. Les actions de récupération susceptibles d'écraser des données exigent une décision explicite ; les vérifications passives ne doivent pas modifier l'instance. Afficher a minima : non vérifié, disponible, dégradé, indisponible, avec cause et action proposée, selon le contrat d'interface à définir.

### Traçabilité des diagnostics

Convention issue du travail avec l'opérateur : effacer l'écran au début d'un test interactif, afficher `Test N°NNN` suivi d'une ligne vide, puis afficher et enregistrer stdout/stderr. Un fichier **par exécution** : `test-NNN-AAAA-MM-JJ_HH-MM-SS.log` (numéro à trois chiffres, date/heure locale). Dossier logs configurable du Manager ; ne pas coder en dur un chemin personnel. Enregistrer les codes retour réels même si la sortie passe par tee, distinguer les étapes, limiter et masquer les secrets, prévoir l'accès à la sortie complète et la rétention locale. Les exports destinés à un dépôt public sont expurgés ; les journaux bruts restent hors Git. Ces conventions s'appliquent aux diagnostics interactifs et aux futurs rapports de validation.
