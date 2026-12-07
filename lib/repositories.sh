#!/usr/bin/env bash
# Opérations Git sur les dépôts déclarés dans repositories.conf.
# Aucune opération destructive n'est utilisée.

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

        if [ -e "$target" ]; then
            if [ -d "$target/.git" ] || [ -f "$target/.git" ]; then
                print_info "Déjà présent : $target"
                skipped=$((skipped + 1))
            else
                print_error "Le chemin existe mais n'est pas un dépôt Git : $target"
                failed=$((failed + 1))
            fi
            continue
        fi

        print_info "Clonage depuis $clone_url"
        if git clone "$clone_url" "$target"; then
            print_ok "Dépôt cloné : $target"
            cloned=$((cloned + 1))
        else
            print_error "Échec du clonage : $display_name"
            failed=$((failed + 1))
        fi
    done < "$CONFIG_FILE"

    print_section "RÉSUMÉ DU CLONAGE"
    printf 'Configurés : %s | clonés : %s | déjà présents : %s | erreurs : %s\n' "$total" "$cloned" "$skipped" "$failed"
    log_message "Clonage : total=$total clonés=$cloned présents=$skipped erreurs=$failed"
}

verify_repositories() {
    local directory display_name clone_url target branch upstream changes counts ahead behind
    local total=0 present=0 missing=0 dirty=0 no_upstream=0

    print_section "VÉRIFICATION DES DÉPÔTS"

    while IFS='|' read -r directory display_name clone_url; do
        case "$directory" in
            ''|'#'*) continue ;;
        esac

        total=$((total + 1))
        target="$WORKSPACE_DIR/$directory"
        printf '\n%s\n' "$display_name"

        if [ ! -d "$target/.git" ] && [ ! -f "$target/.git" ]; then
            print_warn "Absent : lancer l'option 1 pour le cloner."
            missing=$((missing + 1))
            continue
        fi

        present=$((present + 1))
        branch="$(git -C "$target" branch --show-current 2>/dev/null)"
        if [ -z "$branch" ]; then
            branch="HEAD détachée"
        fi
        printf '  Branche locale : %s\n' "$branch"

        changes="$(git -C "$target" status --porcelain 2>/dev/null)"
        if [ -n "$changes" ]; then
            print_warn "Modifications locales détectées (préservées)."
            dirty=$((dirty + 1))
        else
            print_ok "Répertoire de travail propre."
        fi

        upstream="$(git -C "$target" rev-parse --abbrev-ref '@{upstream}' 2>/dev/null || true)"
        if [ -z "$upstream" ]; then
            print_warn "Aucune branche amont configurée."
            no_upstream=$((no_upstream + 1))
        else
            printf '  Branche distante suivie : %s\n' "$upstream"
            counts="$(git -C "$target" rev-list --left-right --count 'HEAD...@{upstream}' 2>/dev/null || true)"
            if [ -n "$counts" ]; then
                ahead="$(printf '%s' "$counts" | awk '{print $1}')"
                behind="$(printf '%s' "$counts" | awk '{print $2}')"
                printf '  Commits locaux en avance : %s | en retard : %s\n' "$ahead" "$behind"
                print_info "Comparaison basée sur les dernières références distantes récupérées."
            else
                print_warn "Comparaison distante indisponible (références à récupérer)."
            fi
        fi
    done < "$CONFIG_FILE"

    print_section "RÉSUMÉ DE LA VÉRIFICATION"
    printf 'Configurés : %s | présents : %s | absents : %s | modifiés : %s | sans amont : %s\n' "$total" "$present" "$missing" "$dirty" "$no_upstream"
    log_message "Vérification : total=$total présents=$present absents=$missing modifiés=$dirty sans_amont=$no_upstream"
}

update_repositories() {
    local directory display_name clone_url target changes upstream
    local total=0 updated=0 skipped=0 failed=0

    print_section "MISE À JOUR DES DÉPÔTS"

    while IFS='|' read -r directory display_name clone_url; do
        case "$directory" in
            ''|'#'*) continue ;;
        esac

        total=$((total + 1))
        target="$WORKSPACE_DIR/$directory"
        printf '\n%s\n' "$display_name"

        if [ ! -d "$target/.git" ] && [ ! -f "$target/.git" ]; then
            print_warn "Dépôt absent : clonage nécessaire (option 1)."
            skipped=$((skipped + 1))
            continue
        fi

        changes="$(git -C "$target" status --porcelain 2>/dev/null)"
        if [ -n "$changes" ]; then
            print_warn "Modifications locales détectées : mise à jour ignorée pour éviter tout écrasement."
            skipped=$((skipped + 1))
            continue
        fi

        upstream="$(git -C "$target" rev-parse --abbrev-ref '@{upstream}' 2>/dev/null || true)"
        if [ -z "$upstream" ]; then
            print_warn "Aucune branche amont configurée : mise à jour impossible."
            skipped=$((skipped + 1))
            continue
        fi

        if ! git -C "$target" fetch --prune; then
            print_error "Échec de récupération des références distantes."
            failed=$((failed + 1))
            continue
        fi

        if git -C "$target" merge --ff-only '@{upstream}'; then
            print_ok "Dépôt synchronisé (avance rapide uniquement)."
            updated=$((updated + 1))
        else
            print_warn "Mise à jour impossible en avance rapide. Vérification manuelle nécessaire."
            failed=$((failed + 1))
        fi
    done < "$CONFIG_FILE"

    print_section "RÉSUMÉ DE LA MISE À JOUR"
    printf 'Traités : %s | synchronisés : %s | ignorés : %s | erreurs : %s\n' "$total" "$updated" "$skipped" "$failed"
    log_message "Mise à jour : total=$total synchronisés=$updated ignorés=$skipped erreurs=$failed"
}
