#!/usr/bin/env bash
# Tests simulés du diagnostic et de la maintenance Apple Container.
# Aucun moteur Apple Container réel ni téléchargement réseau n'est utilisé.

set -u

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TEST_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/blobora-apple-container.XXXXXX")" || exit 1
FAKE_BIN="$TEST_ROOT/bin"
CALL_LOG="$TEST_ROOT/calls.log"
UPDATE_SCRIPT="$TEST_ROOT/update-container.sh"
INPUT_FILE="$TEST_ROOT/input"
PASS_COUNT=0
FAIL_COUNT=0

mkdir -p "$FAKE_BIN"
: > "$CALL_LOG"

cleanup() {
    rm -rf "$TEST_ROOT"
}
trap cleanup EXIT HUP INT TERM

export CALL_LOG
export VERSION_FILE="$TEST_ROOT/version"
export RELEASE_TAG="1.10.0"
export RELEASE_FAIL=0
export RELEASE_PRERELEASE=false
export UPDATE_NO_CHANGE=0
export TEST_UNAME_S="Darwin"
export TEST_UNAME_M="arm64"
export TEST_MACOS_VERSION="26.1"
export CONTAINER_STATUS_FAIL="0"
export CONTAINER_PROBE_FAIL="0"
export CONTAINER_STOP_FAIL="0"
export CONTAINER_START_FAIL="0"
export UPDATE_SCRIPT_FAIL="0"
PATH="$FAKE_BIN:$PATH"
export PATH

cat > "$FAKE_BIN/uname" <<'STUB'
#!/bin/sh
case "$1" in
    -s) printf '%s\n' "$TEST_UNAME_S" ;;
    -m) printf '%s\n' "$TEST_UNAME_M" ;;
    *) printf '%s\n' "$TEST_UNAME_S" ;;
esac
STUB

cat > "$FAKE_BIN/sw_vers" <<'STUB'
#!/bin/sh
case "$1" in
    -productVersion) printf '%s\n' "$TEST_MACOS_VERSION" ;;
    *) printf 'ProductName: macOS\nProductVersion: %s\nBuildVersion: TESTBUILD\n' "$TEST_MACOS_VERSION" ;;
esac
STUB

cat > "$FAKE_BIN/container" <<'STUB'
#!/bin/sh
printf '%s\n' "$*" >> "$CALL_LOG"
case "$*" in
    --version) echo "container CLI version $(cat "$VERSION_FILE") (build: release, commit: test)" ;;
    "system version") echo "container test / apiserver test" ;;
    "system status")
        if [ "$CONTAINER_STATUS_FAIL" = "1" ]; then
            echo "service unavailable" >&2
            exit 1
        fi
        echo "service healthy"
        ;;
    "system stop")
        if [ "$CONTAINER_STOP_FAIL" = "1" ]; then
            echo "stop failed" >&2
            exit 7
        fi
        echo "stopped"
        ;;
    "system start")
        if [ "$CONTAINER_START_FAIL" = "1" ]; then
            echo "start failed" >&2
            exit 8
        fi
        echo "started"
        ;;
    run\ *)
        if [ "$CONTAINER_PROBE_FAIL" = "1" ]; then
            echo "probe failed" >&2
            exit 9
        fi
        echo "BLOBORA_APPLE_CONTAINER_OK"
        ;;
    *) echo "unexpected command: $*" >&2; exit 2 ;;
esac
STUB

cat > "$UPDATE_SCRIPT" <<'STUB'
#!/bin/sh
printf '%s\n' "update-script" >> "$CALL_LOG"
if [ "$UPDATE_SCRIPT_FAIL" = "1" ]; then
    echo "update failed" >&2
    exit 10
fi
[ "$UPDATE_NO_CHANGE" = 1 ] || printf "%s\n" "${RELEASE_TAG#v}" > "$VERSION_FILE"
echo "updated"
STUB
cat > "$FAKE_BIN/curl" <<'STUB'
#!/bin/sh
[ "$RELEASE_FAIL" = 0 ] || exit 22
printf '{"tag_name":"%s","draft":false,"prerelease":%s}\n' "$RELEASE_TAG" "$RELEASE_PRERELEASE"
STUB
chmod +x "$FAKE_BIN/curl" "$FAKE_BIN/uname" "$FAKE_BIN/sw_vers" "$FAKE_BIN/container" "$UPDATE_SCRIPT"

. "$PROJECT_ROOT/lib/apple_container.sh"

print_section() { printf '\n-- %s --\n' "$1"; }
print_ok() { printf '[OK] %s\n' "$1"; }
print_warn() { printf '[WARN] %s\n' "$1"; }
print_error() { printf '[ERROR] %s\n' "$1"; }
print_info() { printf '[INFO] %s\n' "$1"; }
log_message() { printf '%s\n' "$*" >> "$TEST_ROOT/manager.log"; }

