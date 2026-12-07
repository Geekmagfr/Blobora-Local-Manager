# G1 — Première extraction de Blobora Git Core

**Statut :** PR G1 fusionnée dans `main`. L'API interne est couverte par la première suite de régression introduite en G2 ; les vérifications manuelles sur macOS/Bash 3.2 restent à effectuer sur l'installation locale.

## 1. Fichiers et responsabilités

- `lib/git_core.sh` contient les opérations Git et ne dépend d'aucune fonction d'affichage.
- `lib/repositories.sh` est l'adaptateur CLI : il parcourt le catalogue, appelle Git Core et transforme ses résultats en messages et compteurs.
- `lib/ui.sh` reste exclusivement responsable du rendu.
- `blobora.sh` charge les bibliothèques dans l'ordre : UI, Git Core, adaptateur CLI.

## 2. API interne exposée

| Fonction | Responsabilité | Opération G0 correspondante |
|---|---|---|
| `git_core_is_repository(path)` | Détecter un dépôt Git | Précondition commune |
| `git_core_clone(id, label, trusted_url, target)` | Cloner uniquement vers une destination absente | `repository.clone` |
| `git_core_inspect(target)` | Lire branche, HEAD, état du worktree, amont et divergence | `repository.inspect` |
| `git_core_fast_forward(target)` | Refuser les dépôts sales, fetch puis fast-forward uniquement | `repository.fetch` + `repository.fast_forward` |

Chaque opération initialise les champs globaux suivants :

- `GIT_CORE_STATUS` : `success`, `warning`, `error` ou `skipped`.
- `GIT_CORE_ERROR_CODE` : code stable du contrat lorsqu'une erreur ou un refus est pertinent.
- `GIT_CORE_MESSAGE` : message explicatif destiné à l'adaptateur.
- `GIT_CORE_ACTION` : résultat métier synthétique, par exemple `cloned`, `already_present`, `fast_forwarded`.
- `GIT_CORE_BRANCH`, `GIT_CORE_HEAD`, `GIT_CORE_UPSTREAM`, `GIT_CORE_WORKTREE`, `GIT_CORE_AHEAD`, `GIT_CORE_BEHIND` : champs d'inspection.

Les fonctions ne font aucun affichage applicatif et ne dépendent pas de `print_ok`, `print_warn`, `log_message` ou des couleurs. Les commandes Git sous-jacentes peuvent toutefois produire leurs propres sorties : leur normalisation complète sera traitée dans une étape dédiée.

## 3. Frontière de confiance

Les identifiants, URL et chemins sont actuellement résolus par l'adaptateur à partir de `config/repositories.conf` et du workspace configuré. Le noyau ne reçoit pas de commande Git arbitraire ni d'option fournie par l'utilisateur.

Cette première extraction conserve la compatibilité Bash 3.2 et n'ajoute pas de dépendance JSON. Elle constitue une API interne de transition, pas encore un service autonome ni un protocole JSON inter-processus.

Avant toute intégration Portal, il faudra définir et tester explicitement :
- le transport JSON et la validation contre les schémas G0 ;
- la résolution des dépôts par identifiant logique côté serveur ;
- les racines autorisées et la protection contre les liens symboliques ;
- les délais maximaux, limites de sortie, permissions, audit et verrouillage des opérations concurrentes.

## 4. Vérifications

La suite `tests/test_git_core.sh` couvre les scénarios automatisables de clone, inspection, amont, fetch, fast-forward, dépôt sale et divergence. Elle s'exécute avec des dépôts temporaires locaux et ne nécessite aucun accès réseau.

Les vérifications manuelles de l'interface restent distinctes :
- [ ] Lancer Local Manager sous Bash 3.2 sur macOS.
- [ ] Vérifier que les menus et le rendu A0.1 sont inchangés.
- [ ] Confirmer que les journaux et messages restent lisibles.

## 5. Limites de G1

G1 extrait les trois parcours actuellement utilisés par Local Manager. Les opérations `repository.list`, `repository.fetch` isolée, `repository.compare`, `branch.list`, `history.list` et `diff.summary` ne sont pas encore toutes exposées comme fonctions publiques. Elles seront ajoutées avec leurs tests dans les étapes suivantes, sans inventer de comportements implicites.
