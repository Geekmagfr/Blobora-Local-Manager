#!/usr/bin/env bash
# Diagnostic et maintenance facultative d'Apple Container.
# Compatible Bash 3.2+. Les commandes réelles ne sont exécutées que sur demande.

APPLE_CONTAINER_UPDATE_SCRIPT="${BLOBORA_CONTAINER_UPDATE_SCRIPT:-/usr/local/bin/update-container.sh}"
APPLE_CONTAINER_TEST_IMAGE="${BLOBORA_CONTAINER_TEST_IMAGE:-alpine:latest}"
APPLE_CONTAINER_STATUS="not_checked"
APPLE_CONTAINER_COMPATIBILITY="unknown"

apple_container_log() {
    if command -v log_message >/dev/null 2>&1; then
        log_message "Apple Container: $*"
    fi
}

apple_container_compatibility() {
    local architecture="$1" product_version="$2" major
    major="${product_version%%.*}"

    case "$architecture" in
        arm64)
            case "$major" in
                ''|*[!0-9]*) APPLE_CONTAINER_COMPATIBILITY="unknown" ;;
                *)
                    if [ "$major" -ge 26 ]; then
                        APPLE_CONTAINER_COMPATIBILITY="supported"
                    else
                        APPLE_CONTAINER_COMPATIBILITY="limited"
                    fi
                    ;;
            esac
            ;;
        *)
            APPLE_CONTAINER_COMPATIBILITY="unsupported"
            ;;
    esac

    case "$APPLE_CONTAINER_COMPATIBILITY" in
        supported)
            print_ok "Compatibilité matérielle et système : Apple silicon / macOS $product_version (prérequis documentés)."
            ;;
        limited)
            print_warn "Compatibilité non prise en charge : Apple Container vise macOS 26 ou ultérieur ; macOS $product_version peut présenter des limitations."
            ;;
        unsupported)
            print_error "Architecture non prise en charge par Apple Container : $architecture (Apple silicon requis)."
            ;;
        *)
            print_warn "Compatibilité matérielle/système indéterminée ; aucune compatibilité n'est présumée."
            ;;
    esac
    apple_container_log "compatibility=$APPLE_CONTAINER_COMPATIBILITY architecture=$architecture macos=$product_version"
}

apple_container_diagnostics() {
    local system_name architecture product_version version_output version_rc status_output status_rc answer probe_output probe_rc

    print_section "DIAGNOSTIC APPLE CONTAINER"
    system_name="$(uname -s 2>/dev/null)"
    if [ "$system_name" != "Darwin" ]; then
        APPLE_CONTAINER_STATUS="not_applicable"
        print_info "Non applicable : Apple Container fonctionne sur macOS uniquement."
        apple_container_log "diagnostic non_applicable system=$system_name"
        return 0
    fi

    printf '\n  Architecture (uname -m) :\n'
    architecture="$(uname -m 2>/dev/null)"
    printf '  %s\n' "$architecture"
    printf '\n  Informations macOS (sw_vers) :\n'
    sw_vers 2>&1
    product_version="$(sw_vers -productVersion 2>/dev/null)"
    apple_container_compatibility "$architecture" "$product_version"

    if ! command -v container >/dev/null 2>&1; then
        APPLE_CONTAINER_STATUS="not_installed"
        print_warn "Apple Container n'est pas installé (commande container absente du PATH)."
        apple_container_log "diagnostic not_installed"
        return 0
    fi

    printf '\n  Version de la CLI :\n'
    version_output="$(container --version 2>&1)"
    version_rc=$?
    printf '%s\n' "$version_output"
    apple_container_log "container --version rc=$version_rc output=$version_output"
    if [ "$version_rc" -ne 0 ]; then
        print_warn "La version de la CLI n'a pas pu être déterminée."
    fi

    printf '\n  Version des composants :\n'
    container system version 2>&1
    version_rc=$?
    apple_container_log "container system version rc=$version_rc"

    printf '\n  État du service :\n'
    status_output="$(container system status 2>&1)"
    status_rc=$?
    printf '%s\n' "$status_output"
    apple_container_log "container system status rc=$status_rc output=$status_output"
    if [ "$status_rc" -ne 0 ]; then
        APPLE_CONTAINER_STATUS="unavailable"
        print_warn "Apple Container est installé mais son service est indisponible."
        return 0
    fi

    print_info "Le service répond. Un test fonctionnel va lancer une image temporaire avec --rm."
    print_warn "Si l'image n'est pas déjà présente, Apple Container la téléchargera (connexion Internet et espace disque nécessaires)."
    printf '  Lancer ce test non destructif maintenant ? [o/N] '
    answer=""
    if ! read -r answer; then
        answer=""
    fi
    case "$answer" in
        o|O|oui|OUI|y|Y|yes|YES) ;;
        *)
            APPLE_CONTAINER_STATUS="not_verified"
            print_warn "Test fonctionnel non lancé : fonctionnement non vérifié."
            apple_container_log "functional_probe skipped"
            return 0
            ;;
    esac

    printf '\n  Test fonctionnel : container run --rm %s /bin/echo BLOBORA_APPLE_CONTAINER_OK\n' "$APPLE_CONTAINER_TEST_IMAGE"
    probe_output="$(container run --rm "$APPLE_CONTAINER_TEST_IMAGE" /bin/echo BLOBORA_APPLE_CONTAINER_OK 2>&1)"
    probe_rc=$?
    printf '%s\n' "$probe_output"
    apple_container_log "functional_probe rc=$probe_rc output=$probe_output"
    if [ "$probe_rc" -eq 0 ] && printf '%s' "$probe_output" | grep 'BLOBORA_APPLE_CONTAINER_OK' >/dev/null 2>&1; then
        APPLE_CONTAINER_STATUS="operational"
        print_ok "Apple Container est opérationnel : le test réel a réussi."
    else
        APPLE_CONTAINER_STATUS="degraded"
        print_error "Le test fonctionnel Apple Container a échoué."
    fi
    apple_container_log "diagnostic status=$APPLE_CONTAINER_STATUS"
}

