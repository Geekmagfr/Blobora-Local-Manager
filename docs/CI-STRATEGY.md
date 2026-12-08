# Stratégie de validation continue — adoption CI-02

## 1. Objet et autorité

Cette stratégie adapte le contrat commun de validation Blobora à ce dépôt. Elle complète les consignes des agents, les workflows versionnés et les documents propres au projet. Elle ne remplace ni les tests, ni la revue humaine, ni les validations matérielles ou métier.

Les workflows du dépôt restent la source de vérité des commandes effectivement exécutées. Ce document fixe les principes de sélection, de proportionnalité et de restitution des contrôles.

## 2. Qualification obligatoire avant validation

Avant chaque PR, qualifier les fichiers et risques réellement modifiés :

| Nature du changement | Contrôles automatisés attendus | Revue humaine |
|---|---|---|
| Texte / Markdown simple et outillage documentaire dédié | syntaxe, liens et ancres internes, références locales, compilation du vérificateur documentaire | relecture selon le contexte |
| Workflow GitHub Actions | analyse syntaxique YAML des workflows ; contrôles applicatifs seulement si le changement touche aussi l'application | revue des déclencheurs, permissions, secrets et conditions |
| Site ou documentation générée | contrôles précédents, build strict et avertissements pertinents | rendu si celui-ci change |
| Exemples de code / commandes | contrôles documentaires et exécution ciblée des exemples sûrs | pertinence et sûreté des exemples |
| JSON, YAML, manifestes, schémas, configuration | parseur, schéma et cohérence avec les contrats réels | changements de contrat ou de comportement |
| ADR, architecture, sécurité, exigences, procédures normatives | forme, liens, références et artefacts associés | obligatoire pour décisions et risques |
| Code ou configuration exécutable | syntaxe, lint, analyse, tests et build pertinents | revue technique |
| PR mixte | contrôles documentaires et techniques correspondant aux fichiers et risques | revue technique et documentaire |

Une PR exclusivement rédactionnelle ne déclenche pas automatiquement la compilation, les tests applicatifs, les tests d'intégration ou les matrices de plateformes. Le vérificateur documentaire lui-même est traité comme un outil de documentation : sa syntaxe est compilée et il est exécuté sur les fichiers concernés. Les modifications limitées aux workflows GitHub Actions déclenchent une analyse syntaxique YAML dédiée, sans lancer les matrices applicatives. Une documentation contenant un contrat machine-readable, un exemple exécutable ou une configuration applicative reste soumise aux contrôles ciblés correspondants.

## 3. Principes de sélection

- Automatiser les contrôles déterministes, reproductibles, bornés et pertinents.
- Adapter profondeur, coût et matrice au risque et à la portée du changement.
- Ne pas créer artificiellement des tests ou des niveaux de validation sans utilité.
- Les contrôles locaux rapides peuvent aussi être exécutés en CI lorsqu'ils constituent une exigence de qualité.
- Les validations nécessitant un appareil, un véhicule, un moteur de conteneurs, un réseau local ou un environnement physique sont identifiées séparément.
- Un mock ou une simulation ne prouve pas le comportement du matériel réel.
- Une CI verte ne valide ni une décision d'architecture, ni une exigence métier, ni une ADR, ni une validation juridique ou physique.

## 4. Workflows et protections

- Déclencher les contrôles sur les événements nécessaires et couvrir tous les fichiers qui influencent réellement un contrôle.
- Les filtres `paths` / `paths-ignore` ne doivent pas laisser un check obligatoire bloqué parce que son workflow n'a pas démarré. Utiliser un check agrégé fiable ou une stratégie équivalente documentée.
- Un contrôle ignoré ou non pertinent n'est jamais présenté comme réussi.
- Les liens internes cassés sont distingués des indisponibilités externes transitoires, des pages authentifiées et des limitations de débit.
- Définir les permissions minimales, préférer `contents: read`, limiter les durées et éviter les exécutions redondantes.
- Ne pas exposer de secrets à du code non fiable. Ne pas utiliser `pull_request_target` pour exécuter le code d'une branche contributrice avec les privilèges du dépôt.
- Les workflows de validation ne publient, ne déploient et ne fusionnent jamais implicitement.
- Ne jamais rendre un job non bloquant, supprimer un test ou contourner une protection uniquement pour obtenir une CI verte.

## 5. États des validations

Employer des états explicites dans les rapports et comptes rendus :

- `passed` : contrôle exécuté et réussi ;
- `failed` : contrôle exécuté et échoué ;
- `skipped` : contrôle non exécuté selon une condition documentée ;
- `not_applicable` : contrôle non pertinent pour ce projet ou ce changement ;
- `manual_required` : validation humaine, matérielle ou environnementale encore nécessaire.

Un résultat absent, inconnu, simulé ou non exécuté n'est jamais assimilé à `passed`.

## 6. Obligations des agents

Pour chaque PR, l'agent doit :

1. Lire les workflows et identifier les contrôles déjà couverts.
2. Qualifier les changements avant de sélectionner les contrôles.
3. Ajouter ou adapter les tests pertinents pour les critères d'acceptation.
4. Mettre à jour les workflows dans la même PR lorsqu'un nouveau contrôle, une dépendance de test, une plateforme promise ou un artefact de livraison le nécessite.
5. Vérifier filtres de chemins, permissions, secrets, délais et coûts.
6. Exécuter les contrôles locaux disponibles et laisser la CI réaliser les validations distantes pertinentes.
7. Distinguer dans la PR les contrôles exécutés localement, en CI, non exécutés et manuels.
8. Justifier tout contrôle coûteux ou service tiers ajouté.
9. Ne jamais prétendre qu'un contrôle a été exécuté sans preuve.

## 7. Adaptation au projet

Les commandes, runtimes, plateformes et contrôles applicatifs sont définis par les workflows et documents techniques de ce dépôt. Les exclusions doivent être motivées par la nature du projet, et non par la seule commodité.

Pour une PR documentaire normative, la CI vérifie la forme, les liens et les artefacts associés ; la revue humaine reste responsable du fond et de l'approbation.
