# Conception — futur module Git de Blobora Portal

**Statut :** spécification de conception, non implémentée.
**Dépendance :** architecture de GIT-CORE-ARCHITECTURE.md.
**Référence Portal :** manifeste module.json, contrat de module et restriction par environnement déclarée par le noyau.

## 1. Objectif

Fournir depuis Blobora Portal une interface d'administration pour inspecter et gérer les dépôts Git présents sur le serveur Portal, dans un périmètre explicitement autorisé.

Le module est un outil d'administration et de maintenance, pas un explorateur arbitraire du système de fichiers ni un terminal Web.

## 2. Environnements autorisés

Le module est réservé aux installations hors production.

Le manifeste Portal déclarera le champ `environnements` avec la liste exhaustive des valeurs autorisées :

~~~json
{
  "environnements": [
    "preproduction",
    "recette",
    "qualification",
    "developpement"
  ]
}
~~~

La valeur production est volontairement absente. La restriction est appliquée par le noyau Portal à partir du manifeste, avant le chargement du module : aucune route, service, tâche, commande, permission, aide ou entrée de menu du module ne doit être enregistrée sur une installation non autorisée. L'installation et l'activation sont refusées ; les données existantes sont conservées et Maintenance signale un module actif devenu indisponible.

Le module ne doit pas lire le nom de l'environnement pour décider lui-même s'il peut fonctionner. Il ne doit pas dupliquer cette règle dans ses contrôleurs. La déclaration du manifeste est la source de cette restriction ; la garde des effets reste un mécanisme distinct.

L'ADR 0045 documente cette règle. Le dépôt de référence de Blobora Portal contient déjà le lecteur de manifeste, le filtrage du registre et les tests unitaires correspondants ; le guide développeur indique que le champ exige le noyau `>=1.26`. Le statut éditorial de l'ADR reste « proposé » : avant de fixer la version minimale du module, vérifier la version effectivement publiée et déployée du noyau. Aucun mécanisme local au module ne doit contourner une absence de prise en charge.



### Précision sur la portée de la restriction

La déclaration `environnements` est une capacité générique, décidée module par module. Le module Git Portal la déclarera hors production parce qu'il peut agir sur les dépôts présents sur le serveur. Le module distinct de validation du catalogue Blobora Portal constitue un autre cas d'usage : sa propre déclaration devra également limiter son chargement aux environnements hors production. Ces deux modules restent indépendants ; l'un ne fait pas partie de l'autre.

## 3. Périmètre fonctionnel envisagé

### Première version (G5) — lecture seule

- Tableau de bord des seuls dépôts explicitement déclarés en configuration serveur.
- État : branche, HEAD, branche amont, modifications locales, avance/retard sur références locales disponibles.
- Diagnostic de Git et de l'accès aux répertoires autorisés.
- Consultation des branches et de l'historique récent borné.
- Affichage d'un résumé des différences borné.
- Journal des consultations et diagnostics.

Aucun fetch n'est inclus dans G5 : il modifie les références Git locales et implique un accès réseau. Il sera étudié en G6 avec les opérations mutantes.

### Évolutions ultérieures, après validation de sécurité

- Clonage dans une racine autorisée.
- Mise à jour fast-forward après contrôle de propreté.
- Gestion encadrée des branches.
- Intégration distante GitHub/GitLab, séparée des dépôts locaux.
- Notifications et tâches planifiées non destructives.

Le module n'inclura pas de terminal, d'exécution de commandes libres, de modification arbitraire de fichiers, de reset forcé ou de nettoyage destructif.

## 4. Racines de dépôts autorisées

Les racines accessibles sont définies par configuration serveur, hors des paramètres modifiables par les utilisateurs ordinaires. Elles ne sont jamais fournies librement dans une requête HTTP.

- Une racine doit être un chemin absolu explicitement autorisé par l'administrateur système.
- Chaque chemin de dépôt est résolu puis vérifié comme descendant d'une racine autorisée.
- Les liens symboliques sortant de la racine sont refusés.
- Les répertoires non Git ne sont jamais assimilés à des dépôts.
- Les dépôts internes au code de Portal, ses secrets et ses répertoires de configuration ne sont pas exposés par défaut.

