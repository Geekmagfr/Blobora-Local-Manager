#!/usr/bin/env bash
# Blobora Git Core — opérations Git indépendantes de toute interface.
# API interne Bash 3.2+. Les identifiants de dépôts et chemins sont résolus
# par l'adaptateur appelant à partir de sa configuration de confiance.

git_core_reset_result() {
    GIT_CORE_STATUS="success"
    GIT_CORE_ERROR_CODE=""
    GIT_CORE_MESSAGE=""
    GIT_CORE_ACTION=""
    GIT_CORE_BRANCH=""
    GIT_CORE_HEAD=""
    GIT_CORE_UPSTREAM=""
    GIT_CORE_WORKTREE=""
    GIT_CORE_AHEAD=""
    GIT_CORE_BEHIND=""
}

git_core_result() {
    GIT_CORE_STATUS="$1"
    GIT_CORE_ERROR_CODE="$2"
    GIT_CORE_MESSAGE="$3"
    GIT_CORE_ACTION="$4"
}

git_core_is_repository() {
    local target="$1"
    [ -d "$target/.git" ] || [ -f "$target/.git" ]
}

# Clone uniquement vers un chemin absent. Ne remplace jamais un dossier existant.
# Arguments : repository_id, display_name, trusted_clone_url, resolved_target.
git_core_clone() {
    local repository_id="$1" display_name="$2" clone_url="$3" target="$4"
    git_core_reset_result

    if [ -e "$target" ]; then
        if git_core_is_repository "$target"; then
            git_core_result "success" "" "Dépôt déjà présent." "already_present"
        else
            git_core_result "error" "REPOSITORY_NOT_GIT" "Le chemin existe mais n'est pas un dépôt Git." ""
        fi
        return 0
    fi

    if ! git clone "$clone_url" "$target"; then
        git_core_result "error" "GIT_OPERATION_FAILED" "Échec du clonage de $display_name." ""
        return 0
    fi

    git_core_result "success" "" "Dépôt cloné." "cloned"
}

# Inspection en lecture seule. Les références distantes ne sont pas rafraîchies.
# Argument : chemin résolu par l'adaptateur.
git_core_inspect() {
    local target="$1" changes counts
    git_core_reset_result

    if ! git_core_is_repository "$target"; then
        git_core_result "error" "REPOSITORY_NOT_GIT" "Le chemin ne contient pas de dépôt Git." ""
        return 0
    fi

    GIT_CORE_BRANCH="$(git -C "$target" branch --show-current 2>/dev/null || true)"
    if [ -z "$GIT_CORE_BRANCH" ]; then
        GIT_CORE_BRANCH="HEAD détachée"
    fi
    GIT_CORE_HEAD="$(git -C "$target" rev-parse --short HEAD 2>/dev/null || true)"
    changes="$(git -C "$target" status --porcelain 2>/dev/null || true)"
    if [ -n "$changes" ]; then
        GIT_CORE_WORKTREE="dirty"
    else
        GIT_CORE_WORKTREE="clean"
    fi

    GIT_CORE_UPSTREAM="$(git -C "$target" rev-parse --abbrev-ref '@{upstream}' 2>/dev/null || true)"
    if [ -n "$GIT_CORE_UPSTREAM" ]; then
        counts="$(git -C "$target" rev-list --left-right --count 'HEAD...@{upstream}' 2>/dev/null || true)"
        if [ -n "$counts" ]; then
            GIT_CORE_AHEAD="$(printf '%s\n' "$counts" | awk '{print $1}')"
            GIT_CORE_BEHIND="$(printf '%s\n' "$counts" | awk '{print $2}')"
        fi
    fi

    if [ "$GIT_CORE_WORKTREE" = "dirty" ] || [ -z "$GIT_CORE_UPSTREAM" ]; then
        git_core_result "warning" "" "Inspection terminée avec avertissement." "inspected"
    else
        git_core_result "success" "" "Inspection terminée." "inspected"
    fi
}

# Synchronisation prudente : dépôt propre, amont configuré, fetch puis fast-forward.
# Argument : chemin résolu par l'adaptateur.
git_core_fast_forward() {
    local target="$1" changes upstream
    git_core_reset_result

    if ! git_core_is_repository "$target"; then
        git_core_result "error" "REPOSITORY_NOT_GIT" "Le chemin ne contient pas de dépôt Git." ""
        return 0
    fi

    changes="$(git -C "$target" status --porcelain 2>/dev/null || true)"
    if [ -n "$changes" ]; then
        git_core_result "skipped" "WORKTREE_DIRTY" "Modifications locales détectées ; dépôt préservé." "skipped_dirty"
        return 0
    fi

    upstream="$(git -C "$target" rev-parse --abbrev-ref '@{upstream}' 2>/dev/null || true)"
    if [ -z "$upstream" ]; then
        git_core_result "skipped" "UPSTREAM_NOT_CONFIGURED" "Aucune branche amont configurée." "skipped_no_upstream"
        return 0
    fi

    if ! git -C "$target" fetch --prune; then
        git_core_result "error" "REMOTE_UNAVAILABLE" "Échec de récupération des références distantes." ""
        return 0
    fi

    if git -C "$target" merge --ff-only '@{upstream}'; then
        git_core_result "success" "" "Dépôt synchronisé en avance rapide." "fast_forwarded"
    else
        git_core_result "warning" "FAST_FORWARD_REQUIRED" "Mise à jour impossible en avance rapide ; intervention manuelle nécessaire." "skipped_non_fast_forward"
    fi
}
