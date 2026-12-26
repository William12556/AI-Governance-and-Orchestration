#!/usr/bin/env bash
# propagate.sh — Push ai/ to a downstream project ai/ directory.
#
# PREREQUISITE: The AI-Governance-and-Orchestration repository must be
# cloned locally. This script must be run from the repository root.
# Clone: https://github.com/William12556/AI-Governance-and-Orchestration
#
# Usage:
#   bin/propagate.sh [--yes] [--allow-major] <project-root>
#
#   --yes          apply without the interactive prompt (required when stdin
#                  is not a terminal; without it a non-TTY run fails loudly)
#   --allow-major  permit a run where source and target governance differ by
#                  a major version, or the target version is unknown
#                  (required with --yes in that case)
#
# Behaviour (governance P10.6; change-c5270084, change-b170cf6a iteration 2):
#   - Never deletes a file. rsync copies ai/ into <project-root>/ai/ without
#     --delete. Declared project paths (see Excludes) are never touched.
#   - Every other target entry absent from the source, or of a different type,
#     is moved to <project-root>/ai/deprecated/ before the copy
#     (change-69f29917, FR-01; formerly <project-root>/ai-local/). The script
#     writes nothing outside ai/.
#   - A target file at a framework path whose content was edited locally is
#     copied to ai/deprecated/ before the copy overwrites it.
#   - ai/deprecated/RELOCATED.md logs every move and copy, labelled 'retired
#     framework file' (safe to delete), 'project content' or 'local
#     modification'. Review ai/deprecated/ and delete what is not needed.
#   - ai/deprecated/.gitignore keeps the folder out of git without an entry in
#     the project's own .gitignore. It is created when missing; an existing one
#     is never changed (change-69f29917, FR-02).
#   - Moves an ai-local/ that an earlier version of this script created into
#     ai/deprecated/, once, with its log (change-69f29917, FR-03). An ai-local/
#     of another origin stays where it is.
#   - Refuses a target still in the pre-5bcd46ad layout (ai/ael/ or a file
#     at ai/governance.md); run bin/migrate-layout.sh first (change-5bcd46ad).
#   - Seeds ai/config.yaml, ai/context.md and ai/task.md when absent, from
#     ai/engine/config.template.yaml and ai/governance/<model>/seed/.
#   - Creates the ai/workspace/ folders listed in the model's manifest.yaml
#     when absent; existing paths are never changed (change-e58fd295). The
#     folders are listed in the preview and created after the confirmation,
#     also when no framework file differs (change-541f5c58).
#
# Exit codes: 0 done or up to date; 1 usage; 2 confirmation required;
#   3 refused before the copy (unsafe ai/deprecated/ or declared path, ai/ or
#   ai-local/ changed during the prompt or could not be snapshotted,
#   enumeration or relocation failed);
#   4 the copy failed after relocation.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname -- "$0")/.." && pwd)"
AI_SRC="${REPO_ROOT}/ai"
# Governance model installed in the target (proposal-5bcd46ad D-05: one per
# project). Model selection is Phase 2 work; the library holds one model.
MODEL="software-engineering"
GOV_SRC="${AI_SRC}/governance/${MODEL}"
SEED_SRC="${GOV_SRC}/seed"
CONFIG_SRC="${AI_SRC}/engine/config.template.yaml"

# --- Arguments ---------------------------------------------------------------

ASSUME_YES="false"
ALLOW_MAJOR="false"
POSITIONAL=()
for arg in "$@"; do
    case "${arg}" in
        --yes)         ASSUME_YES="true" ;;
        --allow-major) ALLOW_MAJOR="true" ;;
        -*)            echo "Error: unknown option ${arg}" >&2; exit 1 ;;
        *)             POSITIONAL+=("${arg}") ;;
    esac
done

