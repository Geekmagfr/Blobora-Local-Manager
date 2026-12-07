# Contrat fonctionnel — Blobora Git Core

**Version de conception :** 0.1.0  
**Statut :** proposition normative pour les futurs adaptateurs ; aucune implémentation du moteur n'est engagée par ce document.  
**Consommateurs visés :** Blobora Local Manager (CLI), futur module Git de Blobora Portal.

## 1. But et portée

Ce contrat décrit les opérations Git autorisées, leurs paramètres, les résultats normalisés et les erreurs. Il ne prescrit pas encore le langage ni le transport d'exécution.

Le contrat est indépendant des interfaces. Une interface ne construit jamais une commande shell : elle demande une opération nommée avec des données typées. Chaque adaptateur traduit cette demande vers son environnement d'exécution, puis restitue le résultat conforme au contrat.

Le format JSON est la représentation de référence pour les échanges et les tests contractuels. Il ne signifie pas que Local Manager doit immédiatement abandonner son interface Bash interactive.

## 2. Enveloppe d'une requête

Toute requête contient :

- `contract_version` : version majeure du contrat, actuellement `1`.
- `request_id` : identifiant unique généré par le consommateur pour corréler demande et réponse.
- `operation` : identifiant appartenant à la liste fermée des opérations.
- `repository_id` : identifiant logique d'un dépôt connu de la configuration de l'adaptateur.

Les chemins absolus, options Git, arguments shell, variables d'environnement et URL arbitraires ne sont pas des paramètres du contrat. L'adaptateur résout `repository_id` dans sa configuration de confiance.

Exemple :

```json
{
  "contract_version": "1",
  "request_id": "req-20261207-0001",
  "operation": "repository.inspect",
  "repository_id": "blobora-portal"
}
```

## 3. Opérations du contrat v1

| Opération | Lecture/écriture | Description |
|---|---|---|
| `repository.list` | Lecture | Liste les dépôts déclarés et leur disponibilité |
| `repository.inspect` | Lecture | État, branche, HEAD, amont, propreté et divergence |
| `repository.clone` | Écriture | Clone un dépôt configuré absent dans une racine autorisée |
| `repository.fetch` | Écriture Git | Actualise les références distantes, sans modifier les fichiers de travail |
| `repository.compare` | Lecture | Compare HEAD et branche amont après fetch ou sur références disponibles |
| `repository.fast_forward` | Écriture | Met à jour uniquement si le dépôt est propre et si l'avance rapide est possible |
| `branch.list` | Lecture | Liste les branches locales et distantes |
| `history.list` | Lecture | Renvoie un historique récent borné |
| `diff.summary` | Lecture | Renvoie un résumé borné des changements |

Les opérations `clone`, `fetch` et `fast_forward` sont les seules écritures prévues dans cette première version. La création, le changement et la suppression de branches sont reportés : leur impact sur l'état de travail devra être spécifié séparément avant d'être ajouté au contrat.

Une opération non reconnue ou non prise en charge doit échouer explicitement ; elle ne doit jamais être interprétée comme une commande Git.

## 4. Enveloppe d'une réponse

Chaque réponse contient :

- `contract_version` et `request_id` pour la corrélation ;
- `operation` et `repository_id` lorsqu'ils sont connus ;
- `status` : `success`, `warning`, `error` ou `skipped` ;
- `result` : données propres à l'opération, éventuellement vide ;
- `error` : objet d'erreur normalisé en cas d'échec ;
- `duration_ms` : durée mesurée par l'adaptateur.

Le texte affiché à l'utilisateur est distinct du code stable. Les interfaces peuvent reformuler le message, mais ne doivent pas déduire le type d'erreur à partir de son texte.

Exemple de succès :

```json
{
  "contract_version": "1",
  "request_id": "req-20261207-0001",
  "operation": "repository.inspect",
  "repository_id": "blobora-portal",
  "status": "success",
  "result": {
    "branch": "main",
    "head": "0123456789abcdef",
    "upstream": "origin/main",
    "worktree": "clean",
    "ahead": 0,
    "behind": 2
  },
  "error": null,
  "duration_ms": 34
}
```

## 5. Codes d'erreur stables

