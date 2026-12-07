#!/usr/bin/env bash
# Tests contractuels de la première API interne Blobora Git Core.
# Compatibilité visée : Bash 3.2+ et Git local, sans accès réseau.
#
# Lancer depuis la racine du dépôt :
#   bash ./tests/test_git_core.sh

set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TEST_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/blobora-git-core.XXXXXX")" || exit 1
REMOTE_REPO="$TEST_ROOT/remote.git"
SEED_REPO="$TEST_ROOT/seed"
CLONE_REPO="$TEST_ROOT/clone"
NO_UPSTREAM_REPO="$TEST_ROOT/no-upstream"
NON_GIT_DIR="$TEST_ROOT/not-a-repository"
MISSING_REPO="$TEST_ROOT/missing"
PASS_COUNT=0
FAIL_COUNT=0

# Isoler la configuration Git : les tests ne modifient pas celle de l'utilisateur.
mkdir -p "$TEST_ROOT/home"
HOME="$TEST_ROOT/home"
export HOME
GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_NOSYSTEM
git config --global user.name "Blobora Git Core Tests"
git config --global user.email "git-core-tests@localhost"
git config --global init.defaultBranch main

cleanup() {
    rm -rf "$TEST_ROOT"
}
trap cleanup EXIT HUP INT TERM

. "$PROJECT_ROOT/lib/git_core.sh"

pass() {
    PASS_COUNT=$((PASS_COUNT + 1))
    printf '  [OK] %s\n' "$1"
}

fail() {
    FAIL_COUNT=$((FAIL_COUNT + 1))
    printf '  [ECHEC] %s\n' "$1"
}

assert_eq() {
    local label="$1" expected="$2" actual="$3"
    if [ "$expected" = "$actual" ]; then
        pass "$label"
    else
        fail "$label (attendu='$expected', obtenu='$actual')"
    fi
}

assert_file_exists() {
    local label="$1" path="$2"
    if [ -f "$path" ]; then
        pass "$label"
    else
        fail "$label (fichier absent : $path)"
    fi
}

assert_file_missing() {
    local label="$1" path="$2"
    if [ ! -e "$path" ]; then
        pass "$label"
    else
        fail "$label (chemin inattendu : $path)"
    fi
}

assert_file_contains() {
    local label="$1" path="$2" expected="$3"
    if [ -f "$path" ] && grep -F "$expected" "$path" >/dev/null 2>&1; then
        pass "$label"
    else
        fail "$label (contenu attendu absent : $expected)"
    fi
}

assert_git_ok() {
    local label="$1"
    shift
    if "$@" >/dev/null 2>&1; then
        pass "$label"
    else
        fail "$label"
    fi
}

printf '\nBLOBORA GIT CORE — TESTS CONTRACTUELS\n'
printf 'Bash : %s | Git : %s\n\n' "$BASH_VERSION" "$(git --version)"

if ! command -v git >/dev/null 2>&1; then
    printf '[ERREUR] Git est requis.\n'
    exit 2
fi

# Préparer un dépôt distant local reproductible.
if ! git init --bare "$REMOTE_REPO" >/dev/null 2>&1; then
    printf '[ERREUR] Impossible de créer le dépôt distant temporaire.\n'
    exit 2
fi
if ! git init "$SEED_REPO" >/dev/null 2>&1; then
    printf '[ERREUR] Impossible de créer le dépôt source temporaire.\n'
    exit 2
fi

(
    cd "$SEED_REPO" || exit 1
    git config user.name "Blobora Git Core Tests"
    git config user.email "git-core-tests@localhost"
    printf 'Initial\n' > README.md
    git add README.md
    git commit -m "Initial commit" >/dev/null
    git branch -M main
    git remote add origin "$REMOTE_REPO"
    git push -u origin main >/dev/null 2>&1
) || {
    printf '[ERREUR] Impossible de préparer le dépôt source.\n'
    exit 2
}
git --git-dir="$REMOTE_REPO" symbolic-ref HEAD refs/heads/main