pass() {
    PASS_COUNT=$((PASS_COUNT + 1))
    printf '  [OK] %s\n' "$1"
}
fail() {
    FAIL_COUNT=$((FAIL_COUNT + 1))
    printf '  [ECHEC] %s\n' "$1"
}
assert_eq() {
    if [ "$2" = "$3" ]; then pass "$1"; else fail "$1 (attendu=$2 obtenu=$3)"; fi
}
assert_contains() {
    if grep -F "$2" "$3" >/dev/null 2>&1; then pass "$1"; else fail "$1 (texte absent: $2)"; fi
}
reset_state() {
    : > "$CALL_LOG"
    CONTAINER_STATUS_FAIL=0
    CONTAINER_PROBE_FAIL=0
    CONTAINER_STOP_FAIL=0
    CONTAINER_START_FAIL=0
    UPDATE_SCRIPT_FAIL=0
    RELEASE_TAG=1.10.0
    RELEASE_FAIL=0
    RELEASE_PRERELEASE=false
    UPDATE_NO_CHANGE=0
    printf "1.9.0\n" > "$VERSION_FILE"
    APPLE_CONTAINER_UPDATE_SCRIPT="$UPDATE_SCRIPT"
}

printf '\nBLOBORA APPLE CONTAINER — TESTS SIMULÉS\n'

# 1. Système non macOS : aucune commande Apple Container n'est appelée.
reset_state
TEST_UNAME_S="Linux"
apple_container_diagnostics >/dev/null
assert_eq "Plateforme non macOS classée non applicable" "not_applicable" "$APPLE_CONTAINER_STATUS"
assert_eq "Aucune commande container hors macOS" "" "$(cat "$CALL_LOG")"

# 2. CLI absente.
TEST_UNAME_S="Darwin"
mv "$FAKE_BIN/container" "$FAKE_BIN/container.disabled"
apple_container_diagnostics >/dev/null
assert_eq "CLI absente détectée" "not_installed" "$APPLE_CONTAINER_STATUS"
mv "$FAKE_BIN/container.disabled" "$FAKE_BIN/container"

# 3. Compatibilité : Apple silicon + macOS 26.
reset_state
TEST_UNAME_M="arm64"
TEST_MACOS_VERSION="26.1"
printf 'n\n' > "$INPUT_FILE"
apple_container_diagnostics < "$INPUT_FILE" >/dev/null
assert_eq "Apple silicon / macOS 26 reconnu" "supported" "$APPLE_CONTAINER_COMPATIBILITY"
assert_eq "Test refusé classé non vérifié" "not_verified" "$APPLE_CONTAINER_STATUS"

# 4. Architecture Intel : jamais déclarée compatible.
reset_state
TEST_UNAME_M="x86_64"
printf 'n\n' > "$INPUT_FILE"
apple_container_diagnostics < "$INPUT_FILE" >/dev/null
assert_eq "Architecture Intel non prise en charge" "unsupported" "$APPLE_CONTAINER_COMPATIBILITY"

# 5. Ancienne version macOS : avertissement de compatibilité.
reset_state
TEST_UNAME_M="arm64"
TEST_MACOS_VERSION="15.7"
printf 'n\n' > "$INPUT_FILE"
apple_container_diagnostics < "$INPUT_FILE" >/dev/null
assert_eq "macOS antérieur à 26 classé limité" "limited" "$APPLE_CONTAINER_COMPATIBILITY"

# 6. Service indisponible.
reset_state
CONTAINER_STATUS_FAIL=1
apple_container_diagnostics >/dev/null
assert_eq "Service indisponible détecté" "unavailable" "$APPLE_CONTAINER_STATUS"

# 7. Test fonctionnel réussi.
reset_state
printf 'y\n' > "$INPUT_FILE"
apple_container_diagnostics < "$INPUT_FILE" >/dev/null
assert_eq "Test fonctionnel réussi" "operational" "$APPLE_CONTAINER_STATUS"
assert_contains "Test isolé avec suppression automatique" "run --rm" "$CALL_LOG"

# 8. Test fonctionnel échoué.
reset_state
CONTAINER_PROBE_FAIL=1
printf 'y\n' > "$INPUT_FILE"
apple_container_diagnostics < "$INPUT_FILE" >/dev/null
assert_eq "Échec du test fonctionnel détecté" "degraded" "$APPLE_CONTAINER_STATUS"

# 9. Script de mise à jour absent : aucune commande d’arrêt n’est exécutée.
reset_state
APPLE_CONTAINER_UPDATE_SCRIPT="$TEST_ROOT/absent.sh"
apple_container_update >/dev/null 2>&1
assert_eq "Script de mise à jour absent refusé sans arrêt" "--version" "$(cat "$CALL_LOG")"