| Code | Signification |
|---|---|
| `INVALID_REQUEST` | Requête mal formée ou champ invalide |
| `UNSUPPORTED_CONTRACT_VERSION` | Version du contrat non prise en charge |
| `UNSUPPORTED_OPERATION` | Opération inconnue ou non disponible |
| `REPOSITORY_NOT_FOUND` | Identifiant absent de la configuration |
| `REPOSITORY_NOT_GIT` | Chemin configuré qui n'est pas un dépôt Git |
| `PATH_NOT_ALLOWED` | Chemin hors des racines autorisées |
| `PATH_SYMLINK_REJECTED` | Résolution symbolique non sûre |
| `GIT_UNAVAILABLE` | Git absent ou inutilisable |
| `REMOTE_UNAVAILABLE` | Dépôt distant inaccessible |
| `UPSTREAM_NOT_CONFIGURED` | Aucune branche amont configurée |
| `WORKTREE_DIRTY` | Modifications locales détectées |
| `FAST_FORWARD_REQUIRED` | Mise à jour impossible sans merge ou réécriture |
| `OPERATION_FORBIDDEN` | Permission insuffisante |
| `OPERATION_TIMEOUT` | Durée maximale dépassée |
| `OUTPUT_LIMIT_EXCEEDED` | Sortie supérieure à la limite autorisée |
| `GIT_OPERATION_FAILED` | Échec Git non classé plus précisément |

L'objet `error` contient `code`, `message` et `retryable`. Un champ `details` facultatif ne peut contenir que des données assainies et bornées. Il ne doit jamais exposer de secret, de commande complète ou de contenu arbitraire du système.

## 6. Statuts

- `success` : opération exécutée et résultat disponible.
- `warning` : résultat disponible mais incomplet ou nécessitant une attention.
- `skipped` : opération volontairement non exécutée (dépôt sale, dépôt absent, précondition manquante).
- `error` : la demande n'a pas pu être menée à bien.

Un dépôt sale lors d'une demande de mise à jour est normalement `skipped` avec le code `WORKTREE_DIRTY`, pas une erreur qui tenterait de corriger automatiquement le dépôt.

## 7. Invariants d'exécution

1. L'identifiant de dépôt est résolu uniquement dans une configuration de confiance.
2. Les chemins sont canoniquement résolus et contrôlés contre les racines autorisées.
3. Les liens symboliques qui sortent d'une racine autorisée sont refusés.
4. Les processus Git reçoivent des arguments séparés ; aucune chaîne shell issue d'une requête n'est exécutée.
5. Le répertoire de travail est toujours explicite.
6. Chaque exécution possède un délai maximal et des limites de sortie.
7. Les modifications locales sont préservées ; aucun reset, clean destructif ou checkout écrasant.
8. Les mises à jour automatiques utilisent exclusivement le fast-forward.
9. Les permissions sont contrôlées avant toute opération d'écriture.
10. Les journaux identifient l'acteur, le dépôt, l'opération, le résultat et l'environnement, sans secret.

## 8. Environnements et intégration Portal

Le contrat Git ne décide pas si un module Portal est autorisé à être chargé. Cette restriction appartient au manifeste et au noyau Portal.

Le futur module Git Portal déclarera dans `module.json` :

```json
"environnements": ["preproduction", "recette", "qualification", "developpement"]
```

Cette déclaration est cohérente avec l'ADR 0045 de Blobora Portal : un champ absent signifie tous les environnements ; une liste explicite réserve le module aux environnements indiqués. Le noyau refuse l'installation ou l'activation hors de cette liste et n'enregistre aucun élément du module. Le module ne doit pas refaire ce contrôle dans son code.

Le manifeste du module exigera au minimum le noyau `>=1.26 <2`, version à confirmer au moment de l'implémentation. L'absence de déclaration d'environnement du portail est traitée comme production par le noyau.

Cette restriction d'existence ne remplace pas les gardes d'effets : un module autorisé en recette reste soumis aux règles de simulation ou de blocage des effets externes.

## 9. Versionnement et compatibilité

- Les changements compatibles ajoutent des champs facultatifs ou de nouvelles opérations sans modifier le sens des champs existants.
- Une rupture de structure ou de sémantique incrémente la version majeure.
- Les consommateurs doivent refuser une version majeure inconnue.
- Les résultats et codes d'erreur existants ne sont jamais réutilisés avec un autre sens.
- Les schémas JSON et les exemples sont versionnés avec le contrat.

## 10. Hors périmètre de cette version

- Terminal Web et exécution de commandes arbitraires.
- Modification de fichiers applicatifs.
- Réécriture d'historique, reset ou nettoyage forcé.
- Administration du poste client depuis Portal.
- Opérations GitHub/GitLab par API : elles relèvent d'adaptateurs distants séparés.
- Gestion de secrets dans les requêtes ou les réponses.