# 1. Clonage vers une destination absente.
git_core_clone "test-repo" "Dépôt de test" "$REMOTE_REPO" "$CLONE_REPO"
assert_eq "Clone d'une destination absente" "cloned" "$GIT_CORE_ACTION"
assert_eq "Statut du clone" "success" "$GIT_CORE_STATUS"
assert_file_exists "Fichier initial présent après clone" "$CLONE_REPO/README.md"

# 2. Un dépôt déjà présent n'est pas recloné.
git_core_clone "test-repo" "Dépôt de test" "$REMOTE_REPO" "$CLONE_REPO"
assert_eq "Dépôt déjà présent ignoré" "already_present" "$GIT_CORE_ACTION"
assert_eq "Statut dépôt déjà présent" "success" "$GIT_CORE_STATUS"

# 3. Un dossier non Git existant est préservé.
mkdir -p "$NON_GIT_DIR"
printf 'Ne pas écraser\n' > "$NON_GIT_DIR/keep.txt"
git_core_clone "not-git" "Dossier non Git" "$REMOTE_REPO" "$NON_GIT_DIR"
assert_eq "Dossier non Git refusé" "REPOSITORY_NOT_GIT" "$GIT_CORE_ERROR_CODE"
assert_file_exists "Contenu du dossier non Git préservé" "$NON_GIT_DIR/keep.txt"

# 4. Inspection d'un dépôt propre avec branche amont.
git_core_inspect "$CLONE_REPO"
assert_eq "Inspection dépôt propre" "success" "$GIT_CORE_STATUS"
assert_eq "Branche locale détectée" "main" "$GIT_CORE_BRANCH"
assert_eq "Branche amont détectée" "origin/main" "$GIT_CORE_UPSTREAM"
assert_eq "Worktree propre détecté" "clean" "$GIT_CORE_WORKTREE"
assert_eq "Avance locale initiale" "0" "$GIT_CORE_AHEAD"
assert_eq "Retard initial" "0" "$GIT_CORE_BEHIND"

# 5. Un worktree sale est signalé et ne peut pas être mis à jour.
printf 'Modification locale\n' >> "$CLONE_REPO/README.md"
git_core_inspect "$CLONE_REPO"
assert_eq "Inspection dépôt sale" "warning" "$GIT_CORE_STATUS"
assert_eq "Worktree sale détecté" "dirty" "$GIT_CORE_WORKTREE"
git_core_fast_forward "$CLONE_REPO"
assert_eq "Mise à jour dépôt sale ignorée" "skipped" "$GIT_CORE_STATUS"
assert_eq "Code stable dépôt sale" "WORKTREE_DIRTY" "$GIT_CORE_ERROR_CODE"
assert_file_contains "Modification locale conservée" "$CLONE_REPO/README.md" "Modification locale"
git -C "$CLONE_REPO" checkout -- README.md

# 6. Une branche sans amont est signalée sans tentative de fetch.
git init "$NO_UPSTREAM_REPO" >/dev/null 2>&1
git -C "$NO_UPSTREAM_REPO" config user.name "Blobora Git Core Tests"
git -C "$NO_UPSTREAM_REPO" config user.email "git-core-tests@localhost"
printf 'Sans amont\n' > "$NO_UPSTREAM_REPO/file.txt"
git -C "$NO_UPSTREAM_REPO" add file.txt
git -C "$NO_UPSTREAM_REPO" commit -m "No upstream" >/dev/null
git_core_inspect "$NO_UPSTREAM_REPO"
assert_eq "Inspection sans branche amont" "warning" "$GIT_CORE_STATUS"
assert_eq "Amont absent" "" "$GIT_CORE_UPSTREAM"
git_core_fast_forward "$NO_UPSTREAM_REPO"
assert_eq "Mise à jour sans amont ignorée" "skipped" "$GIT_CORE_STATUS"
assert_eq "Code stable amont absent" "UPSTREAM_NOT_CONFIGURED" "$GIT_CORE_ERROR_CODE"

