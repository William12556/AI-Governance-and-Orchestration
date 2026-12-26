#!/usr/bin/env bash
# release.sh — Create a versioned GitHub release with the ai/ framework tarball.
#
# Usage:
#   bin/release.sh <version>
#
# Example:
#   bin/release.sh v1.0.0
#   bin/release.sh v1.0.0-rc.1    release candidate, published as a pre-release
#                                 (governance P00.13; change-69f29917, FR-06)
#
# Prerequisites:
#   - gh (GitHub CLI) installed and authenticated
#   - Run from the repository root
#   - No uncommitted changes in the repository

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AI_SRC="${REPO_ROOT}/ai"

# --- Argument validation ---------------------------------------------------

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <version>" >&2
    echo "Example: $0 v1.0.0" >&2
    exit 1
fi

VERSION="$1"

# change-69f29917 (FR-06): a release candidate is a GitHub pre-release.
VERSION_FORM='^v[0-9]+\.[0-9]+\.[0-9]+(-rc\.[1-9][0-9]*)?$'
if [[ ! "${VERSION}" =~ ${VERSION_FORM} ]]; then
    echo "Error: version must be in format vX.Y.Z (e.g. v1.0.0) or vX.Y.Z-rc.N (e.g. v1.0.0-rc.1)" >&2
    exit 1
fi
PRERELEASE=()
[[ "${VERSION}" == *-rc.* ]] && PRERELEASE=(--prerelease)

# --- Dependency checks -----------------------------------------------------

if ! command -v gh >/dev/null 2>&1; then
    echo "Error: gh (GitHub CLI) is required" >&2
    echo "Install: brew install gh" >&2
    exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
    echo "Error: gh is not authenticated" >&2
    echo "Run: gh auth login" >&2
    exit 1
fi

# --- Repository state checks -----------------------------------------------

if [[ -n "$(git -C "${REPO_ROOT}" status --porcelain)" ]]; then
    echo "Error: uncommitted changes in repository" >&2
    echo "Commit or stash before releasing." >&2
    exit 1
fi

if git -C "${REPO_ROOT}" tag | grep -q "^${VERSION}$"; then
    echo "Error: tag ${VERSION} already exists" >&2
    exit 1
fi

# --- Archive ai/ -----------------------------------------------------------

ASSET="ai-framework-${VERSION}.tar.gz"
TMPWORK="$(mktemp -d)"
TARBALL="${TMPWORK}/${ASSET}"

echo "==> Archiving ai/ as ${ASSET}..."

# change-b82c3087: ai/chat/ (GUI profiles and sessions, design-7d400678 §9.1) is project-owned.
# change-9d647a8e (FR-05): ai/dashboard-alerts.md is no longer a project file.
# change-69f29917 (FR-04): ai/deprecated/ is the quarantine of propagation.
tar -cz \
    --exclude='ai/state' \
    --exclude='ai/logs' \
    --exclude='ai/config.yaml' \
    --exclude='ai/workspace' \
    --exclude='ai/chat' \
    --exclude='ai/deprecated' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='*.pyo' \
    --exclude='.DS_Store' \
    -C "${REPO_ROOT}" \
    -f "${TARBALL}" \
    ai/

echo "    Archive: $(du -sh "${TARBALL}" | cut -f1)"

# --- Tag and push ----------------------------------------------------------

echo "==> Creating tag ${VERSION}..."
git -C "${REPO_ROOT}" tag "${VERSION}"
git -C "${REPO_ROOT}" push origin "${VERSION}"

# --- Create GitHub release -------------------------------------------------

echo "==> Creating GitHub release ${VERSION}..."
gh release create "${VERSION}" \
    --title "${VERSION}" \
    --notes "ai/ framework release ${VERSION}" \
    ${PRERELEASE[@]+"${PRERELEASE[@]}"} \
    "${TARBALL}"

# --- Cleanup ---------------------------------------------------------------

rm -rf "${TMPWORK}"

echo ""
echo "Done. Release ${VERSION} published."
echo "    https://github.com/William12556/AI-Governance-and-Orchestration/releases/tag/${VERSION}"
