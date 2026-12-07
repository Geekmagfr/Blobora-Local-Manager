# Architecture cible — Blobora Git Core

**Statut :** G0 à G3 fusionnées ; G4 formalise l'adaptateur PHP Portal et son périmètre initial en lecture seule.
**Projet consommateur initial :** Blobora Local Manager.
**Projet consommateur futur :** module Git de Blobora Portal.

## 1. Objectif

Construire une capacité de gestion Git réutilisable par plusieurs interfaces Blobora, sans faire de Blobora Local Manager une dépendance de Blobora Portal.

Le besoin futur Portal est une contrainte dès la conception : les règles métier Git, les résultats, les erreurs et les règles de sécurité doivent être décrits indépendamment de l'interface terminal.

## 2. Séparation des responsabilités

- **Blobora Git Core (contrat fonctionnel)** : définit les opérations, leurs paramètres, les résultats normalisés, les erreurs et les invariants de sécurité. La première implémentation locale expose une API Bash interne ; le JSON reste le format d'échange de référence à mettre en œuvre et tester avant l'adaptateur Portal.
- **Adaptateur Local Manager** : interface Bash actuelle ; traduit les choix de l'utilisateur en opérations du contrat et présente les résultats dans le terminal.
- **Adaptateur Portal** : futur module PHP natif ; expose les opérations autorisées dans l'interface Web, applique les permissions Portal et appelle Git sur le serveur via un exécuteur dédié à arguments séparés. Il ne dépend pas du Local Manager Bash, d'un service HTTP secondaire ou d'un exécutable autonome.
- **Adaptateurs de fournisseurs distants** : intégrations éventuelles avec GitHub ou GitLab par API. Elles ne doivent pas être confondues avec l'accès Git aux dépôts présents sur le disque du serveur.

Le contrat partagé est prioritaire sur le partage immédiat du code. Pour Portal, le JSON v1 est la représentation canonique des requêtes/réponses et fixtures contractuelles ; les appels internes PHP peuvent utiliser des objets typés sans sérialisation JSON à chaque étape. Bash et PHP ont des environnements d'exécution différents : il ne faut pas forcer une dépendance technique prématurée. Une implémentation commune sous forme d'exécutable autonome pourra être évaluée après stabilisation du contrat et mesure du coût réel de maintenance.

## 3. Contrat fonctionnel

Chaque opération reçoit des données explicites et renvoie un résultat structuré. Le contrat G0 définit JSON comme format d'échange inter-adaptateurs. L'API Bash interne de G1 constitue une couche de transition locale et ne prétend pas encore implémenter ce transport.

Opérations envisagées :

| Domaine | Opérations |
|---|---|
| Dépôts | lister, inspecter, cloner |
| Synchronisation | fetch, comparer, mise à jour fast-forward |
| Branches | lister, créer, sélectionner ; suppression soumise à une règle dédiée |
| Historique | commits récents, tags, état de divergence |
| Différences | résumé et diff borné |
| Diagnostic | vérifier Git, accès, branche amont et état du dépôt |

Chaque résultat doit fournir au minimum : identifiant d'opération, dépôt concerné, statut (success, warning, error, skipped), données utiles et message explicatif. Les erreurs doivent avoir un code stable, distinct du texte destiné à l'interface.

## 4. Invariants de sécurité

1. Aucune commande shell construite par concaténation de données utilisateur.
2. Exécution de Git avec arguments séparés, répertoire de travail explicite et délai maximal.
3. Chaque chemin doit être résolu et contrôlé contre une liste de racines autorisées ; refuser les traversées de répertoires et les chemins symboliques qui sortent de ces racines.
4. Ne jamais écraser de modifications locales.
5. Les mises à jour automatiques restent en fast-forward uniquement.
6. Pas de reset forcé, clean destructif ou checkout écrasant.
7. Les sorties de Git sont bornées et assainies avant affichage ou journalisation.
8. Les secrets, jetons et identifiants ne sont jamais écrits dans les journaux ni dans les dépôts.
9. Toute opération d'écriture est autorisée explicitement par l'interface et par les permissions de l'utilisateur.
10. Journaliser l'auteur, le dépôt, l'opération, la date, le résultat et l'environnement, sans enregistrer de secret.

Le moteur ne doit pas recevoir une commande arbitraire. Il reçoit une opération appartenant à une liste fermée.

## 5. Deux catégories de dépôts

### Dépôts locaux

Le moteur agit sur des répertoires présents sur la machine qui exécute le gestionnaire. Pour Portal, cela signifie les seuls dépôts accessibles au serveur Portal et explicitement placés dans des racines autorisées. Le module ne pourra pas parcourir le poste Mac de l'administrateur ni un autre ordinateur.

### Dépôts distants

Une API GitHub/GitLab peut fournir des informations ou déclencher des opérations distantes sans cloner le dépôt sur le serveur. Cette voie doit être isolée derrière un adaptateur fournisseur, avec permissions et jetons limités. Elle ne remplace pas le moteur Git local pour les opérations qui exigent un répertoire de travail.

## 6. Déploiement et prérequis

- Git reste le moteur bas niveau requis sur la machine qui exécute les opérations locales.
- Le diagnostic doit détecter la version et le chemin de Git, ainsi que les capacités réellement disponibles.
- Le module Portal doit être indisponible si son moteur requis n'est pas installé ou si ses racines ne sont pas configurées.
- Aucun accès au système de fichiers ne doit être déduit du simple fait qu'un dépôt est visible dans une liste distante.

## 7. Principes d'évolution

- Le contrat fonctionnel est versionné indépendamment des interfaces.
- Les interfaces peuvent différer visuellement, mais ne réinterprètent pas les règles de sécurité.
- Toute opération nouvelle est ajoutée au contrat, documentée, testée et assortie de ses permissions.
- Les tests du contrat sont exécutés contre chaque adaptateur afin de vérifier leur comportement équivalent.
