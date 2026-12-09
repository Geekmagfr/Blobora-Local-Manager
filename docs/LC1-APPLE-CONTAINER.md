# LC1 — Diagnostic et maintenance Apple Container

## Périmètre

LC1 ajoute deux actions au menu **Outils** de Blobora Local Manager :

- Diagnostic Apple Container : compatibilité, version, état du service et test fonctionnel temporaire.
- Mise à jour Apple Container : arrêt contrôlé, script de mise à jour, redémarrage et vérification.

Apple Container reste facultatif et réservé à macOS. Docker n'est ni détecté, ni modifié, ni requis par ces actions.

## Compatibilité

Le projet Apple Container indique que l'outil nécessite un Mac avec Apple silicon et vise macOS 26 ou ultérieur. Sa documentation technique mentionne que macOS 15 peut fonctionner avec des limitations, sans constituer la plateforme officiellement prise en charge.

Le diagnostic distingue donc :

- Apple silicon + macOS 26 ou ultérieur : prérequis documentés.
- Apple silicon + version antérieure : compatibilité limitée / non prise en charge.
- Architecture autre qu'Apple silicon : non prise en charge.
- Version ou architecture inconnue : indéterminée, jamais considérée compatible par défaut.

Le verdict de compatibilité est indépendant de l'état réel du service.

Références :
- [Apple Container — README et prérequis](https://github.com/apple/container#requirements)
- [Apple Container — Technical overview, limitations macOS 15](https://github.com/apple/container/blob/main/docs/technical-overview.md)

## Diagnostic

Sur macOS, l'outil affiche les sorties réelles de `uname -m` et `sw_vers`, puis contrôle :

1. La présence de la commande `container`.
2. Sa version CLI (`container --version`) et les versions des composants.
3. L'état du service (`container system status`).
4. Un test réel facultatif, lancé uniquement après confirmation explicite.

Le test exécute :

```bash
container run --rm alpine:latest /bin/echo BLOBORA_APPLE_CONTAINER_OK
```

L'image peut être téléchargée si elle n'est pas déjà présente. L'interface prévient l'utilisateur avant le lancement. L'option `--rm` demande la suppression du conteneur temporaire après son arrêt. Aucun conteneur existant n'est arrêté ou supprimé par le diagnostic.

États du diagnostic :

- Non applicable : hors macOS.
- Non installé : commande absente.
- Installé mais indisponible : contrôle du service en échec.
- Opérationnel : service disponible et test fonctionnel réussi.
- Dégradé : test fonctionnel en échec.
- Non vérifié : test refusé ou impossible.

## Mise à jour

Le chemin par défaut est `/usr/local/bin/update-container.sh`. Il peut être surchargé par `BLOBORA_CONTAINER_UPDATE_SCRIPT`, mais le fichier doit exister et être exécutable.

Le choix 7 vérifie d’abord la version CLI installée et interroge en HTTPS l’API officielle GitHub (publication stable `apple/container/releases/latest`, délai maximal de 15 secondes). La comparaison numérique exclut les préversions et empêche les rétrogradations. Une version identique ou supérieure, une réponse invalide ou une erreur réseau ne déclenchent aucun arrêt. Cette vérification nécessite curl et Python 3 (bibliothèque standard, sans paquet supplémentaire).

Si une version stable plus récente existe, le Manager affiche les deux versions et propose la mise à jour. Après confirmation explicite, l’ordre est :

```bash
container system stop
/usr/local/bin/update-container.sh
container system start
container system status
container system version
```

Le redémarrage du service après mise à jour suit la procédure officielle Apple. Si l'arrêt échoue, le script de mise à jour n'est pas lancé. Si le script échoue, le service n'est pas redémarré automatiquement : l'erreur est affichée et journalisée afin de laisser l'utilisateur décider de la suite.

Aucune mise à jour n'est lancée automatiquement. L'utilisateur est averti que l'arrêt peut interrompre les conteneurs en cours. Les sorties et codes de retour des commandes de maintenance sont affichés et consignés. Après redémarrage, la version CLI doit correspondre à la version stable annoncée ; une version inchangée ou différente est signalée comme un résultat non vérifié. Le script local reste responsable de l’installation ; aucun installateur distant n’est exécuté directement par le Manager. Le redémarrage automatique des conteneurs applicatifs n’est pas garanti.

Référence : [Apple Container — Upgrade](https://github.com/apple/container#upgrade-or-downgrade).

## Tests

`tests/test_apple_container.sh` remplace `uname`, `sw_vers`, `container` et le script de mise à jour par des commandes simulées.

La suite couvre les plateformes, architectures et versions, l'absence de CLI, l'indisponibilité du service, les succès/échecs du test fonctionnel, l'absence du script, l'annulation, l'échec de l'arrêt, l'échec de mise à jour et l'ordre exact des commandes.

Aucun test CI ne démarre Apple Container, ne télécharge d'image ou ne met à jour le système hôte.

## Import du diagnostic de stockage Portal

Dans Outils locaux, choix 8, sélectionner un fichier JSON créé par le fournisseur Portal (action storage, version de contrat 1, PR Portal #131). Le Manager valide et affiche les champs connus ; aucun script de projet n'est exécuté et aucune commande de réparation n'est lancée. Les valeurs inconnues et la sonde non exécutée restent explicites. Le rapport est une observation importée, pas une preuve de compatibilité ou de disponibilité actuelle. La collecte automatique via un fournisseur de confiance est disponible au choix 9.

Le rapport actif de Portal (PR #132) ajoute trois états de write_probe : passed, failed, unavailable. Le Manager affiche ces résultats comme observations importées, et ne déclenche aucune action corrective. Le rapport passif reste accepté.

Le rapport de persistance native (PR Portal #133, action `native-volume-probe`) est également accepté. Ses champs optionnels `native_volume_probe` et `native_volume_cleanup` sont validés ensemble. Un échec de nettoyage exige un identifiant résiduel au format strict `blb-storage-probe-<32 caractères hexadécimaux>`. Le Manager le signale pour inspection manuelle, sans jamais supprimer le volume. Les rapports v1 antérieurs indiquent une sonde native non exécutée. Le succès importé ne constitue pas un test matériel réalisé par le Manager.

## Collecte directe depuis le Manager

Outils locaux, choix 9 : sélectionner l'instance puis le diagnostic passif, la sonde du dossier partagé ou celle du volume natif. Les deux sondes actives nécessitent une confirmation explicite ; elles utilisent l'image applicative locale de l'instance. Le projet est recherché dans `$WORKSPACE_DIR/Blobora-Portal`. Le Manager ne lance aucune commande déclarée dans un manifeste. Il vérifie l'empreinte SHA-256 exacte du fournisseur Portal revu (PR #134, format d'inventaire Apple Container 1.7.1), copie ces octets dans un répertoire temporaire privé et exécute uniquement cet instantané avec Python isolé, une action autorisée et un délai borné. Une modification du fournisseur exige une nouvelle revue et mise à jour de l'empreinte dans le Manager ; aucun mécanisme de confiance automatique. La confiance reste celle du code du Manager installé et du moteur/image locale de l'opérateur. Aucun script téléchargé automatiquement.

Les rapports validés sont affichés et enregistrés dans `logs/` sous un nom horodaté unique, y compris les résultats d'échec valides. La sortie d'erreur brute du moteur n'est pas publiée ; aucun rapport invalide n'est enregistré. Un échec de collecte n'est pas assimilé à un succès. Le choix 8 reste disponible pour importer un rapport manuellement.
