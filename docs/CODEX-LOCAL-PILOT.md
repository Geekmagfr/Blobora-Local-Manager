# Pilote T12.1 — développement assisté sur le Mac

Statut : pilote prioritaire approuvé dans son principe le 9 décembre 2026 ; exécution locale et validation restent à réaliser.

## Objectif

Remplacer les allers-retours manuels entre chat et terminal par une mission bornée exécutée directement dans le clone local. Garder Git et les PR comme mémoire commune, et les validations humaines pour les actions sensibles. Le gestionnaire reste indépendant de Codex : aucune dépendance nouvelle, aucune installation automatique, aucun changement des fonctions existantes.

## Démarrage

1. Installer ou ouvrir l'application ChatGPT de bureau officielle, sélectionner le mode Codex et se connecter avec le compte autorisé. Voir [prise en main officielle](https://developers.openai.com/learn/developers-codex-plugin). La [CLI Codex](https://developers.openai.com/codex/cli) est une alternative.
2. Sélectionner le clone existant de Blobora Local Manager (pas le dossier parent contenant tous les projets). Vérifier que le mode d'accès permet au minimum la lecture du clone. Ne pas autoriser un accès global au disque.
3. Transmettre la mission suivante. Si la branche de documentation est encore en revue, ouvrir aussi cette PR pour lire les instructions ; ne pas changer de branche si le clone est sale.

## Mission P1 — prise en main non destructive

> Lis AGENTS.md, README.md, .blobora-environment.json et docs/CI-VALIDATION.md. Vérifie le répertoire courant, l'état Git, le HEAD, l'OS et l'architecture, les versions Git/Bash/Python disponibles, les droits effectifs du clone et la disponibilité d'Apple Container. Ne modifie aucune source, n'installe rien, ne démarre/arrête aucun service et ne touche aux données des instances. Si les prérequis sont disponibles, inspecte les tests Git Core et Apple Container simulés, puis lance-les uniquement s'ils restent isolés dans des répertoires temporaires. Vérifie d'abord les commandes contre la documentation et les scripts réellement présents. Continue sans demander de confirmations de routine ; arrête-toi si un accès ou une opération sensible est nécessaire. Retourne un bilan compact avec SHA, commandes réellement lancées, réussites, échecs et limites. Ne publie rien.

## Preuves et critères de réussite

- L'agent a lu les consignes et identifié le clone exact sans écraser un changement local.
- L'état de Git et les versions disponibles sont relevés réellement ; les accès refusés sont indiqués.
- Les contrôles Git Core et Apple Container simulés donnent un résultat explicite ou une raison de non-exécution ; aucune confusion avec une validation matérielle.
- Aucun changement des sources ni de l'état des services ; les fichiers temporaires restent isolés.
- Les commandes de diagnostic nécessaires au poste utilisent des journaux datés et numérotés hors Git ; les résultats publics sont expurgés des chemins privés, secrets et données personnelles.
- Mesurer le nombre d'interventions humaines, le temps et les résultats de la mission ; noter les quotas/coûts seulement s'ils sont observables.

## Missions suivantes (après P1)

- P2 : diagnostiquer Apple Container en lecture seule (version, disponibilité, statut du moteur, contraintes du volume externe) ; demander une autorisation distincte pour tout arrêt, démarrage, mise à jour ou accès à des données d'instance. Examiner les diagnostics existants et la documentation LC1 avant de proposer un changement.
- P3 : choisir une petite correction ou amélioration ciblée, vérifier le ticket et les branches existantes, ouvrir une branche dédiée, lancer les tests pertinents et préparer une PR. L'humain valide la fusion ; les tests réels macOS restent distincts de la CI.
- P4 : retour d'expérience, comparaison avec la méthode manuelle, puis décision de généralisation au template.

Aucun résultat P1–P4 n'est encore établi par ce document.
