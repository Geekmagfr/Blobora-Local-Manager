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

## Pilote CI-04.5 : rapport JSON compact v1

Le [contrat transversal versionné](https://github.com/Geekmagfr/Blobora-Project-Template/blob/f0f43f103e8cd6dcbf5c428f60632982628d35fa/docs/CI-EVIDENCE-CONTRACT.md) distingue le SHA demandé, le SHA rapporté par GitHub et le SHA effectivement testé. Le diagnostic historique conserve ses états fournisseur et ne constitue pas une attestation du checkout.

Depuis Local Manager, avec un dépôt cible et son catalogue valides :

```bash
python3 tools/github_actions_evidence.py --repo-root "$TARGET" --catalog-json "$TARGET/.blobora-validation.json" --json
```

Le mode opt-in produit uniquement un objet JSON sur stdout, avec un résultat par contrôle du catalogue, y compris les validations manuelles. Il ne filtre pas selon la plateforme du poste : il décrit le catalogue du dépôt, pas les prérequis matériels locaux. Une entrée locale invalide produit un message générique sur stderr et le code 2 ; une collecte valide produit le code 0, même si des preuves sont absentes. Le code de sortie n'est pas un verdict de fusion.

Le collecteur utilise la [route officielle des jobs d'une tentative](https://docs.github.com/en/rest/actions/workflow-jobs?apiVersion=2022-11-28#list-jobs-for-a-workflow-run-attempt), avec identifiants numériques, et conserve les métadonnées autorisées par le schéma. Les réponses et la pagination sont bornées ; toutes les redirections HTTP sont refusées avant suivi. Les URL arbitraires, noms de branches, logs, conclusions brutes et messages d'erreur distants ne figurent pas dans le JSON.

En l'absence d'une attestation fiable du checkout, même un job GitHub terminé avec success reste `unknown / sha_unverified` avec `tested_sha: null`. Les autres conclusions terminales non attestées ne sont pas attribuées au SHA demandé. Les états pending, manual_required, not_collected et les ambiguïtés restent distincts. Aucune attestation n'est fabriquée à partir des logs ou d'un champ non prévu. La durée est calculée à partir des timestamps du job, sans estimation du coût.

Les tests du pilote sont inclus dans la suite existante et ne nécessitent aucune dépendance nouvelle. La vérification en conditions réelles et l'attestation du checkout restent des étapes distinctes.

## Pilote CI-04.5 : vérification cryptographique indépendante

L'expérience [test-cicd PR 4](https://github.com/Geekmagfr/test-cicd/pull/4) a validé
une attestation réelle sur un runner indépendant, après fusion du workflow signataire.
Le vérificateur Local Manager reprend cette politique ponctuelle, inscrite dans
son code revu (dépôt et identifiant numérique, SHA, tentative, job, digest et
workflow). Aucun catalogue tiers ne peut autoriser une attestation.

Commande explicite depuis le dépôt Local Manager :

```bash
python3 tools/verify_checkout_lab.py
```

Le rapport JSON v1 concerne exclusivement le contrôle historique
`lab.git-commit-type` dans `Geekmagfr/test-cicd` au SHA
`124ff679f5cf513086b1f167b98dffcfcac3d14c`.
Il ne décrit pas le HEAD local de Local Manager, ni un contrôle applicatif.
Le résultat `passed / job_success` avec `verified_checkout` n'est produit
qu'après vérification cryptographique par GitHub CLI et vérification des
attributs signés, du prédicat exact, du digest et de l'unique job de la tentative
via API. Tout échec ou preuve inaccessible produit `unknown / sha_unverified`
sans preuve ni détails distants ; code retour 1. Succès : code 0.
Le rapport ne constitue pas un verdict de fusion.

Prérequis opt-in : GitHub CLI installé par le mainteneur depuis une source de
confiance, à jour (minimum 2.102.0, notamment pour le
[correctif de comparaison du ref](https://github.com/cli/cli/security/advisories/GHSA-4mq3-hpgx-9cx8)),
et accès réseau aux services GitHub/Sigstore. Utiliser uniquement des droits de
lecture Actions/attestations sur le laboratoire public, via l'authentification
existante de gh ou un jeton fourni par l'environnement. Aucun jeton ni dépendance
n'est installé ou stocké par le gestionnaire. Ne pas exécuter avec un PATH ou
une configuration gh non fiables. La vérification utilise les attestations
publiées, pas une archive téléchargée ni le texte des logs. La comparaison
des attributs certifiés est exacte et indépendante des filtres gh.
Le choix de gh (licence MIT) évite de réimplémenter Sigstore et ne crée aucune
dépendance obligatoire du gestionnaire.

Le diagnostic et la collecte historique restent inchangés. Cette commande
est volontairement séparée : pas de généralisation aux workflows multi-jobs,
pas de confiance universelle dans un statut GitHub, pas d'intégration automatique
au menu. Les tests de Local Manager simulent l'API et gh ; l'expérience
cryptographique réelle est celle du laboratoire. Le test sur le Mac reste
distinct. Une nouvelle politique requiert une revue explicite.
