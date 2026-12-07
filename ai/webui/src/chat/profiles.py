"""
Chat profiles (design-7d400678 §10.4; requirements FR-03-08, DEP-05; change-e534ddb0).

A profile holds a system prompt and sampling values. Work item 2b1 offers
two: System Default (no system prompt, no sampling) and the governance
model's planner profile, <model_dir>/planner-profile.yaml:

    name: "..."            # non-empty string
    prompt: |              # string, or
    prompt_file: x.md      # a file inside the model folder
    sampling: {temperature: 0.3, top_p: 0.95}   # optional; keys of providers.SAMPLING_KEYS

The planner profile is read-only. An invalid file raises ProfileError naming
the file and the field; a missing file means no planner profile.

change-b6ea5352 (FR-01, FR-03): project profiles in <project>/ai/chat/profiles.yaml
(design §9.1), kind 'project', editable through the GUI:

    profiles:
      - name: "..."          # non-empty, at most NAME_CHARS characters, unique
        prompt: "..."        # string or null
        sampling: {...}      # keys of SAMPLING_KEYS, values in SAMPLING_RANGES

The file is written only by the GUI, whole, with write_atomic and one header
comment line. 'Custom Parameters' (kind custom) is the per-session profile
whose values are stored in the session's index entry.
"""

from __future__ import annotations

import math
import os
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

from atomic import write_atomic
from providers import SAMPLING_KEYS

PROFILE_FILE = "planner-profile.yaml"
SYSTEM_DEFAULT = "System Default"
# change-b6ea5352 (FR-01, FR-03)
CUSTOM = "Custom Parameters"
PROJECT_FILE_REL = Path("ai") / "chat" / "profiles.yaml"
PROJECT_FILE_HEADER = "# Chat profiles of this project, written by the AI-G&O web GUI (change-b6ea5352)\n"
NAME_CHARS = 60
MAX_TOKENS_LIMIT = 1000000
# key -> (low, high, low inclusive); max_tokens is checked as an integer separately
SAMPLING_RANGES: dict[str, tuple[float, float, bool]] = {
    "temperature": (0.0, 2.0, True),
    "top_p": (0.0, 1.0, False),
    "presence_penalty": (-2.0, 2.0, True),
    "frequency_penalty": (-2.0, 2.0, True),
}
_write_lock = threading.Lock()  # one write of profiles.yaml at a time (change-b6ea5352)


class ProfileError(Exception):
    """Invalid planner profile. The message names the file and the field."""


class FieldError(ProfileError):
    """An invalid value of one field (change-b6ea5352): field and message apart, for {error, field}."""

    def __init__(self, field_name: str, message: str) -> None:
        super().__init__(f"{field_name}: {message}")
        self.field = field_name
        self.message = message


@dataclass
class Profile:
    name: str
    prompt: str | None = None
    sampling: dict[str, float | int] = field(default_factory=dict)
    read_only: bool = True   # project profiles are editable (change-b6ea5352)
    kind: str = "system"     # system, planner, project, custom (change-b6ea5352)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def system_default() -> Profile:
    """System Default: no system prompt, no sampling values (the model's own settings)."""
    return Profile(name=SYSTEM_DEFAULT)


def _err(path: str, field_name: str, message: str) -> ProfileError:
    return ProfileError(f"{path}: {field_name}: {message}")


def _inside(folder: str, path: str) -> bool:
    folder = os.path.realpath(folder)
    target = os.path.realpath(path)
    return target != folder and os.path.commonpath([folder, target]) == folder


