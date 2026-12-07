#!/usr/bin/env bash
# Helpers d'affichage du terminal.

print_section() {
    printf '\n========================================================\n'
    printf ' %s\n' "$1"
    printf '========================================================\n'
}

print_ok() { printf '[OK] %s\n' "$1"; }
print_warn() { printf '[ATTENTION] %s\n' "$1"; }
print_error() { printf '[ERREUR] %s\n' "$1"; }
print_info() { printf '[INFO] %s\n' "$1"; }