if [[ ${#POSITIONAL[@]} -ne 1 ]]; then
    echo "Usage: $0 [--yes] [--allow-major] <project-root>" >&2
    exit 1
fi

PROJECT_ROOT="$(cd "${POSITIONAL[0]}" && pwd)"
PROJECT_AI="${PROJECT_ROOT}/ai"
# change-69f29917 (FR-01): the quarantine for relocated files is inside ai/;
# before, it was <project-root>/ai-local/.
LOCAL_DIR="ai/deprecated"
LOCAL_ROOT="${PROJECT_ROOT}/${LOCAL_DIR}"
LOG_NAME="RELOCATED.md"
OLD_DIR="ai-local"
OLD_ROOT="${PROJECT_ROOT}/${OLD_DIR}"

if [[ ! -d "${AI_SRC}" ]]; then
    echo "Error: ai/ not found at ${AI_SRC}" >&2
    exit 1
fi

if [[ ! -d "${PROJECT_AI}" ]]; then
    echo "Error: target ai/ directory not found at ${PROJECT_AI}" >&2
    exit 1
fi

if [[ -e "${PROJECT_AI}/ael" || -L "${PROJECT_AI}/ael" \
      || ( -e "${PROJECT_AI}/governance.md" && ! -d "${PROJECT_AI}/governance.md" ) ]]; then
    echo "Error: ${PROJECT_AI} uses the pre-5bcd46ad layout (ai/ael/, ai/governance.md)." >&2
    echo "Run bin/migrate-layout.sh ${PROJECT_ROOT} first. Nothing applied." >&2
    exit 3
fi

WORK="$(mktemp -d)"
trap 'rm -rf "${WORK}"' EXIT

# Display a path with control characters replaced (N-08).
disp() { printf '%s' "${1//[[:cntrl:]]/?}"; }

# --- Governance version ------------------------------------------------------
# Absent file or unparseable table -> "unknown", treated like a major change.

gov_version() {
    local v=""
    if [[ -f "$1" ]]; then
        v="$(grep -E '^\| *[0-9]+\.[0-9]+(\.[0-9]+)? *\|' "$1" 2>/dev/null | tail -1 \
            | sed -E 's/^\| *([0-9]+\.[0-9]+(\.[0-9]+)?).*/\1/' || true)"
    fi
    echo "${v:-unknown}"
}

# --- Workspace folders (change-e58fd295, FR-01-04) ---------------------------
# Prints the folders declared under workspace_folders: in a manifest, one per
# line. Reads a block list ('- name' lines) and a single-line flow list
# ('workspace_folders: [a, "b"]'); a flow list that does not close on the same
# line is not read (change-541f5c58; audit-14e05e35 L-10).
# change-f68d51c2 (audit-541f5c58 F-02): a block item at column 0 ('- name')
# does not end the block; a trailing carriage return is removed from each name.
workspace_folders_of() {
    awk '
        /^workspace_folders:[[:space:]]*\[.*\]/ {
            s = $0
            sub(/^workspace_folders:[[:space:]]*\[/, "", s)
            sub(/\].*$/, "", s)
            n = split(s, a, ",")
            for (i = 1; i <= n; i++) {
                x = a[i]
                sub(/\r$/, "", x)
                gsub(/^[[:space:]]+|[[:space:]]+$/, "", x)
                gsub(/["\047]/, "", x)
                if (x != "") print x
            }
            next
        }
        /^workspace_folders:/ { f = 1; next }
        f && /^[^[:space:]#-]/ { f = 0 }
        f && /^[[:space:]]*-[[:space:]]/ {
            sub(/\r$/, "")
            sub(/^[[:space:]]*-[[:space:]]*/, "")
            sub(/[[:space:]]*#.*$/, "")
            gsub(/["\047]/, "")
            print
        }
    ' "$1"
}

# Creates each ai/workspace/<folder> listed under workspace_folders: in the
# governance model manifest when absent. Existing paths are never changed; a
# non-directory in the way is reported and left alone.
create_workspace_folders() {
    local manifest="$1" workspace="$2" d
    [[ -f "${manifest}" ]] || { echo "workspace: no manifest at ${manifest}; folders not created"; return 0; }
    while IFS= read -r d; do
        [[ -z "${d}" || "${d}" == /* || "/${d}/" == */../* ]] && continue
        if [[ -e "${workspace}/${d}" || -L "${workspace}/${d}" ]]; then
            [[ -d "${workspace}/${d}" ]] || echo "workspace: ${d} exists and is not a directory; left unchanged"
            continue
        fi
        mkdir -p "${workspace}/${d}" && echo "workspace: created ${d}/"
    done < <(workspace_folders_of "${manifest}")
}

SRC_VER="$(gov_version "${GOV_SRC}/governance.md")"
DST_VER="$(gov_version "${PROJECT_AI}/governance/${MODEL}/governance.md")"
MAJOR_CHANGE="false"
if [[ "${SRC_VER}" == "unknown" || "${DST_VER}" == "unknown" \
      || "${SRC_VER%%.*}" != "${DST_VER%%.*}" ]]; then
    MAJOR_CHANGE="true"
fi

# --- Excludes ----------------------------------------------------------------
# Declared project paths (governance P10.6), anchored at ai/. No trailing
# slash, so a symlink at a declared path is protected too. A symlink at
# config.yaml, context.md or task.md with no regular file behind it is
# refused, because seeding would follow it.
# change-9d647a8e (FR-05): ai/dashboard-alerts.md is no longer declared. A
# downstream copy is relocated like any other file absent from the source
# (never deleted); a removed monitor module under ai/webui/src/ is recognised as
# a 'retired framework file' from framework history (Labels below).

EXCLUDES=(
    --exclude='/config.yaml'         # project-specific engine configuration; seeded when absent
    --exclude='/context.md'          # project conventions/stack; seeded when absent
    --exclude='/task.md'             # open-work register; seeded when absent
    --exclude='/workspace'           # project governance documents
    --exclude='/state'               # engine runtime state
    --exclude='/logs'                # engine run-log archive (log_archive_dir)
    --exclude='/approvals.yaml'      # operator approvals, committed by approve.py (change-ee5357ec)
    --exclude='/chat'                # GUI profiles and sessions (design-7d400678 §9.1) (change-b82c3087)
    --exclude='/deprecated'          # quarantine of relocated files (change-69f29917, FR-01)
    --exclude='.DS_Store'
    --exclude='__pycache__'
    --exclude='*.pyc'
    --exclude='*.pyo'
)

is_declared() {
    case "$1" in
        config.yaml|context.md|task.md|approvals.yaml) return 0 ;;
        workspace|workspace/*|state|state/*|logs|logs/*) return 0 ;;
        chat|chat/*) return 0 ;;  # GUI profiles and sessions (change-b82c3087)
        deprecated|deprecated/*) return 0 ;;  # quarantine (change-69f29917, FR-01)
    esac
    return 1
}

is_dropping() {
    case "$1" in
        .DS_Store|*/.DS_Store|__pycache__|__pycache__/*|*/__pycache__|*/__pycache__/*) return 0 ;;
        *.pyc|*.pyo) return 0 ;;
    esac
    return 1
}


# --- Exact names -------------------------------------------------------------
# A path exists in a tree only if every component matches a directory entry
# byte for byte, so case-insensitive file systems cannot equate Primer.md with
# primer.md (N-02).

exact_exists() {
    local dir="$1" rest="$2" part e found
    while :; do
        part="${rest%%/*}"
        found="false"
        for e in "${dir}"/* "${dir}"/.[!.]* "${dir}"/..?*; do
            [[ -e "${e}" || -L "${e}" ]] || continue
            if [[ "${e##*/}" == "${part}" ]]; then found="true"; break; fi
        done
        [[ "${found}" == "true" ]] || return 1
        dir="${dir}/${part}"
        [[ "${rest}" == */* ]] || return 0
        rest="${rest#*/}"
    done
}

same_type() {
    local s="${AI_SRC}/$1" t="${PROJECT_AI}/$1"
    exact_exists "${AI_SRC}" "$1" || return 1
    if [[ -L "${t}" ]]; then [[ -L "${s}" ]]; return; fi
    [[ -L "${s}" ]] && return 1
    [[ -f "${t}" && -f "${s}" ]]
}

# True if an ancestor of $1 is a non-directory in the source (type conflict).
ancestor_conflict() {
    local rel="$1" pre=""
    while [[ "${rel}" == */* ]]; do
        pre="${pre:+${pre}/}${rel%%/*}"
        rel="${rel#*/}"
        if exact_exists "${AI_SRC}" "${pre}" && [[ ! -d "${AI_SRC}/${pre}" || -L "${AI_SRC}/${pre}" ]]; then
            return 0
        fi
    done
    return 1
}

# --- Labels ------------------------------------------------------------------
# 'retired framework file': non-empty blob committed at the same path under
# ai/ (or historic framework/ai/, skel/ai/) in the history of the framework's
# checked-out HEAD only — not other branches, tags or stashes (N-06; A5).

# change-a4efecdd (FR-08): with the versions that the resolution of a merge
# created; -m where git does not know --diff-merges (before 2.31).

BLOBS="${WORK}/blobs"
DIFF_MERGES="--diff-merges=separate"
git -C "${REPO_ROOT}" log -1 "${DIFF_MERGES}" --format= HEAD > /dev/null 2>&1 || DIFF_MERGES="-m"
git -C "${REPO_ROOT}" log HEAD "${DIFF_MERGES}" --format= --raw --no-abbrev --no-renames \
    -- ai framework/ai skel/ai 2>/dev/null \
  | awk -F'\t' '{ split($1, m, " "); p = $2; sub(/^(framework|skel)\//, "", p); sub(/^ai\//, "", p);
                   if (m[4] !~ /^0+$/) print m[4] " " p }' \
  | sort -u > "${BLOBS}" || true
EMPTY_BLOB="e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
SHALLOW="$(git -C "${REPO_ROOT}" rev-parse --is-shallow-repository 2>/dev/null || echo false)"

is_framework_version() {
    local f="${PROJECT_AI}/$1" h
    [[ -f "${f}" && ! -L "${f}" ]] || return 1
    h="$(git hash-object --no-filters -- "${f}" 2>/dev/null || true)"
    [[ -n "${h}" && "${h}" != "${EMPTY_BLOB}" ]] && grep -Fxq -- "${h} $1" "${BLOBS}"
}

# --- Enumeration -------------------------------------------------------------
# find runs to a file and its exit status is checked; any enumeration error
# stops the run before any change (audit-b170cf6a A2). Declared directories
# are pruned, so their contents are never read; ./deprecated is the quarantine
# (change-69f29917, FR-01).

list0() {
    # $1 directory, $2 output file, $3 find type test ("! -type d" or "-type d")
    local err="${WORK}/find.err"
    if ! (cd "$1" && find . -mindepth 1 \( -path ./workspace -o -path ./state -o -path ./logs \
            -o -path ./deprecated \) -prune -o $3 -print0) > "$2" 2> "${err}"; then
        echo "Error: cannot list $(disp "$1"):" >&2
        sed 's/^/  /' "${err}" >&2
        echo "Fix permissions and re-run. Nothing applied." >&2
        exit 3
    fi
}

# --- Plan --------------------------------------------------------------------
# Writes NUL-delimited lists into directory $1:
#   cands    target entries to relocate (absent from source or other type)
#   backups  target files at framework paths edited locally (N-01)
#   updates  "add|update" <NUL> path, for the preview (N-03: computed here,
#            not parsed from rsync output)

plan() {
    local out="$1" p rel s t
    : > "${out}/cands"; : > "${out}/backups"; : > "${out}/updates"
    list0 "${PROJECT_AI}" "${out}/tgt.list" "! -type d"
    list0 "${AI_SRC}" "${out}/src.list" "! -type d"
    while IFS= read -r -d '' p; do
        rel="${p#./}"
        is_declared "${rel}" && continue
        if is_dropping "${rel}"; then
            ancestor_conflict "${rel}" || continue
            printf '%s\0' "${rel}" >> "${out}/cands"; continue
        fi
        if ! same_type "${rel}"; then
            printf '%s\0' "${rel}" >> "${out}/cands"; continue
        fi
        if [[ -f "${PROJECT_AI}/${rel}" && ! -L "${PROJECT_AI}/${rel}" ]] \
           && ! cmp -s -- "${AI_SRC}/${rel}" "${PROJECT_AI}/${rel}" \
           && ! is_framework_version "${rel}"; then
            printf '%s\0' "${rel}" >> "${out}/backups"
        fi
    done < "${out}/tgt.list"
    while IFS= read -r -d '' p; do
        rel="${p#./}"
        is_declared "${rel}" && continue
        is_dropping "${rel}" && continue
        s="${AI_SRC}/${rel}"; t="${PROJECT_AI}/${rel}"
        if ! exact_exists "${PROJECT_AI}" "${rel}" 2>/dev/null; then
            printf 'add\0%s\0' "${rel}" >> "${out}/updates"
        elif [[ -L "${s}" ]]; then
            [[ -L "${t}" && "$(readlink -- "${s}")" == "$(readlink -- "${t}")" ]] \
                || printf 'update\0%s\0' "${rel}" >> "${out}/updates"
        elif [[ ! -f "${t}" || -L "${t}" ]] || ! cmp -s -- "${s}" "${t}"; then
            printf 'update\0%s\0' "${rel}" >> "${out}/updates"
        fi
    done < "${out}/src.list"
}

# Snapshot of ai/ and ai-local/: every name, symlink target and regular-file
# checksum. Taken before plan and compared after the prompt, so any change
# there refuses the run (audit-b170cf6a A1, A3, A4, B2). The declared
# directories ai/workspace, ai/state and ai/logs are recorded by entry and
# type only and never read: the script never writes them (B5).
# A symlinked ai/ is recorded and followed, as every other step follows it
# (B1); a symlinked ai-local/ is recorded only.
# change-69f29917 (FR-01): ai/deprecated/ is recorded with the rest of ai/;
# ai-local/, the former quarantine, is recorded while it exists.
# Any failure returns non-zero; the caller exits 3 (B3).
SNAP_FILE="${WORK}/snapshot"
snapshot() {
    local d l x pw ps pl
    : > "${SNAP_FILE}" || return 1
    for d in "${PROJECT_AI}" "${OLD_ROOT}"; do
        printf '== %s\n' "${d}" >> "${SNAP_FILE}" || return 1
        if [[ -L "${d}" ]]; then
            l="$(readlink -- "${d}")" || return 1
            printf 'link %s\n' "${l}" >> "${SNAP_FILE}" || return 1
            [[ "${d}" == "${PROJECT_AI}" ]] || continue
        fi
        if [[ ! -d "${d}" ]]; then
            if [[ -e "${d}" ]]; then
                { printf 'file '; cksum < "${d}"; } >> "${SNAP_FILE}" || return 1
            else
                printf 'absent\n' >> "${SNAP_FILE}" || return 1
            fi
            continue
        fi
        # Prune paths apply to ai/ only; an empty -path pattern matches nothing.
        pw=""; ps=""; pl=""
        if [[ "${d}" == "${PROJECT_AI}" ]]; then
            pw="./workspace"; ps="./state"; pl="./logs"
            for x in workspace state logs; do
                if [[ -L "${d}/${x}" ]]; then
                    l="$(readlink -- "${d}/${x}")" || return 1
                    printf '%s link %s\n' "${x}" "${l}" >> "${SNAP_FILE}" || return 1
                elif [[ -d "${d}/${x}" ]]; then printf '%s dir\n' "${x}" >> "${SNAP_FILE}" || return 1
                elif [[ -e "${d}/${x}" ]]; then printf '%s other\n' "${x}" >> "${SNAP_FILE}" || return 1
                else printf '%s absent\n' "${x}" >> "${SNAP_FILE}" || return 1
                fi
            done
        fi
        ( cd "${d}" \
          && find . \( -path "${pw}" -o -path "${ps}" -o -path "${pl}" \) -prune -o -print0 | LC_ALL=C sort -z \
          && printf 'L\0' \
          && find . \( -path "${pw}" -o -path "${ps}" -o -path "${pl}" \) -prune -o -type l -print0 -exec readlink {} \; \
          && printf 'F\0' \
          && find . \( -path "${pw}" -o -path "${ps}" -o -path "${pl}" \) -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 cksum ) >> "${SNAP_FILE}" || return 1
    done
    cksum < "${SNAP_FILE}"
}
snapshot_failed() {
    echo "Error: cannot snapshot ai/ or ${OLD_DIR}/ for the prompt guard. Nothing applied; fix and re-run." >&2
    exit 3
}
count0() { tr -cd '\0' < "$1" | wc -c | tr -d ' '; }

# Interactive baseline before plan, so no edit can enter it after planning (B2).
INTERACTIVE="false"
if [[ "${ASSUME_YES}" != "true" && -t 0 ]]; then
    INTERACTIVE="true"
    SNAP_BEFORE="$(snapshot)" && [[ -n "${SNAP_BEFORE}" ]] || snapshot_failed
fi

mkdir -p "${WORK}/p1"
plan "${WORK}/p1"
CAND_COUNT="$(count0 "${WORK}/p1/cands")"
BACKUP_COUNT="$(count0 "${WORK}/p1/backups")"
UPDATE_COUNT="$(( $(count0 "${WORK}/p1/updates") / 2 ))"

# --- Destinations ------------------------------------------------------------
# Fixed before the first change. Never overwrite; reserve the log file name;
# suffix with timestamp and index until free (N-05). ai/deprecated/ and every
# existing component of a destination directory must be a real directory.
# change-69f29917 (FR-01): ai/deprecated itself is checked once, below, also
# when nothing is relocated.

STAMP="$(date +%Y%m%d-%H%M%S)"
PLAN_ERR=""
IDX=0

# change-69f29917 (FR-03): the former quarantine ai-local/ moves into
# ai/deprecated/. It is recognised by its log. OLD_MOVE is empty (no move),
# 'content' (a: its entries move into the unused ai/deprecated/) or 'folder'
# (b: it moves as a whole to ai/deprecated/${OLD_SUB}).
OLD_MOVE=""
OLD_SUB=""
OLD_NOTE=""
OLD_LIST="${WORK}/old.list"      # entries of ai-local/, NUL-terminated (a)
OLD_RENAMED=()                   # their new names, where the name is taken (a)

list_old() {
    # $1 directory, $2 output file, further arguments: find tests
    local dir="$1" out="$2"; shift 2
    if ! (cd "${dir}" && find . -mindepth 1 -maxdepth 1 "$@" -print0) > "${out}" 2> "${WORK}/find.err"; then
        echo "Error: cannot list $(disp "${dir}"):" >&2
        sed 's/^/  /' "${WORK}/find.err" >&2
        echo "Fix permissions and re-run. Nothing applied." >&2
        exit 3
    fi
}

if [[ -e "${OLD_ROOT}" || -L "${OLD_ROOT}" ]]; then
    first=""
    if [[ -d "${OLD_ROOT}" && ! -L "${OLD_ROOT}" \
          && -f "${OLD_ROOT}/${LOG_NAME}" && ! -L "${OLD_ROOT}/${LOG_NAME}" ]] \
       && exact_exists "${OLD_ROOT}" "${LOG_NAME}"; then
        { IFS= read -r first < "${OLD_ROOT}/${LOG_NAME}"; } 2>/dev/null || true
    fi
    if [[ "${first}" == "# Relocated from ai/" ]]; then
        OLD_MOVE="content"
        list_old "${OLD_ROOT}" "${OLD_LIST}"
        if [[ -d "${LOCAL_ROOT}" && ! -L "${LOCAL_ROOT}" ]]; then
            list_old "${LOCAL_ROOT}" "${WORK}/used.list" ! -name .gitignore ! -name .DS_Store
            [[ -s "${WORK}/used.list" ]] && OLD_MOVE="folder"
        fi
    else
        OLD_NOTE="note: ${OLD_DIR}/ was not created by propagation; left in place"
    fi
fi
if [[ "${OLD_MOVE}" == "folder" ]]; then
    # Free in ai/ too, so that no relocation of this run gets a path below it.
    OLD_SUB="${OLD_DIR}-${STAMP}"; n=0
    while [[ -e "${LOCAL_ROOT}/${OLD_SUB}" || -L "${LOCAL_ROOT}/${OLD_SUB}" \
             || -e "${PROJECT_AI}/${OLD_SUB}" || -L "${PROJECT_AI}/${OLD_SUB}" ]]; do
        n=$((n + 1)); OLD_SUB="${OLD_DIR}-${STAMP}-${n}"
    done
fi

# True if $1, relative to ai/deprecated/, exists there now or after the move.
is_taken() {
    local x
    [[ -e "${LOCAL_ROOT}/$1" || -L "${LOCAL_ROOT}/$1" ]] && return 0
    if [[ "${OLD_MOVE}" == "content" ]]; then
        [[ -e "${OLD_ROOT}/$1" || -L "${OLD_ROOT}/$1" ]] && return 0
        for x in ${OLD_RENAMED[@]+"${OLD_RENAMED[@]}"}; do
            [[ "$1" == "${x}" ]] && return 0
        done
    fi
    return 1
}

# change-69f29917 (FR-02): names directly in ai/deprecated/ that belong to the
# quarantine itself, in every letter case; no relocated file gets one.
is_reserved() {
    case "$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')" in
        relocated.md|.gitignore) return 0 ;;
    esac
    return 1
}

# change-69f29917 (FR-03): $2 is ai/deprecated/, or ai-local/ whose content will
# be there after the move.
check_dir_chain() {
    local cur="$2" part rest="$1"
    is_reserved "${rest%%/*}" && return 1
    while [[ -n "${rest}" && "${rest}" != "." ]]; do
        part="${rest%%/*}"
        if [[ "${rest}" == */* ]]; then rest="${rest#*/}"; else rest=""; fi
        cur="${cur}/${part}"
        if [[ -L "${cur}" || ( -e "${cur}" && ! -d "${cur}" ) ]]; then return 1; fi
    done
    return 0
}

dest_for() {
    local rel="$1" dst="$1" n=0
    IDX=$((IDX + 1))
    while is_reserved "${dst}" || is_taken "${dst}"; do
        n=$((n + 1))
        dst="${rel}.relocated-${STAMP}-${IDX}-${n}"
    done
    printf '%s' "${dst}"
}

# change-69f29917 (FR-03): new names for the entries of ai-local/ that meet one in
# ai/deprecated/. The rule .gitignore is there before the move in any case.
new_name() {
    local rel="$1" dst="$1" n=0
    while [[ "$(printf '%s' "${dst}" | tr '[:upper:]' '[:lower:]')" == ".gitignore" \
             || -e "${LOCAL_ROOT}/${dst}" || -L "${LOCAL_ROOT}/${dst}" \
             || ( "${dst}" != "${rel}" && ( -e "${OLD_ROOT}/${dst}" || -L "${OLD_ROOT}/${dst}" ) ) ]]; do
        n=$((n + 1)); dst="${rel}.relocated-${STAMP}-${n}"
    done
    NEW_NAME="${dst}"
}
OLD_RECS="${WORK}/old.recs"      # name in ai-local/, name in ai/deprecated/; the log is last
: > "${OLD_RECS}"
if [[ "${OLD_MOVE}" == "content" ]]; then
    while IFS= read -r -d '' p; do
        rel="${p#./}"
        [[ "${rel}" == "${LOG_NAME}" ]] && continue
        new_name "${rel}"
        [[ "${NEW_NAME}" == "${rel}" ]] || OLD_RENAMED+=("${NEW_NAME}")
        printf '%s\0%s\0' "${rel}" "${NEW_NAME}" >> "${OLD_RECS}"
    done < "${OLD_LIST}"
    printf '%s\0%s\0' "${LOG_NAME}" "${LOG_NAME}" >> "${OLD_RECS}"
fi

IN_GIT="false"
git -C "${PROJECT_ROOT}" rev-parse --is-inside-work-tree >/dev/null 2>&1 && IN_GIT="true"

# Record format: kind, rel, dst, label, ignored, note (all NUL-terminated).
RECS="${WORK}/recs"
: > "${RECS}"
add_rec() {
    local kind="$1" rel="$2" lab="$3" dst ign="false" note="" d lc
    dst="$(dest_for "${rel}")"
    d="$(dirname -- "${dst}")"
    if ! check_dir_chain "${d}" "${LOCAL_ROOT}" \
       || { [[ "${OLD_MOVE}" == "content" ]] && ! check_dir_chain "${d}" "${OLD_ROOT}"; }; then
        PLAN_ERR+="  $(disp "${LOCAL_DIR}/${dst}"): a path component is a file or symlink"$'\n'
    fi
    lc="$(printf '%s' "${rel}" | tr '[:upper:]' '[:lower:]')"
    if is_declared "${lc}"; then
        PLAN_ERR+="  ai/$(disp "${rel}"): differs from a declared path only by letter case; rename manually"$'\n'
    fi
    if [[ "${IN_GIT}" == "true" ]] && git -C "${PROJECT_ROOT}" check-ignore -q -- "ai/${rel}" 2>/dev/null; then
        ign="true"
    fi
    if [[ -L "${PROJECT_AI}/${rel}" && "$(readlink -- "${PROJECT_AI}/${rel}")" != /* ]]; then
        note="relative symlink; target may resolve differently"
    fi
    printf '%s\0%s\0%s\0%s\0%s\0%s\0' "${kind}" "${rel}" "${dst}" "${lab}" "${ign}" "${note}" >> "${RECS}"
}

while IFS= read -r -d '' rel; do
    if is_framework_version "${rel}"; then add_rec move "${rel}" "retired framework file"
    else add_rec move "${rel}" "project content"; fi
done < "${WORK}/p1/cands"
while IFS= read -r -d '' rel; do
    add_rec copy "${rel}" "local modification"
done < "${WORK}/p1/backups"

LOG="${LOCAL_ROOT}/${LOG_NAME}"
for f in config.yaml context.md task.md; do
    # A symlink to an existing regular file is preserved; any other symlink
    # would be followed by seeding (audit-b170cf6a A6, B4).
    if [[ -L "${PROJECT_AI}/${f}" && ! -f "${PROJECT_AI}/${f}" ]]; then
        PLAN_ERR+="  ai/${f}: is a symlink with no regular file behind it; seeding would follow it; resolve manually"$'\n'
    fi
done
# change-69f29917 (FR-01): refusals for the quarantine. The second one is met on
# a case-insensitive file system only; elsewhere ai/Deprecated/ is another folder.
if [[ -L "${LOCAL_ROOT}" || ( -e "${LOCAL_ROOT}" && ! -d "${LOCAL_ROOT}" ) ]]; then
    PLAN_ERR+="  ${LOCAL_DIR}: is a symlink or not a folder; resolve manually"$'\n'
elif [[ -e "${LOCAL_ROOT}" ]] && ! exact_exists "${PROJECT_AI}" "${LOCAL_DIR#ai/}"; then
    PLAN_ERR+="  ${LOCAL_DIR}: exists in another letter case; rename manually"$'\n'
elif [[ -e "${LOG}" || -L "${LOG}" ]] && [[ ! -f "${LOG}" || -L "${LOG}" ]]; then
    PLAN_ERR+="  ${LOCAL_DIR}/${LOG_NAME}: exists but is not a regular file"$'\n'
fi

# --- Preview -----------------------------------------------------------------

NEEDS_SEED_CONFIG="false";  [[ -f "${PROJECT_AI}/config.yaml" ]] || NEEDS_SEED_CONFIG="true"
NEEDS_SEED_CONTEXT="false"; [[ -f "${PROJECT_AI}/context.md" ]] || NEEDS_SEED_CONTEXT="true"
NEEDS_SEED_TASK="false";    [[ -f "${PROJECT_AI}/task.md" ]]    || NEEDS_SEED_TASK="true"

# change-541f5c58 (audit-14e05e35 L-10): workspace folders that the run would
# create, read from the source manifest (the one the copy installs). They are
# shown in the preview and created only after the plan-error check and the
# confirmation, like every other write.
MISSING_WS=()
if [[ -f "${GOV_SRC}/manifest.yaml" ]]; then
    while IFS= read -r d; do
        [[ -z "${d}" || "${d}" == /* || "/${d}/" == */../* ]] && continue
        [[ -e "${PROJECT_AI}/workspace/${d}" || -L "${PROJECT_AI}/workspace/${d}" ]] || MISSING_WS+=("${d}")
    done < <(workspace_folders_of "${GOV_SRC}/manifest.yaml")
fi

echo "=== Preview: ai -> ${PROJECT_AI} ==="
echo ""
[[ -n "${OLD_NOTE}" ]] && echo "${OLD_NOTE}"

if [[ -z "${OLD_MOVE}" && "${UPDATE_COUNT}" -eq 0 && "${CAND_COUNT}" -eq 0 && "${BACKUP_COUNT}" -eq 0 \
      && "${NEEDS_SEED_CONFIG}" == "false" && "${NEEDS_SEED_CONTEXT}" == "false" \
      && "${NEEDS_SEED_TASK}" == "false" && ${#MISSING_WS[@]} -eq 0 ]]; then
    echo "Target is up to date. No changes to apply."
    exit 0
fi

while IFS= read -r -d '' kind && IFS= read -r -d '' rel; do
    printf '%-12s %s\n' "${kind}" "$(disp "${rel}")"
done < "${WORK}/p1/updates"
[[ "${UPDATE_COUNT}" -eq 0 ]] && echo "(no framework files differ)"

# change-69f29917 (FR-03): the move of ai-local/ and what it means for git.
if [[ -n "${OLD_MOVE}" ]]; then
    echo "move         ${OLD_DIR}/ -> ${LOCAL_DIR}/ (quarantine folder)"
    [[ "${OLD_MOVE}" == "folder" ]] \
        && echo "note: ${LOCAL_DIR}/ is in use; ${OLD_DIR}/ becomes ${LOCAL_DIR}/${OLD_SUB}/"
    if [[ "${IN_GIT}" == "true" ]]; then
        git -C "${PROJECT_ROOT}" ls-files -z -- "${OLD_DIR}" > "${WORK}/tracked" 2>/dev/null || true
        n="$(count0 "${WORK}/tracked")"
        [[ "${n}" -gt 0 ]] && echo "note: git tracks ${n} file(s) in ${OLD_DIR}/; they stay on disk, and your next commit removes them from the repository"
    fi
    if [[ -f "${PROJECT_ROOT}/.gitignore" ]] \
       && grep -Eq '^(\*\*)?/?ai-local(/\**)?[[:space:]]*$' "${PROJECT_ROOT}/.gitignore" 2>/dev/null; then
        echo "note: the entry ${OLD_DIR}/ in .gitignore is no longer needed"
    fi
fi

RELOC_GITIGNORE="false"
while IFS= read -r -d '' kind && IFS= read -r -d '' rel && IFS= read -r -d '' dst \
      && IFS= read -r -d '' lab && IFS= read -r -d '' ign && IFS= read -r -d '' note; do
    if [[ "${kind}" == "move" ]]; then
        echo "relocate     $(disp "${rel}") -> ${LOCAL_DIR}/$(disp "${dst}") (${lab})"
        [[ "${rel##*/}" == ".gitignore" ]] && RELOC_GITIGNORE="true"
    else
        echo "backup       $(disp "${rel}") -> ${LOCAL_DIR}/$(disp "${dst}") (${lab}; then overwritten)"
    fi
done < "${RECS}"
[[ "${NEEDS_SEED_CONFIG}" == "true" ]] && echo "seed         config.yaml (absent in target)"
[[ "${NEEDS_SEED_CONTEXT}" == "true" ]] && echo "seed         context.md (absent in target)"
[[ "${NEEDS_SEED_TASK}" == "true" ]] && echo "seed         task.md (absent in target)"
if [[ ${#MISSING_WS[@]} -gt 0 ]]; then
    for d in "${MISSING_WS[@]}"; do
        echo "create       workspace/$(disp "${d}")/"
    done
fi

echo ""
echo "governance: source ${SRC_VER}, target ${DST_VER}"
if [[ "${MAJOR_CHANGE}" == "true" ]]; then
    echo "WARNING: major or unknown governance version change (${DST_VER} -> ${SRC_VER})."
    echo "         Renamed or retired files will be relocated to ${LOCAL_DIR}/."
fi
if [[ "${RELOC_GITIGNORE}" == "true" ]]; then
    echo "WARNING: a .gitignore under ai/ will be relocated; files it ignored may become committable."
fi
[[ "${SHALLOW}" == "true" ]] && echo "NOTE: framework clone is shallow; 'retired framework file' labels may be missing."

if [[ -n "${PLAN_ERR}" ]]; then
    echo "" >&2
    echo "Error: cannot proceed safely:" >&2
    printf '%s' "${PLAN_ERR}" >&2
    echo "Resolve these paths and re-run. Nothing applied." >&2
    exit 3
fi
echo ""

# --- Confirmation ------------------------------------------------------------

if [[ "${ASSUME_YES}" == "true" ]]; then
    if [[ "${MAJOR_CHANGE}" == "true" && "${ALLOW_MAJOR}" != "true" ]]; then
        echo "Error: major or unknown version change requires --allow-major with --yes. Nothing applied." >&2
        exit 2
    fi
    echo "--yes: applying without prompt."
elif [[ "${INTERACTIVE}" != "true" ]]; then
    echo "Error: stdin is not a terminal; re-run with --yes to apply. Nothing applied." >&2
    exit 2
else
    read -r -p "Apply changes? [y/N] " CONFIRM
    if [[ "${CONFIRM}" != "y" && "${CONFIRM}" != "Y" ]]; then
        echo "Aborted."
        exit 0
    fi
    # Nothing under ai/ (with ai/deprecated/) or ai-local/ may change between the baseline and here.
    SNAP_AFTER="$(snapshot)" && [[ -n "${SNAP_AFTER}" ]] || snapshot_failed
    if [[ "${SNAP_AFTER}" != "${SNAP_BEFORE}" ]]; then
        echo "Error: ai/ or ${OLD_DIR}/ changed while the prompt was open. Nothing applied; re-run." >&2
        exit 3
    fi
fi

# --- Quarantine folder (change-69f29917, FR-02) --------------------------------
# The rule for git comes before the first file. A run that relocates nothing
# does not create the folder, but adds a missing rule to an existing one.

make_quarantine() {
    local rule="${LOCAL_ROOT}/.gitignore"
    mkdir -p -- "${LOCAL_ROOT}" || return 1
    [[ -e "${rule}" || -L "${rule}" ]] && return 0
    printf '%s\n' "# Relocated by AI-G&O propagation; review, then delete. Nothing here is committed (governance P10.6)." \
        '*' > "${rule}"
}

if [[ "${CAND_COUNT}" -gt 0 || "${BACKUP_COUNT}" -gt 0 || -n "${OLD_MOVE}" || -d "${LOCAL_ROOT}" ]]; then
    make_quarantine || { echo "Error: cannot create ${LOCAL_DIR}/ or its .gitignore. Nothing applied." >&2; exit 3; }
fi

# Creates ai/deprecated/RELOCATED.md when it is missing.
make_log() {
    [[ -f "${LOG}" ]] && return 0
    {
        echo "# Relocated from ai/"
        echo ""
        echo "Files moved or copied from their place in ai/ to ai/deprecated/ by AI-G&O"
        echo "bin/propagate.sh and bin/migrate-layout.sh (governance P10.6)."
        echo "'retired framework file': content matches framework history at that path; safe to delete."
        echo "'project content': review, then keep elsewhere or delete."
        echo "'local modification': an edited framework file, saved before propagation overwrote it."
        echo "'retired framework path (contents not verified)': moved by the layout migration; review before deleting."
        echo "'quarantine folder': the former ai-local/, moved here."
        echo ""
        echo "| Date | From | To | Label | Note |"
        echo "|---|---|---|---|---|"
    } > "${LOG}"
}

# --- Move ai-local/ (change-69f29917, FR-03) -----------------------------------
# Before the relocations. (a) moves the log last: after a failure ai-local/ is
# still recognised, and the next run moves the rest as (b). One row is logged.

old_failed() {
    { make_log && echo "| $(date +%Y-%m-%d) | ${OLD_DIR} | — | FAILED | the move of the quarantine folder did not complete |" >> "${LOG}"; } 2>/dev/null || true
    echo "Error: could not move ${OLD_DIR}/ to ${LOCAL_DIR}/ completely ($(disp "$1")). Nothing is lost: the rest is in ${OLD_DIR}/. Copy not applied; see ${LOCAL_DIR}/${LOG_NAME}." >&2
    exit 3
}
# mv -n would move into a folder at the destination, so that is tested before.
move_old() {
    [[ -e "$2" || -L "$2" ]] && return 1
    mv -n -- "$1" "$2" || return 1
    [[ ! -e "$1" && ! -L "$1" ]]
}

if [[ "${OLD_MOVE}" == "content" ]]; then
    while IFS= read -r -d '' rel && IFS= read -r -d '' dst; do
        if [[ "${rel}" == "${LOG_NAME}" ]]; then
            list_old "${OLD_ROOT}" "${OLD_LIST}" ! -name "${LOG_NAME}"
            [[ -s "${OLD_LIST}" ]] && old_failed "new files in ${OLD_DIR}/"
        fi
        move_old "${OLD_ROOT}/${rel}" "${LOCAL_ROOT}/${dst}" || old_failed "${rel}"
        [[ "${rel}" == "${dst}" ]] || echo "renamed      ${OLD_DIR}/$(disp "${rel}") -> ${LOCAL_DIR}/$(disp "${dst}")"
    done < "${OLD_RECS}"
    # A last line without a line end does not take up the row.
    [[ -n "$(tail -c 1 "${LOG}")" ]] && echo "" >> "${LOG}"
    echo "| $(date +%Y-%m-%d) | ${OLD_DIR} | ${LOCAL_DIR} | quarantine folder | rows before this one name the former folder |" >> "${LOG}" \
        || old_failed "${LOG_NAME}"
    rmdir -- "${OLD_ROOT}" || old_failed "the empty folder"
    echo "moved        ${OLD_DIR}/ -> ${LOCAL_DIR}/"
elif [[ "${OLD_MOVE}" == "folder" ]]; then
    make_log || old_failed "${LOG_NAME}"
    echo "| $(date +%Y-%m-%d) | ${OLD_DIR} | ${LOCAL_DIR}/${OLD_SUB} | quarantine folder |  |" >> "${LOG}" || old_failed "${LOG_NAME}"
    move_old "${OLD_ROOT}" "${LOCAL_ROOT}/${OLD_SUB}" || old_failed "the folder"
    echo "moved        ${OLD_DIR}/ -> ${LOCAL_DIR}/${OLD_SUB}/"
fi

# --- Relocate and back up ----------------------------------------------------
# Before the copy. Each row is logged before its action; a failed action is
# logged as such and stops the run before the copy (exit 3).

if [[ "${CAND_COUNT}" -gt 0 || "${BACKUP_COUNT}" -gt 0 ]]; then
    make_log
    row() { local r="${1//|/\\|}"; r="${r//[[:cntrl:]]/?}"; printf '%s' "${r}"; }
    while IFS= read -r -d '' kind && IFS= read -r -d '' rel && IFS= read -r -d '' dst \
          && IFS= read -r -d '' lab && IFS= read -r -d '' ign && IFS= read -r -d '' note; do
        [[ "${ign}" == "true" ]] && note="${note:+${note}; }was gitignored in ai/"
        echo "| $(date +%Y-%m-%d) | ai/$(row "${rel}") | ${LOCAL_DIR}/$(row "${dst}") | ${lab} | ${note} |" >> "${LOG}"
        ok="true"
        mkdir -p -- "$(dirname -- "${LOCAL_ROOT}/${dst}")" || ok="false"
        if [[ "${ok}" == "true" ]]; then
            if [[ "${kind}" == "move" ]]; then
                mv -n -- "${PROJECT_AI}/${rel}" "${LOCAL_ROOT}/${dst}" || ok="false"
                [[ -e "${PROJECT_AI}/${rel}" || -L "${PROJECT_AI}/${rel}" ]] && ok="false"
            else
                # No-clobber: copy to a fresh temporary name, then mv -n
                # (audit-b170cf6a A3). A file or symlink at the destination
                # makes mv -n decline, which is detected below.
                tmp="$(mktemp "$(dirname -- "${LOCAL_ROOT}/${dst}")/.propagate-tmp.XXXXXX")" || ok="false"
                if [[ "${ok}" == "true" ]]; then
                    cp -p -- "${PROJECT_AI}/${rel}" "${tmp}" || ok="false"
                    [[ "${ok}" == "true" ]] && { mv -n -- "${tmp}" "${LOCAL_ROOT}/${dst}" || ok="false"; }
                    [[ -e "${tmp}" ]] && ok="false"
                    [[ -L "${LOCAL_ROOT}/${dst}" ]] && ok="false"
                    [[ "${ok}" == "true" ]] && { cmp -s -- "${PROJECT_AI}/${rel}" "${LOCAL_ROOT}/${dst}" || ok="false"; }
                fi
            fi
        fi
        if [[ "${ok}" != "true" ]]; then
            echo "| $(date +%Y-%m-%d) | ai/$(row "${rel}") | — | FAILED | action above did not complete |" >> "${LOG}"
            echo "Error: could not ${kind} ai/$(disp "${rel}"). Copy not applied; see ${LOCAL_DIR}/${LOG_NAME}." >&2
            exit 3
        fi
        if [[ "${kind}" == "move" ]]; then
            echo "relocated    ai/$(disp "${rel}") -> ${LOCAL_DIR}/$(disp "${dst}")"
        else
            echo "backed up    ai/$(disp "${rel}") -> ${LOCAL_DIR}/$(disp "${dst}")"
        fi
    done < "${RECS}"
    # Gitignore coverage, checked after all moves against the pre-move record.
    while IFS= read -r -d '' kind && IFS= read -r -d '' rel && IFS= read -r -d '' dst \
          && IFS= read -r -d '' lab && IFS= read -r -d '' ign && IFS= read -r -d '' note; do
        if [[ "${ign}" == "true" ]] && ! git -C "${PROJECT_ROOT}" check-ignore -q -- "${LOCAL_DIR}/${dst}" 2>/dev/null; then
            echo "WARNING: ${LOCAL_DIR}/$(disp "${dst}") was gitignored in ai/ and is not ignored now. Check before committing."
        fi
    done < "${RECS}"
    # Remove only empty directories at or below a path where the source has a file;
    # never inside ai/deprecated/ (change-69f29917, FR-01).
    while IFS= read -r -d '' d; do
        rel="${d#./}"
        if ancestor_conflict "${rel}" \
           || { exact_exists "${AI_SRC}" "${rel}" && [[ ! -d "${AI_SRC}/${rel}" ]]; }; then
            rmdir -- "${PROJECT_AI}/${rel}" 2>/dev/null || true
        fi
    done < <(cd "${PROJECT_AI}" && find . -mindepth 1 \( -path ./workspace -o -path ./state -o -path ./logs \
                 -o -path ./deprecated \) -prune -o -type d -empty -print0 | LC_ALL=C sort -rz)
    echo ""
fi

# change-69f29917 (FR-02): an own .gitignore in ai/deprecated/ may let git see the
# folder. That file itself is not reported.
if [[ "${IN_GIT}" == "true" && -d "${LOCAL_ROOT}" ]] \
   && [[ -n "$(git -C "${LOCAL_ROOT}" ls-files --others --exclude-standard -- . ':!.gitignore' 2>/dev/null || true)" ]]; then
    echo "WARNING: ${LOCAL_DIR}/ is not ignored now. Check before committing."
fi

# --- Propagate ---------------------------------------------------------------
# No --delete: rsync only adds and updates framework files.

if ! rsync -a -v "${EXCLUDES[@]}" "${AI_SRC}/" "${PROJECT_AI}/"; then
    echo "Error: rsync copy failed. Relocations are complete and logged in ${LOCAL_DIR}/${LOG_NAME}; re-run after resolving." >&2
    exit 4
fi

# --- Seed project-specific files ---------------------------------------------

if [[ "${NEEDS_SEED_CONFIG}" == "true" ]] && [[ -e "${PROJECT_AI}/config.yaml" || -L "${PROJECT_AI}/config.yaml" ]]; then
    echo ""
    echo "config.yaml: appeared during the run; not seeded, existing file preserved."
elif [[ "${NEEDS_SEED_CONFIG}" == "true" ]]; then
    cp "${CONFIG_SRC}" "${PROJECT_AI}/config.yaml"
    echo ""
    echo "config.yaml: template seeded (new project). Review it before the first engine run."
else
    echo ""
    echo "config.yaml: existing project copy preserved."
fi

if [[ "${NEEDS_SEED_CONTEXT}" == "true" ]] && [[ -e "${PROJECT_AI}/context.md" || -L "${PROJECT_AI}/context.md" ]]; then
    echo ""
    echo "context.md: appeared during the run; not seeded, existing file preserved."
elif [[ "${NEEDS_SEED_CONTEXT}" == "true" ]]; then
    cp "${SEED_SRC}/context.md" "${PROJECT_AI}/context.md"
    echo ""
    echo "context.md: template seeded (new project). Fill it in before the first engine run."
else
    echo ""
    echo "context.md: existing project copy preserved."
fi

if [[ "${NEEDS_SEED_TASK}" == "true" ]] && [[ -e "${PROJECT_AI}/task.md" || -L "${PROJECT_AI}/task.md" ]]; then
    echo ""
    echo "task.md: appeared during the run; not seeded, existing file preserved."
elif [[ "${NEEDS_SEED_TASK}" == "true" ]]; then
    cp "${SEED_SRC}/task.md" "${PROJECT_AI}/task.md"
    echo ""
    echo "task.md: template seeded (new project)."
else
    echo ""
    echo "task.md: existing project copy preserved."
fi

echo ""
create_workspace_folders "${PROJECT_AI}/governance/${MODEL}/manifest.yaml" "${PROJECT_AI}/workspace"

if [[ "${CAND_COUNT}" -gt 0 || "${BACKUP_COUNT}" -gt 0 ]]; then
    echo ""
    echo "${LOCAL_DIR}/: ${CAND_COUNT} relocated, ${BACKUP_COUNT} backed up; see ${LOCAL_DIR}/${LOG_NAME}."
fi
echo ""
echo "Done. Review changes and commit manually. This script deleted nothing."