def load_profile(path: str, model_dir: str) -> Profile:
    """Read and validate one planner profile file."""
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
        first = (str(e).splitlines() or [type(e).__name__])[0] or type(e).__name__
        raise _err(path, "file", f"cannot be read: {first}") from None
    if not isinstance(data, dict):
        raise _err(path, "file", "must be a mapping")

    name = data.get("name")
    if not isinstance(name, str) or not name.strip():
        raise _err(path, "name", "must be a non-empty string")

    has_prompt, has_file = "prompt" in data, "prompt_file" in data
    if has_prompt and has_file:
        raise _err(path, "prompt", "give prompt or prompt_file, not both")
    if has_prompt:
        prompt = data["prompt"]
        if not isinstance(prompt, str):
            raise _err(path, "prompt", "must be a string")
    elif has_file:
        rel = data["prompt_file"]
        if not isinstance(rel, str) or not rel.strip():
            raise _err(path, "prompt_file", "must be a non-empty string")
        target = os.path.join(model_dir, rel)
        if os.path.isabs(rel) or not _inside(model_dir, target):
            raise _err(path, "prompt_file", f"must name a file inside {model_dir}")
        try:
            with open(target, encoding="utf-8") as f:
                prompt = f.read()
        except (OSError, UnicodeDecodeError) as e:
            raise _err(path, "prompt_file", f"cannot be read: {type(e).__name__}") from None
    else:
        raise _err(path, "prompt", "prompt or prompt_file is required")

    sampling_raw = data.get("sampling")
    sampling: dict[str, float | int] = {}
    if sampling_raw is not None:
        if not isinstance(sampling_raw, dict):
            raise _err(path, "sampling", "must be a mapping")
        for key, value in sampling_raw.items():
            if key not in SAMPLING_KEYS:
                raise _err(path, f"sampling.{key}",
                           f"not a sampling key; use {', '.join(SAMPLING_KEYS)}")
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise _err(path, f"sampling.{key}", "must be a number")
            sampling[key] = value

    return Profile(name=name, prompt=prompt, sampling=sampling, read_only=True, kind="planner")


def planner_profile(manifest: Any) -> Profile | None:
    """The governance model's planner profile, or None when the file is missing."""
    path = os.path.join(manifest.model_dir, PROFILE_FILE)
    if not os.path.exists(path):
        return None
    return load_profile(path, manifest.model_dir)


def profiles(manifest: Any) -> list[Profile]:
    """[System Default, the planner profile if present]. Raises ProfileError."""
    out = [system_default()]
    planner = planner_profile(manifest)
    if planner is not None:
        out.append(planner)
    return out


def default_profile(available: list[Profile]) -> Profile:
    """The default of new sessions: the planner profile, else System Default."""
    return next((p for p in available if p.kind == "planner"), available[0])


# --- project profiles and Custom Parameters (change-b6ea5352, FR-01, FR-03) ---

def validate_sampling(value: Any, prefix: str = "sampling") -> dict[str, float | int]:
    """
    A sampling mapping with keys of SAMPLING_KEYS and values in range; None is {}.

    Raises FieldError naming '<prefix>.<key>'.
    """
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise FieldError(prefix, "must be a mapping")
    out: dict[str, float | int] = {}
    for key, number in value.items():
        name = f"{prefix}.{key}"
        if key not in SAMPLING_KEYS:
            raise FieldError(name, f"not a sampling key; use {', '.join(SAMPLING_KEYS)}")
        if number is None:
            continue  # unset
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
            raise FieldError(name, "must be a number")
        if key == "max_tokens":
            if not (isinstance(number, int) or float(number).is_integer()) or not 1 <= number <= MAX_TOKENS_LIMIT:
                raise FieldError(name, f"must be an integer from 1 to {MAX_TOKENS_LIMIT}")
            out[key] = int(number)
            continue
        low, high, low_inclusive = SAMPLING_RANGES[key]
        if number > high or number < low or (number == low and not low_inclusive):
            bound = "from" if low_inclusive else "greater than"
            raise FieldError(name, f"must be {bound} {low:g} {'to' if low_inclusive else 'up to'} {high:g}")
        out[key] = number
    return out


def validate_prompt(value: Any, field_name: str = "prompt") -> str | None:
    """A prompt: a string or None (no system prompt). Raises FieldError."""
    if value is not None and not isinstance(value, str):
        raise FieldError(field_name, "must be a string or null")
    return value


def validate_name(value: Any, taken: set[str], reserved: set[str], field_name: str = "name") -> str:
    """A project profile name: non-empty, at most NAME_CHARS characters, not reserved, not taken."""
    if not isinstance(value, str) or not value.strip():
        raise FieldError(field_name, "must be a non-empty string")
    if len(value) > NAME_CHARS:
        raise FieldError(field_name, f"must be at most {NAME_CHARS} characters")
    if value in reserved:
        raise FieldError(field_name, f"'{value}' is reserved")
    if value in taken:
        raise FieldError(field_name, f"'{value}' is already used")
    return value


def reserved_names(planner: Profile | None) -> set[str]:
    """Names a project profile may not take: System Default, Custom Parameters, the planner profile's."""
    out = {SYSTEM_DEFAULT, CUSTOM}
    if planner is not None:
        out.add(planner.name)
    return out


def project_file(project_root: str | Path) -> Path:
    return Path(project_root) / PROJECT_FILE_REL


