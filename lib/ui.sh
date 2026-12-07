#!/usr/bin/env bash
# Blobora Local Manager — identité visuelle et composants d'affichage.
# Compatible Bash 3.2+ (macOS). Aucun outil externe requis.

ui_init() {
    UI_COLOR=0
    UI_ASCII=0

    # Les couleurs sont désactivées en redirection, en mode NO_COLOR ou TERM=dumb.
    if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-dumb}" != "dumb" ]; then
        UI_COLOR=1
    fi

    # BLOBORA_ASCII=1 force un affichage sans caractères Unicode.
    case "${BLOBORA_ASCII:-0}" in
        1|yes|true) UI_ASCII=1 ;;
    esac

    UI_RESET=''
    UI_BOLD=''
    UI_DIM=''
    UI_CYAN=''
    UI_BLUE=''
    UI_GREEN=''
    UI_YELLOW=''
    UI_RED=''
    UI_MAGENTA=''
    UI_WHITE=''

    if [ "$UI_COLOR" -eq 1 ]; then
        UI_RESET='\033[0m'
        UI_BOLD='\033[1m'
        UI_DIM='\033[2m'
        UI_CYAN='\033[36m'
        UI_BLUE='\033[34m'
        UI_GREEN='\033[32m'
        UI_YELLOW='\033[33m'
        UI_RED='\033[31m'
        UI_MAGENTA='\033[35m'
        UI_WHITE='\033[97m'
    fi
}

ui_icon() {
    local symbol="$1"
    if [ "$UI_ASCII" -eq 1 ]; then
        case "$symbol" in
            brand) printf '@' ;;
            clone) printf '>' ;;
            verify) printf '?' ;;
            update) printf '^' ;;
            tools) printf '*' ;;
            quit) printf 'x' ;;
            ok) printf '[OK]' ;;
            warn) printf '[!]' ;;
            error) printf '[X]' ;;
            info) printf '[i]' ;;
            bullet) printf '-' ;;
            *) printf '*' ;;
        esac
    else
        case "$symbol" in
            brand) printf '◈' ;;
            clone) printf '⇩' ;;
            verify) printf '⌕' ;;
            update) printf '↻' ;;
            tools) printf '⚙' ;;
            quit) printf '⏻' ;;
            ok) printf '✓' ;;
            warn) printf '⚠' ;;
            error) printf '✖' ;;
            info) printf 'ℹ' ;;
            bullet) printf '•' ;;
            *) printf '◆' ;;
        esac
    fi
}

ui_header() {
    local workspace="$1"
    printf '\n'
    printf '%b╭──────────────────────────────────────────────────────╮%b\n' "$UI_CYAN$UI_BOLD" "$UI_RESET"
    printf '%b│%b  %b' "$UI_CYAN$UI_BOLD" "$UI_RESET" "$UI_MAGENTA"
    ui_icon brand
    printf '%b  BLOBORA %b%bLOCAL MANAGER%b\n' "$UI_RESET" "$UI_CYAN" "$UI_BOLD" "$UI_RESET"
    printf '%b│%b       Gestion de l’environnement local              %b│%b\n' "$UI_CYAN$UI_BOLD" "$UI_RESET" "$UI_CYAN$UI_BOLD" "$UI_RESET"
    printf '%b╰──────────────────────────────────────────────────────╯%b\n' "$UI_CYAN$UI_BOLD" "$UI_RESET"
    printf '\n'
    printf '  %bWORKSPACE%b  %s\n\n' "$UI_DIM" "$UI_RESET" "$workspace"
}

print_section() {
    printf '\n%b┌─ %s ─────────────────────────────────────────────────%b\n' "$UI_BLUE$UI_BOLD" "$1" "$UI_RESET"
}

print_ok() {
    printf '  %b' "$UI_GREEN"
    ui_icon ok
    printf '%b %s\n' "$UI_RESET" "$1"
}

print_warn() {
    printf '  %b' "$UI_YELLOW"
    ui_icon warn
    printf '%b %s\n' "$UI_RESET" "$1"
}

print_error() {
    printf '  %b' "$UI_RED"
    ui_icon error
    printf '%b %s\n' "$UI_RESET" "$1"
}

print_info() {
    printf '  %b' "$UI_CYAN"
    ui_icon info
    printf '%b %s\n' "$UI_RESET" "$1"
}

ui_menu_item() {
    local number="$1" symbol="$2" label="$3"
    printf '  %b%s%b  %b%s%b  %s\n' "$UI_CYAN$UI_BOLD" "$number" "$UI_RESET" "$UI_MAGENTA" "$(ui_icon "$symbol")" "$UI_RESET" "$label"
}

ui_prompt() {
    printf '\n%b➜%b Ton choix : ' "$UI_CYAN$UI_BOLD" "$UI_RESET"
}