# Une version non reconnue ne doit jamais provoquer un arrêt du service.
apple_container_installed_version() {
    local output
    output="$(container --version 2>&1)" || return 1
    if [[ "$output" =~ ^container[[:space:]]+(CLI[[:space:]]+)?version[[:space:]]+([0-9]+\.[0-9]+\.[0-9]+)([[:space:]]+\(.*\))?$ ]]; then
        printf '%s\n' "${BASH_REMATCH[2]}"
    else
        return 1
    fi
}

apple_container_check_release() {
    local installed="$1" response result
    if ! command -v curl >/dev/null 2>&1 || ! command -v python3 >/dev/null 2>&1; then
        print_error "curl et Python 3 sont nécessaires pour vérifier les versions."
        return 1
    fi
    response="$(curl -q --fail --silent --show-error --connect-timeout 5 --max-time 15 --max-filesize 1048576 \
        --proto '=https' https://api.github.com/repos/apple/container/releases/latest)" || {
        print_error "Vérification distante impossible ; aucune mise à jour lancée."
        return 1
    }
    result="$(printf '%s' "$response" | python3 "$PROJECT_ROOT/tools/apple_container_release.py" "$installed")" || {
        print_error "Publication stable non vérifiable ; aucune mise à jour lancée."
        return 1
    }
    APPLE_CONTAINER_LATEST="${result%%$'\n'*}"
    APPLE_CONTAINER_RELEASE_STATE="${result##*$'\n'}"
    printf '  Version installée : %s\n  Version stable officielle : %s\n' "$installed" "$APPLE_CONTAINER_LATEST"
    apple_container_log "release installed=$installed latest=$APPLE_CONTAINER_LATEST state=$APPLE_CONTAINER_RELEASE_STATE"
}

