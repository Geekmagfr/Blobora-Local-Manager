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
. "$PROJECT_ROOT/lib/repositories.sh"

mkdir -p "$LOG_DIR" 2>/dev/null || true
LOG_FILE="$LOG_DIR/local-manager-$(date '+%Y%m%d').log"

log_message() {
    printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >> "$LOG_FILE"
}

pause_menu() {
    printf '\nAppuie sur Entrée pour continuer...'
    read -r _
}

show_header() {
    clear 2>/dev/null || true
    printf '\n'
    printf '╔══════════════════════════════════════════════════════╗\n'
    printf '║              BLOBORA LOCAL MANAGER                  ║\n'
    printf '║         Gestion de l’environnement local            ║\n'
    printf '╚══════════════════════════════════════════════════════╝\n'
    printf '\nWorkspace : %s\n\n' "$WORKSPACE_DIR"
}

tools_menu() {
    local choice
    while true; do
        show_header
        printf '%s\n' '-------------------- OUTILS LOCAUX --------------------'
        printf '  1. Diagnostic général (prévu en A1)\n'
        printf '  2. Langages et runtimes (prévu en A1)\n'
        printf '  3. Outils de développement (prévu en A1)\n'
        printf '  4. Outils de traitement local (prévu en A1)\n'
        printf '  5. Dépendances spécifiques aux projets (prévu en A3)\n'
        printf '  0. Retour au menu principal\n\n'
        printf 'Choix : '
        read -r choice
        case "$choice" in
            0) return ;;
            1|2|3|4|5)
                printf '\nCette fonctionnalité sera développée dans une étape ultérieure.\n'
                pause_menu
                ;;
            *) printf '\nChoix invalide.\n'; pause_menu ;;
        esac
    done
}

main_menu() {
    local choice
    while true; do
        show_header
        printf '%s\n' '--------------------- MENU PRINCIPAL ------------------'
        printf '  1. Cloner les dépôts\n'
        printf '  2. Vérifier les dépôts\n'
        printf '  3. Mettre à jour les dépôts\n'
        printf '  4. Outils et environnement local\n'
        printf '  0. Quitter\n\n'
        printf 'Choix : '
        read -r choice
        case "$choice" in
            1) clone_repositories; pause_menu ;;
            2) verify_repositories; pause_menu ;;
            3) update_repositories; pause_menu ;;
            4) tools_menu ;;
            0) log_message "Fermeture du gestionnaire."; printf '\nÀ bientôt !\n'; exit 0 ;;
            *) printf '\nChoix invalide.\n'; pause_menu ;;
        esac
    done
}

if ! command -v git >/dev/null 2>&1; then
    printf 'ERREUR : Git est introuvable. Installe Git avant de lancer le gestionnaire.\n' >&2
    printf 'Documentation : https://git-scm.com/downloads\n' >&2
    exit 1
fi

if [ ! -f "$CONFIG_FILE" ]; then
    printf 'ERREUR : fichier de configuration introuvable : %s\n' "$CONFIG_FILE" >&2
    exit 1
fi

log_message "Démarrage. Workspace : $WORKSPACE_DIR"
main_menu
