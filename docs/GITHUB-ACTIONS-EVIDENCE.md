# CI-05 — Collecte des preuves GitHub Actions

## Objectif

Le diagnostic Local Manager peut collecter les résultats GitHub Actions associés au HEAD exact de chaque dépôt local qui déclare un catalogue .blobora-validation.json.

La collecte complète CI-01 et CI-03 :
- CI-03 déclare les contrôles et leurs localisateurs workflow/job ;
- le collecteur interroge l'API GitHub en lecture seule ;
- le rapprochement exige le SHA exact, le chemin du workflow et le nom exact du job ;
- l'affichage restitue un état sans extrapoler une preuve absente.

## Fonctionnement

1. Lire le dépôt Git local et son remote origin GitHub.
2. Lire le SHA complet de HEAD.
3. Demander les exécutions Actions filtrées par ce SHA.
4. Vérifier à nouveau localement le champ head_sha de chaque résultat.
5. Sélectionner la dernière exécution du workflow déclaré.
6. Récupérer ses jobs et chercher le nom exact déclaré dans le catalogue.
7. Parcourir les pages de résultats des runs et des jobs, puis normaliser la conclusion et afficher le numéro/lien du run.

Le collecteur ne suit que les dépôts hébergés sur github.com. Les dépôts sans remote GitHub origin, sans catalogue ou sans contrôle GitHub Actions ne déclenchent pas de collecte.

## États

| État normalisé | Interprétation |
|---|---|
| passed | Le job exact est terminé avec success. |
| failed | Le job exact a échoué ou expiré. |
| skipped | Le job exact est explicitement ignoré ; ce n'est pas une réussite. |
| not_applicable | Le contrôle ne concerne pas la plateforme locale déclarée. |
| manual_required | Une validation humaine ou matérielle reste nécessaire. |
| pending | Le workflow ou le job est encore en cours. |
| not_collected | Aucun run/job exact ou collecte indisponible. |
| unknown | Conclusion non reconnue ou ambiguë ; aucune réussite n'est inférée. |

Une exécution absente, un job absent, un nom qui ne correspond pas exactement, une erreur réseau, un refus d'accès ou une limite API ne produisent jamais passed. Une conclusion neutral ou cancelled ne produit pas passed.

## Authentification et permissions

Les dépôts publics peuvent être interrogés sans jeton, dans les limites de l'API GitHub non authentifiée.

Pour les dépôts privés, fournir facultativement un jeton à durée et permissions minimales via l'environnement du processus :
- GH_TOKEN, ou
- GITHUB_TOKEN.

Le jeton doit avoir uniquement les droits de lecture nécessaires sur Actions pour les dépôts concernés (par exemple Actions: read avec un fine-grained token). Ne jamais le placer dans un fichier du dépôt, un argument de commande, un manifeste ou un journal. Le collecteur ne l'affiche jamais.

Aucun jeton n'est créé, demandé ou stocké par Local Manager. Sans accès, le diagnostic continue et indique que la preuve n'a pas été collectée.

## Sécurité et limites

- Appels HTTPS vers des routes API GitHub fixes, en lecture seule.
- Aucun workflow, script ou commande du dépôt n'est exécuté.
- Aucun contenu du catalogue n'est interprété comme une commande ou une URL.
- Le SHA est comparé exactement ; une réussite d'un autre commit n'est jamais réutilisée.
- Le workflow et le job sont rapprochés par leurs noms exacts.
- Le collecteur est borné par un délai réseau et n'installe aucune dépendance.
- La collecte n'est pas une validation runtime du Mac local ni du matériel réel.
- Le rapprochement exact du nom de job peut ne pas correspondre aux jobs matriciels dont GitHub développe le nom (par exemple Unit tests (ubuntu-latest)). Dans ce cas, l'état reste not_collected jusqu'à ce que le catalogue référence un nom réellement exposé par l'API.
- Les listes de runs et de jobs sont paginées (100 éléments par page). La collecte s'arrête après 10 pages maximum par ressource ; si la limite est atteinte sans page terminale, le résultat devient not_collected et n'est jamais présenté comme une absence certaine ni comme un succès.

## Tests

Les tests du collecteur utilisent des réponses HTTP simulées ; ils ne nécessitent ni réseau, ni jeton, ni dépôt privé. Ils couvrent le SHA exact, le workflow/job, les états réussi/échoué/ignoré/en cours/inconnu, l'absence de preuve, les erreurs API, la pagination des runs et des jobs ainsi que l'arrêt sûr sur dépassement de la limite de pages.