# 10. Annulation utilisateur : aucune commande n'est exécutée.
reset_state
printf 'n\n' > "$INPUT_FILE"
apple_container_update < "$INPUT_FILE" >/dev/null
assert_eq "Annulation sans arrêt" "--version" "$(cat "$CALL_LOG")"

# 11. Échec de l'arrêt : le script de mise à jour n'est jamais lancé.
reset_state
CONTAINER_STOP_FAIL=1
printf 'y\n' > "$INPUT_FILE"
if apple_container_update < "$INPUT_FILE" >/dev/null 2>&1; then fail "Échec de stop propagé"; else pass "Échec de stop propagé"; fi
assert_contains "Commande stop appelée" "system stop" "$CALL_LOG"
if grep -F "update-script" "$CALL_LOG" >/dev/null 2>&1; then fail "Script non lancé après échec stop"; else pass "Script non lancé après échec stop"; fi

# 12. Échec de mise à jour : pas de redémarrage automatique.
reset_state
UPDATE_SCRIPT_FAIL=1
printf 'y\n' > "$INPUT_FILE"
if apple_container_update < "$INPUT_FILE" >/dev/null 2>&1; then fail "Échec de mise à jour propagé"; else pass "Échec de mise à jour propagé"; fi
if grep -F "system start" "$CALL_LOG" >/dev/null 2>&1; then fail "Pas de redémarrage après échec update"; else pass "Pas de redémarrage après échec update"; fi

# 13. Mise à jour réussie : ordre stop, script, start, status.
reset_state
printf 'y\n' > "$INPUT_FILE"
if apple_container_update < "$INPUT_FILE" >/dev/null 2>&1; then pass "Mise à jour complète"; else fail "Mise à jour complète"; fi
EXPECTED_ORDER="$(printf '%s\n' --version 'system stop' update-script 'system start' 'system status' 'system version' --version)"
assert_eq "Ordre strict des opérations de mise à jour" "$EXPECTED_ORDER" "$(cat "$CALL_LOG")"

# Vérification sans modification si version identique, supérieure ou inconnue.
for tag in 1.9.0 1.8.0; do
    reset_state
    RELEASE_TAG="$tag"
    apple_container_update </dev/null >/dev/null
    assert_eq "Aucun arrêt pour version $tag" "--version" "$(cat "$CALL_LOG")"
done
for failure in network prerelease invalid; do
    reset_state
    case "$failure" in
        network) RELEASE_FAIL=1 ;;
        prerelease) RELEASE_PRERELEASE=true ;;
        invalid) RELEASE_TAG="1.10.0-rc.1" ;;
    esac
    if apple_container_update </dev/null >/dev/null 2>&1; then fail "Refus $failure"; else pass "Refus $failure"; fi
    assert_eq "Aucun arrêt ($failure)" "--version" "$(cat "$CALL_LOG")"
done
reset_state
UPDATE_NO_CHANGE=1
printf 'y\n' > "$INPUT_FILE"
if apple_container_update < "$INPUT_FILE" >/dev/null 2>&1; then fail "Version inchangée refusée"; else pass "Version inchangée refusée"; fi

# 14. Collecte : seul le collecteur du Manager est invoqué.
WORKSPACE_DIR="$TEST_ROOT/workspace avec espaces"
LOG_DIR="$TEST_ROOT/logs"
cat > "$FAKE_BIN/python3" <<'STUB'
#!/bin/sh
printf '<%s>\n' "$@" >> "$CALL_LOG"
STUB
chmod +x "$FAKE_BIN/python3"
reset_state
printf '\n1\n' > "$INPUT_FILE"
apple_container_collect_storage < "$INPUT_FILE" >/dev/null
assert_contains "Collecteur Manager" "<$PROJECT_ROOT/tools/collect_storage.py>" "$CALL_LOG"
assert_contains "Chemin transmis en un argument" "<$WORKSPACE_DIR/Blobora-Portal>" "$CALL_LOG"
assert_contains "Instance par défaut" "<portail-test>" "$CALL_LOG"
reset_state
printf 'demo\n3\nn\n' > "$INPUT_FILE"
apple_container_collect_storage < "$INPUT_FILE" >/dev/null
assert_eq "Sonde native annulée sans effet" "" "$(cat "$CALL_LOG")"
reset_state
printf 'demo\n3\no\n' > "$INPUT_FILE"
apple_container_collect_storage < "$INPUT_FILE" >/dev/null
assert_contains "Sonde native sélectionnée" "<native-volume-probe>" "$CALL_LOG"
assert_contains "Confirmation transmise" "<--confirm-active>" "$CALL_LOG"

printf '\nRésultat : %s réussis, %s échecs\n' "$PASS_COUNT" "$FAIL_COUNT"
if [ "$FAIL_COUNT" -gt 0 ]; then exit 1; fi
printf 'Tous les tests Apple Container sont passés.\n'
exit 0