Le module ne peut gérer que les dépôts présents sur le serveur. Il ne peut pas accéder au workspace du Mac ou d'un autre poste.

## 5. Permissions et audit

Permissions envisagées, à déclarer dans la matrice du module (préfixe git.) :

- git.consulter : repository.list, repository.inspect, branch.list, history.list et diff.summary.
- git.diagnostiquer : contrôles de configuration et d'accès sans mutation Git.
- git.fetch : repository.fetch, ultérieurement.
- git.cloner : repository.clone, ultérieurement.
- git.synchroniser : repository.fast_forward, ultérieurement.

Les permissions d'écriture ne sont pas accordées par défaut. Les actions sensibles demandent une confirmation explicite et sont journalisées avec l'utilisateur, le dépôt, l'action, le résultat et l'environnement. Les secrets ne figurent jamais dans le journal.

## 6. Exécution des opérations

Le module passe par un service applicatif dédié et un adaptateur d'exécution. Celui-ci utilise proc_open avec un tableau d'arguments et jamais de shell, exec, shell_exec ou de chaîne de commande construite depuis une requête. Voir G4-PORTAL-ADAPTER.md pour le contrat détaillé.

L'adaptateur doit transmettre une liste d'arguments à Git, imposer le répertoire de travail contrôlé, limiter la durée et la taille des sorties, et normaliser les codes de retour.

Le service vérifie l'autorisation Portal avant chaque opération d'écriture. Le moteur applique en plus les invariants Git : aucune perte de travail local et fast-forward uniquement pour les mises à jour automatisées.

## 7. Identifiants et authentification distante

Aucun mot de passe ni jeton ne sera stocké dans un fichier de dépôt, un manifeste, une URL Git journalisée ou une réponse affichée. Les accès distants utiliseront les mécanismes de credentials du système ou un coffre de secrets serveur approprié. Les permissions GitHub/GitLab seront limitées au strict nécessaire.

L'intégration GitHub par API sera une capacité distincte : elle ne doit pas donner implicitement accès au système de fichiers local du serveur.

## 8. Dépendances Portal et manifeste

Le module sera un module Portal ordinaire : manifeste module.json, icône SVG, contrat de module, permissions déclarées, documentation, tests et feuille de route propres.

Il devra déclarer explicitement :
- les versions minimales du noyau compatibles ;
- les dépendances éventuelles ;
- les environnements hors production autorisés ;
- les services externes éventuels ;
- ses liens de documentation et de dépôt.

Le module ne doit pas dépendre de l'implémentation Bash du Local Manager. Il dépend du contrat Blobora Git Core et de l'adaptateur compatible avec l'environnement serveur.

## 9. Critères d'acceptation avant première publication

- Impossible à charger, installer ou activer sur un Portal déclaré en production, grâce au contrôle du noyau.
- Aucun accès possible à un chemin hors des racines autorisées.
- Aucune exécution de commande arbitraire depuis le Web.
- Une requête non autorisée ne déclenche aucune opération Git.
- Les modifications locales sont préservées.
- Les opérations de mise à jour sont fast-forward uniquement.
- Les erreurs et sorties sont normalisées, bornées et sans secret.
- Les opérations d'écriture sont journalisées et couvertes par des tests.
- Le contrat est testé de manière identique pour l'adaptateur Local Manager et l'adaptateur Portal.

## 10. Références de conception

La spécification détaillée de l'adaptateur PHP, de sa configuration serveur, de son exécuteur, des permissions, de l'audit, des verrous et des tests est définie dans [G4 — Contrat de l'adaptateur Blobora Portal](G4-PORTAL-ADAPTER.md). La première implémentation est limitée à la lecture seule ; le fetch est différé.

## 11. Hors périmètre initial

- Administration Git du poste client depuis Portal.
- Terminal Web ou éditeur de fichiers.
- Accès universel au système de fichiers.
- Déploiement automatique en production.
- Gestion de secrets Git dans l'interface du module.
- Actions destructives ou réécriture d'historique.
