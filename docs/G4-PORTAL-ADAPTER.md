# G4 — Contrat de l'adaptateur Blobora Portal

**Statut :** spécification préparatoire — aucune intégration Portal n'est implémentée dans cette étape.  
**Contrat partagé :** Blobora Git Core v1.  
**Consommateur :** futur module Git de Blobora Portal.

## 1. Décision d'architecture

Le module Git Portal est un adaptateur PHP natif du contrat Git Core. Il ne dépend ni du script Bash du Local Manager, ni d'un serveur HTTP secondaire, ni d'un service résident, ni d'un exécutable Blobora Git Core autonome.

Dans la première version, l'adaptateur PHP traduit les opérations du contrat vers des appels Git locaux au moyen d'un composant d'exécution dédié utilisant une liste d'arguments (sans shell). Le contrat JSON v1 est la représentation canonique des requêtes/réponses et des fixtures contractuelles ; il n'impose pas de sérialiser puis reparcourir du JSON entre chaque classe PHP.

Cette décision garde une architecture proportionnée à un module Portal hébergé en PHP. La possibilité d'un moteur autonome commun reste une question de G8, à décider après mesure et tests des deux adaptateurs.

**Frontière physique :** les opérations sont exécutées sur la machine du serveur Portal, sous l'identité système du processus PHP. Elles ne s'exécutent jamais sur le Mac de l'administrateur, dans son Local Manager, ni sur un autre poste.

## 2. Périmètre de la première intégration

G5 sera une première version strictement en lecture seule :

- repository.list
- repository.inspect
- branch.list
- history.list
- diff.summary

repository.fetch est exclue de cette première version : bien qu'elle ne modifie pas les fichiers suivis, elle modifie les références Git locales et déclenche des échanges réseau. Elle sera traitée comme une opération d'écriture/effet externe en G6, après spécification des credentials, de l'audit et des confirmations.

Sont également différés : repository.clone, repository.fast_forward, les opérations de branche et tout fournisseur GitHub/GitLab. Aucun de ces parcours ne doit être rendu accessible simplement parce que le contrat G0 les connaît.

## 3. Cycle d'une requête

1. Le contrôleur Portal reçoit une action applicative identifiée par une opération fermée et un repository_id. Il n'accepte jamais de chemin, de binaire, de commande, d'option Git ou d'URL de remote fourni par le navigateur.
2. Le middleware et le contrôleur vérifient la session, le jeton CSRF pour toute action mutante, puis la permission Portal correspondante côté serveur.
3. Le service applicatif valide les champs, les limites et la version du contrat. Il génère ou vérifie un request_id corrélable.
4. Le registre de configuration serveur résout repository_id vers une entrée déclarée. Un identifiant inconnu échoue avant tout accès au système de fichiers.
5. Le résolveur de chemins contrôle la racine autorisée, la canonicalisation et les liens symboliques.
6. Le service acquiert le verrou de lecture adapté au dépôt, exécute uniquement l'opération autorisée, puis libère le verrou.
7. Le résultat est normalisé selon le schéma Git Core v1, assaini et borné.
8. Le service écrit le résultat d'audit dans le journal du noyau, puis le contrôleur rend une vue Portal. Aucun chemin absolu ni détail système inutile n'est renvoyé au navigateur.

Toute erreur de permission, de configuration, de chemin, de verrou, de délai ou de limite arrête le parcours avant de retourner des données.

## 4. Configuration serveur de confiance

La configuration est administrée par l'exploitant du serveur, stockée hors de la racine Web et non modifiable depuis les paramètres ordinaires du portail. Elle n'est jamais alimentée par une requête HTTP, un manifeste de module ou un dépôt Git.