apple_container_update() {
    local answer output command_rc installed updated target

    print_section "MISE À JOUR APPLE CONTAINER"
    if [ "$(uname -s 2>/dev/null)" != "Darwin" ]; then
        print_warn "La mise à jour Apple Container est réservée à macOS."
        return 1
    fi
    if ! command -v container >/dev/null 2>&1; then
        print_warn "Commande container introuvable : aucune mise à jour possible."
        return 1
    fi
    installed="$(apple_container_installed_version)" || {
        print_error "Version installée non reconnue ; aucune mise à jour lancée."
        return 1
    }
    apple_container_check_release "$installed" || return 1
    case "$APPLE_CONTAINER_RELEASE_STATE" in
        current) print_ok "Apple Container est à jour."; return 0 ;;
        ahead) print_info "Version installée plus récente que la publication stable ; aucune rétrogradation."; return 0 ;;
        newer) target="$APPLE_CONTAINER_LATEST" ;;
        *) print_error "État de version inconnu."; return 1 ;;
    esac
    print_info "Nouvelle version disponible : $target"
    printf '  Notes de version : https://github.com/apple/container/releases/latest\n'

    if [ ! -f "$APPLE_CONTAINER_UPDATE_SCRIPT" ] || [ ! -x "$APPLE_CONTAINER_UPDATE_SCRIPT" ]; then
        print_error "Script absent ou non exécutable : $APPLE_CONTAINER_UPDATE_SCRIPT"
        apple_container_log "update refused script_missing path=$APPLE_CONTAINER_UPDATE_SCRIPT"
        return 1
    fi

    print_warn "L'arrêt du système Apple Container peut interrompre tous les conteneurs en cours."
    printf '  Confirmer l’arrêt puis la mise à jour via %s ? [o/N] ' "$APPLE_CONTAINER_UPDATE_SCRIPT"
    answer=""
    if ! read -r answer; then
        answer=""
    fi
    case "$answer" in
        o|O|oui|OUI|y|Y|yes|YES) ;;
        *)
            print_info "Mise à jour annulée : aucune commande n'a été exécutée."
            apple_container_log "update cancelled"
            return 0
            ;;
    esac

    printf '\n  Étape 1/3 : container system stop\n'
    output="$(container system stop 2>&1)"
    command_rc=$?
    printf '%s\n' "$output"
    apple_container_log "container system stop rc=$command_rc output=$output"
    if [ "$command_rc" -ne 0 ]; then
        print_error "L'arrêt du système a échoué (code $command_rc). Le script de mise à jour n'a pas été lancé."
        return "$command_rc"
    fi
    print_ok "Système Apple Container arrêté."

    printf '\n  Étape 2/3 : %s\n' "$APPLE_CONTAINER_UPDATE_SCRIPT"
    output="$("$APPLE_CONTAINER_UPDATE_SCRIPT" 2>&1)"
    command_rc=$?
    printf '%s\n' "$output"
    apple_container_log "update script rc=$command_rc output=$output"
    if [ "$command_rc" -ne 0 ]; then
        print_error "La mise à jour a échoué (code $command_rc). Le système n'est pas redémarré automatiquement."
        return "$command_rc"
    fi
    print_ok "Script de mise à jour terminé avec succès."

    # La documentation Apple demande de redémarrer le service après la mise à jour.
    printf '\n  Étape 3/3 : container system start\n'
    output="$(container system start 2>&1)"
    command_rc=$?
    printf '%s\n' "$output"
    apple_container_log "container system start rc=$command_rc output=$output"
    if [ "$command_rc" -ne 0 ]; then
        APPLE_CONTAINER_STATUS="unavailable"
        print_error "La mise à jour est terminée, mais le redémarrage du service a échoué (code $command_rc)."
        return "$command_rc"
    fi

    printf '\n  Vérification post-mise à jour : container system status\n'
    output="$(container system status 2>&1)"
    command_rc=$?
    printf '%s\n' "$output"
    apple_container_log "post_update_status rc=$command_rc output=$output"
    if [ "$command_rc" -eq 0 ]; then
        APPLE_CONTAINER_STATUS="available"
        print_ok "Apple Container répond après la mise à jour."
        printf '\n  Version après mise à jour :\n'
        container system version 2>&1
        command_rc=$?
        apple_container_log "post_update_version rc=$command_rc"
        [ "$command_rc" -eq 0 ] || return "$command_rc"
        updated="$(apple_container_installed_version)" || {
            print_error "Version après mise à jour non vérifiable."
            return 1
        }
        if [ "$updated" != "$target" ]; then
            print_error "Version attendue : $target ; version constatée : $updated. Vérification requise."
            return 1
        fi
        print_ok "Version $updated confirmée."
    else
        APPLE_CONTAINER_STATUS="unavailable"
        print_error "Le service reste indisponible après la mise à jour."
        return "$command_rc"
    fi
    return 0
}

# Import explicite : aucune exécution du fournisseur d'un dépôt utilisateur.
apple_container_storage_report() {
    local report
    print_section "DIAGNOSTIC DU STOCKAGE PORTAL"
    if ! command -v python3 >/dev/null 2>&1; then
        print_warn "Python 3 requis pour lire le rapport JSON."
        return 1
    fi
    printf '  Chemin du rapport JSON (vide pour annuler) : '
    report=""
    read -r report || return 1
    [ -n "$report" ] || return 0
    python3 "$PROJECT_ROOT/tools/storage_report.py" -- "$report"
}

# Collecte via un instantané du fournisseur approuvé, jamais un script de manifeste.
apple_container_collect_storage() {
    local instance choice action answer
    print_section "COLLECTE DU STOCKAGE PORTAL"
    if ! command -v python3 >/dev/null 2>&1; then
        print_warn "Python 3 requis."
        return 1
    fi
    printf '  Instance [portail-test] : '
    read -r instance || return 1
    instance="${instance:-portail-test}"
    printf '  1. Diagnostic passif\n  2. Sonde du dossier partagé\n  3. Sonde du volume natif\n  0. Annuler\n  Choix : '
    read -r choice || return 1
    case "$choice" in
        1) action=storage ;;
        2) action=storage-probe ;;
        3) action=native-volume-probe ;;
        *) return 0 ;;
    esac
    if [ "$choice" = "1" ]; then
        python3 "$PROJECT_ROOT/tools/collect_storage.py" "$action" --root "$WORKSPACE_DIR/Blobora-Portal" --instance "$instance" --logs "$LOG_DIR"
    else
        print_warn "Sonde temporaire : lance une image locale de l'instance et crée des ressources jetables. Aucun volume métier n'est utilisé."
        printf '  Confirmer la sonde active ? [o/N] '
        read -r answer || return 1
        case "$answer" in
            o|O|oui|OUI) ;;
            *) return 0 ;;
        esac
        python3 "$PROJECT_ROOT/tools/collect_storage.py" "$action" --root "$WORKSPACE_DIR/Blobora-Portal" --instance "$instance" --logs "$LOG_DIR" --confirm-active
    fi
}
