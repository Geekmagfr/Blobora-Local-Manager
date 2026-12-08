#!/usr/bin/env bash
# Diagnostic de l'environnement et des manifestes Blobora.
# Compatible Bash 3.2+. Aucun installateur ni script du dépôt n'est exécuté.

environment_diagnostics() {
    local directory display_name clone_url target python_command

    print_section "DIAGNOSTIC DE L'ENVIRONNEMENT"
    printf '  Système : %s\n' "$(uname -s 2>/dev/null || printf 'inconnu')"
    printf '  Bash : %s\n' "${BASH_VERSION:-inconnu}"

    if command -v git >/dev/null 2>&1; then
        print_ok "Git disponible : $(git --version 2>/dev/null)"
    else
        print_error "Git introuvable."
    fi

    if [ -d "$WORKSPACE_DIR" ]; then
        if [ -w "$WORKSPACE_DIR" ]; then
            print_ok "Workspace accessible en écriture : $WORKSPACE_DIR"
        else
            print_warn "Workspace non accessible en écriture : $WORKSPACE_DIR"
        fi
    else
        print_warn "Workspace absent : $WORKSPACE_DIR"
    fi

    python_command=""
    if command -v python3 >/dev/null 2>&1; then
        python_command="$(command -v python3)"
        print_ok "Analyseur de manifestes disponible : $("$python_command" --version 2>&1)"
    else
        print_warn "Python 3 absent : les manifestes ne seront pas analysés. Le gestionnaire reste utilisable."
    fi

    print_section "MANIFESTES DES PROJETS"
    while IFS='|' read -r directory display_name clone_url; do
        case "$directory" in
            ''|'#'*) continue ;;
        esac
        target="$WORKSPACE_DIR/$directory"
        printf '\n%s\n' "$display_name"
        if [ ! -d "$target" ]; then
            print_warn "Dépôt absent du workspace."
            continue
        fi
        if [ -L "$target" ]; then
            print_warn "Dépôt ignoré : le répertoire est un lien symbolique."
            continue
        fi
        if [ -r "$target" ] && [ -x "$target" ]; then
            if [ -w "$target" ]; then
                print_ok "Droits du dépôt : lecture et écriture disponibles."
            else
                print_warn "Droits du dépôt : lecture disponible, écriture absente."
            fi
        else
            print_warn "Droits du dépôt insuffisants pour le parcourir."
        fi
        if git_core_is_repository "$target"; then
            git_core_inspect "$target"
            printf '  Git : branche %s | HEAD %s | worktree %s\n' "$GIT_CORE_BRANCH" "$GIT_CORE_HEAD" "$GIT_CORE_WORKTREE"
            if [ -n "$GIT_CORE_UPSTREAM" ]; then
                printf '  Suivi : %s | avance %s | retard %s\n' "$GIT_CORE_UPSTREAM" "${GIT_CORE_AHEAD:-?}" "${GIT_CORE_BEHIND:-?}"
            else
                print_warn "Aucune branche amont configurée."
            fi
        else
            print_warn "État Git indisponible : dépôt absent ou invalide."
        fi
        if [ -z "$python_command" ]; then
            print_warn "Analyse ignorée (Python 3 indisponible)."
            continue
        fi
        "$python_command" "$PROJECT_ROOT/tools/environment_manifest.py" --repo-root "$target"
        case "$?" in
            0) ;;
            2) print_warn "Diagnostic incomplet : corriger ou ajouter le manifeste." ;;
            *) print_error "Échec inattendu de l'analyse du manifeste." ;;
        esac

        "$python_command" "$PROJECT_ROOT/tools/validation_catalog.py" --repo-root "$target" --collect-evidence
        case "$?" in
            0) ;;
            2) print_warn "Catalogue de validations invalide : vérifier .blobora-validation.json." ;;
            *) print_error "Échec inattendu de la lecture du catalogue de validations." ;;
        esac
    done < "$CONFIG_FILE"

    log_message "Diagnostic de l'environnement terminé."
}