Exemple conceptuel (les chemins sont propres à l'installation) :

~~~php
<?php
return [
    'git_binary' => '/usr/bin/git',
    'allowed_roots' => [
        '/srv/blobora/git',
    ],
    'repositories' => [
        'blobora-local-manager' => [
            'path' => '/srv/blobora/git/Blobora-Local-Manager',
        ],
        'blobora-portal' => [
            'path' => '/srv/blobora/git/Blobora-Portal',
        ],
    ],
    'execution' => [
        'timeout_seconds' => 10,
        'max_stdout_bytes' => 262144,
        'max_stderr_bytes' => 16384,
        'max_history_entries' => 100,
        'max_diff_files' => 100,
    ],
];
~~~

Ce fragment est un exemple de forme, pas un chemin d'installation prescrit. Les valeurs sont validées au démarrage du service. Le binaire Git doit être un chemin absolu, un fichier exécutable de confiance, non modifiable par l'utilisateur PHP. Les dépôts sont des entrées explicites : aucune exploration récursive d'une racine n'est proposée.

### Règles de résolution

- repository_id respecte le motif du contrat et correspond à une clé connue de repositories.
- Chaque racine et chaque dépôt doivent exister, être résolus par realpath, être des répertoires et rester dans une racine autorisée après canonicalisation.
- Refuser une racine ou un dépôt qui est un lien symbolique ; refuser tout composant de chemin dont la résolution sort du périmètre autorisé.
- Refuser les chemins relatifs, les segments . / .., les chemins avec préfixe ambigu et les chemins non canoniques dans la configuration.
- Ne pas exposer les chemins réels dans les réponses, messages d'erreur ou journaux fonctionnels.
- Les répertoires de configuration, secrets, code applicatif Portal, sauvegardes et données utilisateurs sont exclus par défaut ; ils ne deviennent pas accessibles par simple ajout d'un identifiant de dépôt.

## 5. Exécution du processus Git

Le composant d'exécution est un service d'infrastructure isolé. Il reçoit un identifiant d'opération et des arguments internes typés, jamais une ligne de commande.

Exigences obligatoires :

- utiliser proc_open avec un tableau de commande/arguments (PHP moderne), sans sh -c, bash -c, exec, shell_exec, system ou concaténation de commande ;
- chemin absolu du binaire Git issu de la configuration de confiance ;
- répertoire courant explicite égal au dépôt résolu ;
- arguments Git construits par une table blanche par opération ; aucune option arbitraire fournie par le navigateur ;
- environnement de processus minimal et contrôlé, avec invite interactive désactivée et pager désactivé ;
- désactiver les mécanismes susceptibles de lancer des programmes externes non nécessaires aux opérations de lecture (pager, diff externe, hooks et fsmonitor) ;
- fermer stdin, lire stdout/stderr sans blocage, borner leurs tailles et terminer le processus en cas de dépassement ;
- délai strict, arrêt du processus et de ses processus enfants si possible, puis retour OPERATION_TIMEOUT ;
- ne jamais suivre une redirection vers un shell, un helper distant ou un exécutable configuré par le dépôt ;
- ne pas hériter d'un environnement contenant des secrets applicatifs ou des credentials non nécessaires.

Les arguments précis de chaque opération seront documentés et testés dans G5. Les opérations de lecture ne doivent pas écrire dans le worktree ; les verrous et options Git doivent éviter autant que possible les écritures facultatives dans les métadonnées.

## 6. Permissions Portal

Les permissions sont déclarées par le module et contrôlées côté serveur avant chaque action. Elles suivent le préfixe de l'identifiant du module, conformément au guide Portal.

| Permission | Opérations | Portée |
|---|---|---|
| git.consulter | repository.list, repository.inspect, branch.list, history.list, diff.summary | Consultation des dépôts explicitement déclarés |
| git.diagnostiquer | diagnostics de configuration et d'accès | Diagnostic sans mutation Git |
| git.fetch | repository.fetch (ultérieur) | Actualisation des références distantes |
| git.cloner | repository.clone (ultérieur) | Création dans une destination autorisée |
| git.synchroniser | repository.fast_forward (ultérieur) | Mise à jour fast-forward contrôlée |

Aucune permission d'écriture n'est attribuée par défaut. Les rôles Portal ne sont pas codés en dur dans le module : l'administrateur attribue les permissions via la matrice du noyau. Masquer un bouton ne constitue jamais une autorisation.

La permission est revalidée au moment de l'action, et non uniquement lors de l'affichage de la page.

## 7. Audit et journal du noyau

L'audit utilise le service de journalisation du noyau Portal ; le module ne crée pas un journal parallèle ni une table concurrente.

Chaque action trace au minimum :

- acteur authentifié (identifiant interne du noyau) ;
- request_id, opération et identifiant logique du dépôt ;
- horodatage, environnement Portal et permission contrôlée ;
- statut final et code d'erreur stable éventuel ;
- durée et indication d'un dépassement de limite.

Ne jamais enregistrer : secrets, jetons, variables d'environnement, commande complète, chemin absolu, contenu de fichiers, diff complet ou URL contenant des identifiants.

Pour une opération future avec effet Git, l'audit devra distinguer tentative et résultat. Si l'écriture du journal obligatoire échoue, l'opération mutante ne démarre pas. Une erreur de journalisation ne doit jamais être masquée par un succès Git. Le comportement précis des opérations de lecture sera fixé avec le contrat du journal du noyau lors de G5.

## 8. Verrous et concurrence

Les opérations sur un même dépôt sont sérialisées au moyen d'un verrou applicatif situé hors du dépôt et hors de la racine Web. Les verrous sont nommés à partir de l'identifiant logique, pas d'un chemin fourni par le client.

- Plusieurs lectures compatibles peuvent être autorisées si les tests démontrent qu'elles ne se perturbent pas.
- Une opération mutante ultérieure exige un verrou exclusif.
- Un verrou non obtenu dans le délai prévu renvoie OPERATION_TIMEOUT ou un code dédié ajouté au contrat avant implémentation ; il ne lance jamais une seconde opération concurrente.
- Un verrou abandonné après arrêt du processus doit être libéré par le mécanisme OS, pas par suppression hasardeuse d'un fichier de verrou.

## 9. Environnement et manifeste Portal

Le module.json déclarera :

~~~json
"environnements": [
  "preproduction",
  "recette",
  "qualification",
  "developpement"
]
~~~

La restriction est exclusivement appliquée par le noyau Portal conformément à l'ADR 0045. Le module ne lit pas le nom de l'environnement pour s'autoriser lui-même et ne réimplémente pas le filtre.

Le guide développeur Portal indique que environnements nécessite un noyau >=1.26. L'ADR 0045 est encore marqué « proposé » dans le dépôt consulté : avant publication du module, vérifier que la version du noyau réellement publiée et déployée contient le lecteur du champ, le filtrage du registre et les tests associés. Si ce prérequis n'est pas garanti, le module ne doit pas être publié en prétendant être protégé.

La restriction d'existence du module ne remplace pas les gardes d'effets de l'ADR 0043. Les accès réseau futurs et opérations Git mutantes devront suivre les mécanismes d'effets et de credentials du noyau.

## 10. Contrat, erreurs et confidentialité

Les requêtes et réponses suivent les schémas schemas/git-core-request.schema.json et schemas/git-core-response.schema.json. L'adaptateur ne change pas la signification des statuts ni des codes d'erreur.

Les réponses Web sont une projection de ces réponses : elles ne divulguent pas les chemins absolus, les arguments, les sorties brutes non filtrées ou les détails internes PHP. Les sorties de Git sont traitées comme des données non fiables (échappement HTML, encodage UTF-8 vérifié, longueur bornée).

Les erreurs de permission et de dépôt inconnu ne doivent pas permettre de sonder l'existence de chemins arbitraires. Les messages destinés à l'utilisateur restent génériques ; les détails utiles sont assainis dans l'audit.

## 11. Tests obligatoires avant G5

- Requête mal formée, version inconnue, opération inconnue, champs supplémentaires refusés.
- repository_id absent, inconnu ou mal formé.
- Chemin de dépôt absent, non Git, lien symbolique ou sortie d'une racine autorisée.
- Racine non absolue, inexistante, non accessible ou modifiable par un compte non fiable.
- Binaire Git absent, non exécutable ou hors de la configuration de confiance.
- Utilisateur sans permission : aucune création de processus Git.
- CSRF absent/invalide pour toute action mutante future.
- Dépôt contenant des noms de fichiers ou messages de commit hostiles à l'HTML.
- Sorties stdout/stderr trop volumineuses, délai dépassé, processus interrompu.
- Concurrence et verrou non disponible.
- Échec de journalisation : une opération mutante future ne démarre pas.
- Aucun secret, chemin absolu ou commande complète dans la réponse ou l'audit.
- Même fixture contractuelle et mêmes résultats sémantiques pour Local Manager et Portal.

## 12. Hors périmètre G4

- Code PHP du module Portal.
- Exécution de commandes Git en production.
- Fetch, clone, fast-forward, création/suppression de branches.
- Gestion de credentials distants.
- API GitHub/GitLab.
- Exécutable commun autonome ou service HTTP.
- Publication du module avant confirmation du noyau Portal minimum.
