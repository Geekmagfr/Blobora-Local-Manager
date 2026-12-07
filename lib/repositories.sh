#!/usr/bin/env bash
# Adaptateur CLI : orchestration du catalogue et présentation des résultats.
# Les opérations Git sont déléguées à lib/git_core.sh.

clone_repositories() {
    local directory display_name clone_url target
    local total=0 cloned=0 skipped=0 failed=0

    print_section "CLONAGE DES DÉPÔTS"
    if ! mkdir -p "$WORKSPACE_DIR"; then
        print_error "Impossible de créer le workspace : $WORKSPACE_DIR"
        return 1
    fi

    while IFS='|' read -r directory display_name clone_url; do
        case "$directory" in
            ''|'#'*) continue ;;
        esac

        total=$((total + 1))
        target="$WORKSPACE_DIR/$directory"
        printf '\n%s\n' "$display_name"

        git_core_clone "$directory" "$display_name" "$clone_url" "$target"
        case "$GIT_CORE_ACTION" in
            cloned)
                print_ok "$GIT_CORE_MESSAGE"
                cloned=$((cloned + 1))
                ;;
            already_present)
                print_info "$GIT_CORE_MESSAGE"
                skipped=$((skipped + 1))
                ;;
            *)
                print_error "$GIT_CORE_MESSAGE"
                failed=$((failed + 1))
                ;;
        esac
    done < "$CONFIG_FILE"

    print_section "RÉSUMÉ DU CLONAGE"
    printf 'Configurés : %s | clonés : %s | déjà présents : %s | erreurs : %s\n' "$total" "$cloned" "$skipped" "$failed"
    log_message "Clonage : total=$total clonés=$cloned présents=$skipped erreurs=$failed"
}

verify_repositories() {
    local directory display_name clone_url target
    local total=0 present=0 missing=0 dirty=0 no_upstream=0 failed=0

    print_section "VÉRIFICATION DES DÉPÔTS"

    while IFS='|' read -r directory display_name clone_url; do
        case "$directory" in
            ''|'#'*) continue ;;
        esac

        total=$((total + 1))
        target="$WORKSPACE_DIR/$directory"
        printf '\n%s\n' "$display_name"

        if ! git_core_is_repository "$target"; then
            print_warn "Absent : lancer l'option 1 pour le cloner."
            missing=$((missing + 1))
            continue
        fi

        git_core_inspect "$target"
        if [ "$GIT_CORE_STATUS" = "error" ]; then
            print_error "$GIT_CORE_MESSAGE"
            failed=$((failed + 1))
            continue
        fi

        present=$((present + 1))
        printf '  Branche locale : %s\n' "$GIT_CORE_BRANCH"
        [ -n "$GIT_CORE_HEAD" ] && printf '  Commit HEAD : %s\n' "$GIT_CORE_HEAD"

        if [ "$GIT_CORE_WORKTREE" = "dirty" ]; then
            print_warn "Modifications locales détectées (préservées)."
            dirty=$((dirty + 1))
        else
            print_ok "Répertoire de travail propre."
        fi

        if [ -z "$GIT_CORE_UPSTREAM" ]; then
            print_warn "Aucune branche amont configurée."
            no_upstream=$((no_upstream + 1))
        else
            printf '  Branche distante suivie : %s\n' "$GIT_CORE_UPSTREAM"
            if [ -n "$GIT_CORE_AHEAD" ] && [ -n "$GIT_CORE_BEHIND" ]; then
                printf '  Commits locaux en avance : %s | en retard : %s\n' "$GIT_CORE_AHEAD" "$GIT_CORE_BEHIND"
                print_info "Comparaison basée sur les dernières références distantes récupérées."
            else
                print_warn "Comparaison distante indisponible (références à récupérer)."
            fi
        fi
    done < "$CONFIG_FILE"

    print_section "RÉSUMÉ DE LA VÉRIFICATION"
    printf 'Configurés : %s | présents : %s | absents : %s | modifiés : %s | sans amont : %s | erreurs : %s\n' "$total" "$present" "$missing" "$dirty" "$no_upstream" "$failed"
    log_message "Vérification : total=$total présents=$present absents=$missing modifiés=$dirty sans_amont=$no_upstream erreurs=$failed"
}

update_repositories() {
    local directory display_name clone_url target
    local total=0 updated=0 skipped=0 failed=0

    print_section "MISE À JOUR DES DÉPÔTS"

    while IFS='|' read -r directory display_name clone_url; do
        case "$directory" in
            ''|'#'*) continue ;;
        esac

        total=$((total + 1))
        target="$WORKSPACE_DIR/$directory"
        printf '\n%s\n' "$display_name"

        if ! git_core_is_repository "$target"; then
            print_warn "Dépôt absent : clonage nécessaire (option 1)."
            skipped=$((skipped + 1))
            continue
        fi

        git_core_fast_forward "$target"
        case "$GIT_CORE_STATUS" in
            success)
                print_ok "$GIT_CORE_MESSAGE"
                updated=$((updated + 1))
                ;;
            skipped)
                print_warn "$GIT_CORE_MESSAGE"
                skipped=$((skipped + 1))
                ;;
            warning)
                print_warn "$GIT_CORE_MESSAGE"
                failed=$((failed + 1))
                ;;
            *)
                print_error "$GIT_CORE_MESSAGE"
                failed=$((failed + 1))
                ;;
        esac
    done < "$CONFIG_FILE"

    print_section "RÉSUMÉ DE LA MISE À JOUR"
    printf 'Traités : %s | synchronisés : %s | ignorés : %s | erreurs : %s\n' "$total" "$updated" "$skipped" "$failed"
    log_message "Mise à jour : total=$total synchronisés=$updated ignorés=$skipped erreurs=$failed"
}