# 7. Un dépôt distant inaccessible produit une erreur normalisée.
git -C "$CLONE_REPO" remote set-url origin "$TEST_ROOT/remote-introuvable.git"
git_core_fast_forward "$CLONE_REPO"
assert_eq "Échec fetch distant normalisé" "error" "$GIT_CORE_STATUS"
assert_eq "Code distant inaccessible" "REMOTE_UNAVAILABLE" "$GIT_CORE_ERROR_CODE"
git -C "$CLONE_REPO" remote set-url origin "$REMOTE_REPO"

# 8. Une mise à jour fast-forward réelle est appliquée.
(
    cd "$SEED_REPO" || exit 1
    printf 'Mise à jour distante\n' > remote-update.txt
    git add remote-update.txt
    git commit -m "Remote update" >/dev/null
    git push origin main >/dev/null 2>&1
) || {
    printf '[ERREUR] Impossible de publier le commit distant de test.\n'
    exit 2
}
git_core_fast_forward "$CLONE_REPO"
assert_eq "Fast-forward accepté" "success" "$GIT_CORE_STATUS"
assert_eq "Action fast-forward" "fast_forwarded" "$GIT_CORE_ACTION"
assert_file_exists "Fichier distant récupéré" "$CLONE_REPO/remote-update.txt"

# 9. Une divergence n'entraîne ni merge automatique ni perte du commit local.
(
    cd "$CLONE_REPO" || exit 1
    printf 'Commit local divergent\n' > local-only.txt
    git add local-only.txt
    git commit -m "Local divergent" >/dev/null
) || {
    printf '[ERREUR] Impossible de créer le commit local divergent.\n'
    exit 2
}
(
    cd "$SEED_REPO" || exit 1
    printf 'Commit distant divergent\n' > remote-only.txt
    git add remote-only.txt
    git commit -m "Remote divergent" >/dev/null
    git push origin main >/dev/null 2>&1
) || {
    printf '[ERREUR] Impossible de créer le commit distant divergent.\n'
    exit 2
}
LOCAL_HEAD_BEFORE="$(git -C "$CLONE_REPO" rev-parse HEAD)"
git_core_fast_forward "$CLONE_REPO"
LOCAL_HEAD_AFTER="$(git -C "$CLONE_REPO" rev-parse HEAD)"
assert_eq "Divergence refusée avec avertissement" "warning" "$GIT_CORE_STATUS"
assert_eq "Code stable non-fast-forward" "FAST_FORWARD_REQUIRED" "$GIT_CORE_ERROR_CODE"
assert_eq "HEAD local inchangé après divergence" "$LOCAL_HEAD_BEFORE" "$LOCAL_HEAD_AFTER"
assert_file_exists "Commit local préservé" "$CLONE_REPO/local-only.txt"
assert_file_missing "Commit distant non fusionné automatiquement" "$CLONE_REPO/remote-only.txt"

# 10. Les chemins absents et non Git sont rejetés par les opérations de lecture/écriture.
git_core_inspect "$MISSING_REPO"
assert_eq "Inspection chemin absent" "error" "$GIT_CORE_STATUS"
assert_eq "Code dépôt absent/non Git" "REPOSITORY_NOT_GIT" "$GIT_CORE_ERROR_CODE"
git_core_fast_forward "$MISSING_REPO"
assert_eq "Mise à jour chemin absent refusée" "error" "$GIT_CORE_STATUS"

printf '\nRésultat : %s réussis, %s échecs\n' "$PASS_COUNT" "$FAIL_COUNT"
if [ "$FAIL_COUNT" -gt 0 ]; then
    exit 1
fi
printf 'Tous les tests Git Core sont passés.\n'
exit 0