def load_project_profiles(project_root: str | Path, reserved: set[str]) -> list[Profile]:
    """
    The project profiles of ai/chat/profiles.yaml; [] when the file is missing.

    Raises ProfileError naming the file and the field (profiles[<i>].<field>).
    """
    path = project_file(project_root)
    shown = str(PROJECT_FILE_REL)
    if not path.exists():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
        first = (str(e).splitlines() or [type(e).__name__])[0] or type(e).__name__
        raise _err(shown, "file", f"cannot be read: {first}") from None
    if data is None:
        return []
    if not isinstance(data, dict):
        raise _err(shown, "file", "must be a mapping {profiles: [...]}")
    raw = data.get("profiles")
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise _err(shown, "profiles", "must be a list")
    out: list[Profile] = []
    taken: set[str] = set()
    for i, item in enumerate(raw):
        where = f"profiles[{i}]"
        if not isinstance(item, dict):
            raise _err(shown, where, "must be a mapping {name, prompt, sampling}")
        unknown = sorted(set(item) - {"name", "prompt", "sampling"})
        if unknown:
            raise _err(shown, f"{where}.{unknown[0]}", "not a profile field; use name, prompt, sampling")
        try:
            name = validate_name(item.get("name"), taken, reserved, f"{where}.name")
            prompt = validate_prompt(item.get("prompt"), f"{where}.prompt")
            sampling = validate_sampling(item.get("sampling"), f"{where}.sampling")
        except FieldError as e:
            raise _err(shown, e.field, e.message) from None
        taken.add(name)
        out.append(Profile(name=name, prompt=prompt, sampling=sampling, read_only=False, kind="project"))
    return out


def write_project_profiles(project_root: str | Path, items: list[Profile]) -> None:
    """Replace ai/chat/profiles.yaml with items (write_atomic; folder created if missing)."""
    path = project_file(project_root)
    data = {"profiles": [{"name": p.name, "prompt": p.prompt, "sampling": dict(p.sampling)} for p in items]}
    text = PROJECT_FILE_HEADER + yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(path, text)


def change_project_profiles(project_root: str | Path, reserved: set[str], action: Any,
                            body: dict) -> tuple[list[Profile], tuple[str, str | None] | None]:
    """
    Apply one operation to the project profiles and write the file, under a lock.

    action: add {name, prompt, sampling}, save {name, prompt, sampling},
    rename {name, new_name}, delete {name}. Returns (the new project
    profiles, (old name, new name or None) for a rename or delete, else None).
    Raises FieldError for an invalid value (field 'action', 'name', ...),
    LookupError for a name that is not a project profile, PermissionError for a
    read-only name and ProfileError for an invalid file.
    """
    if action not in ("add", "save", "rename", "delete"):
        raise FieldError("action", "must be add, save, rename or delete")
    with _write_lock:
        current = load_project_profiles(project_root, reserved)
        names = [p.name for p in current]
        name = body.get("name")
        moved: tuple[str, str | None] | None = None
        if action == "add":
            name = validate_name(name, set(names), reserved)
            current.append(Profile(name=name, prompt=validate_prompt(body.get("prompt")),
                                   sampling=validate_sampling(body.get("sampling")),
                                   read_only=False, kind="project"))
        else:
            if isinstance(name, str) and name in reserved:
                raise PermissionError(f"profile '{name}' is read-only; only project profiles can be changed")
            if name not in names:
                raise LookupError(f"profile '{name}' is not a project profile")
            index = names.index(name)
            if action == "save":
                current[index] = Profile(name=name, prompt=validate_prompt(body.get("prompt")),
                                         sampling=validate_sampling(body.get("sampling")),
                                         read_only=False, kind="project")
            elif action == "rename":
                others = set(names) - {name}
                new_name = validate_name(body.get("new_name"), others, reserved, "new_name")
                current[index] = Profile(name=new_name, prompt=current[index].prompt,
                                         sampling=current[index].sampling, read_only=False, kind="project")
                moved = (name, new_name)
            else:
                del current[index]
                moved = (name, None)
        write_project_profiles(project_root, current)
        return current, moved


def custom_profile(entry: dict | None) -> Profile:
    """Custom Parameters of a session: the entry's custom {prompt, sampling}, else none."""
    custom = (entry or {}).get("custom") or {}
    return Profile(name=CUSTOM, prompt=custom.get("prompt"), sampling=dict(custom.get("sampling") or {}),
                   read_only=False, kind="custom")
