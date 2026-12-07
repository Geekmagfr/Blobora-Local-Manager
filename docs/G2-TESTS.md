# G2 — Tests contractuels de Blobora Git Core

**Statut :** première suite de régression proposée dans la PR G2.

## Exécution

Depuis la racine du dépôt :

```bash
bash ./tests/test_git_core.sh
```

Prérequis :
- Bash 3.2 ou ultérieur ;
- Git disponible dans le `PATH`.

La suite crée ses dépôts de test dans un répertoire temporaire, utilise un `HOME` isolé pour sa configuration Git et supprime ses données à la fin. Elle n'accède à aucun dépôt utilisateur et ne nécessite pas de connexion réseau.

## Couverture

1. Clonage vers une destination absente.
2. Dépôt déjà présent : aucune tentative de remplacement.
3. Dossier existant non Git : refus et préservation de son contenu.
4. Inspection d'un dépôt propre avec branche amont.
5. Inspection d'un dépôt sale et refus de mise à jour.
6. Branche sans amont : avertissement et mise à jour ignorée.
7. Échec de récupération distante : code `REMOTE_UNAVAILABLE`.
8. Mise à jour réelle par fast-forward.
9. Divergence locale/distante : refus du fast-forward, HEAD et commit local préservés.
10. Chemin absent : opérations d'inspection et de mise à jour refusées.

Les assertions contrôlent les statuts, codes d'erreur, actions et effets observables sur les dépôts.

## Périmètre et limites

Cette suite vérifie l'API interne Bash livrée en G1 et son alignement sémantique avec les statuts et codes définis par G0. Elle ne constitue pas encore une validation du transport JSON : aucune sérialisation/désérialisation ni validation d'exécution contre les schémas JSON n'est implémentée à ce stade.

Les tests de sécurité Portal restent hors de ce périmètre : canonicalisation des chemins, liens symboliques, racines autorisées, permissions, délais, limites de sortie, audit et concurrence. Ces contrôles sont des prérequis avant toute exposition du moteur à une interface Web.

## Critère d'acceptation G2

- La suite s'exécute sans accès réseau sur macOS et Linux avec Bash 3.2+ et Git.
- Tous les scénarios passent.
- Aucun dépôt préexistant hors du répertoire temporaire n'est modifié.
- Les limites ci-dessus restent explicitement documentées.
