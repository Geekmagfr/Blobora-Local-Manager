#!/usr/bin/env bash
# Blobora Local Manager — point d'entrée (Bash 3.2+).

set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"

# Par défaut, les dépôts sont placés dans le répertoire parent du gestionnaire.
# Cela permet de travailler directement depuis un disque externe sans chemin fixe.
# BLOBORA_WORKSPACE reste disponible pour imposer un emplacement différent.
if [ -n "${BLOBORA_WORKSPACE:-}" ]; then
    WORKSPACE_DIR="$BLOBORA_WORKSPACE"
else
    WORKSPACE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
fi

CONFIG_FILE="$PROJECT_ROOT/config/repositories.conf"
LOG_DIR="$PROJECT_ROOT/logs"

. "$PROJECT_ROOT/lib/ui.sh"
. "$PROJECT_ROOT/lib/git_core.sh"
. "$PROJECT_ROOT/lib/repositories.sh"
. "$PROJECT_ROOT/lib/environment.sh"
. "$PROJECT_ROOT/lib/apple_container.sh"
ui_init

mkdir -p "$LOG_DIR" 2>/dev/null || true
LOG_FILE="$LOG_DIR/local-manager-$(date '+%Y%m%d').log"

log_message() {
    printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$LOG_FILE"
}

pause_menu() {
    printf '\n%bAppuie sur Entrée pour continuer...%b' "$UI_DIM" "$UI_RESET"
    read -r _
}

show_header() {
    clear 2>/dev/null || true
    ui_header "$WORKSPACE_DIR"
}

tools_menu() {
    local choice
    while true; do
        show_header
        print_section "OUTILS LOCAUX"
        ui_menu_item "1" tools "Diagnostic système et manifestes projets"
        ui_menu_item "2" tools "Langages et runtimes (à compléter)"
        ui_menu_item "3" tools "Outils de développement (à compléter)"
        ui_menu_item "4" tools "Outils de traitement local (à compléter)"
        ui_menu_item "5" tools "Dépendances spécifiques aux projets (incluses dans le diagnostic)"
        ui_menu_item "6" tools "Diagnostiquer Apple Container (macOS)"
        ui_menu_item "7" update "Vérifier et mettre à jour Apple Container (macOS)"
        ui_menu_item "8" tools "Lire un rapport de stockage Portal (JSON)"
        ui_menu_item "9" tools "Collecter un diagnostic de stockage Portal"
        ui_menu_item "0" quit "Retour au menu principal"
        ui_prompt
        read -r choice
        case "$choice" in
            0) return ;;
            1|5) environment_diagnostics; pause_menu ;;
            6) apple_container_diagnostics; pause_menu ;;
            7) apple_container_update; pause_menu ;;
            8) apple_container_storage_report; pause_menu ;;
            9) apple_container_collect_storage; pause_menu ;;
            2|3|4)
                print_info "Cette catégorie sera enrichie dans une étape ultérieure."
                pause_menu
                ;;
            *) print_warn "Choix invalide."; pause_menu ;;
        esac
    done
}

main_menu() {
    local choice
    local show_startup_tip=1
    while true; do
        show_header
        if [ "$show_startup_tip" -eq 1 ] && [ "$(uname -s 2>/dev/null)" = "Darwin" ]; then
            print_info "GUI Apple Container disponibles sur macOS, par exemple Orchard : https://orchard.andon.dev/"
            show_startup_tip=0
        fi
        print_section "MENU PRINCIPAL"
        ui_menu_item "1" clone "Cloner les dépôts"
        ui_menu_item "2" verify "Vérifier les dépôts"
        ui_menu_item "3" update "Mettre à jour les dépôts"
        ui_menu_item "4" tools "Outils et environnement local"
        ui_menu_item "0" quit "Quitter"
        ui_prompt
        read -r choice
        case "$choice" in
            1) clone_repositories; pause_menu ;;
            2) verify_repositories; pause_menu ;;
            3) update_repositories; pause_menu ;;
            4) tools_menu ;;
            0) log_message "Fermeture du gestionnaire."; printf '\nÀ bientôt !\n'; exit 0 ;;
            *) print_warn "Choix invalide."; pause_menu ;;
        esac
    done
}

if ! command -v git >/dev/null 2>&1; then
    print_error "Git est introuvable. Installe Git avant de lancer le gestionnaire." >&2
    printf '  Documentation : https://git-scm.com/downloads\n' >&2
    exit 1
fi

if [ ! -f "$CONFIG_FILE" ]; then
    print_error "Fichier de configuration introuvable : $CONFIG_FILE" >&2
    exit 1
fi

log_message "Démarrage. Workspace : $WORKSPACE_DIR"
main_menu
