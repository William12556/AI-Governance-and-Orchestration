"""
Planner model binding and model list (design-7d400678 §8.1, §9.2; requirements
FR-03-02, FR-13-03; change-e534ddb0).

The planner binding is webui.planner {provider, model} from ai/config.yaml.
The provider name resolves as in providers.build_role_bindings: an entry of
providers:, or 'omlx' from the legacy omlx: block. Without webui.planner the
legacy omlx: block with omlx.default_model binds the planner; otherwise there
is none, and the chat shows NO_PLANNER.

models() lists, per configured provider, the models of GET <base_url>/models
through the provider's client; the planner model is always included. A
provider that fails (no key, unreachable) is listed with its redacted error;
anthropic providers are listed as not usable (FR-03-02). Configuration
errors are returned as text for the chat, never raised to stop the server.
The list is cached for MODELS_TTL seconds.

Provider instances are built in a worker thread (make_provider may read the
Keychain through a subprocess), serialised by a threading.Lock; a
construction that fails with ConfigError is remembered for FAILURE_TTL
seconds while the provider's configuration is unchanged (change-6f872f37,
audit-e534ddb0 F-01).

change-b5ecda1f: FR-07 each provider entry of the model list carries
'checked', the ISO 8601 local time of the list call that produced it;
parse_config() holds read_config's parsing rules for the configuration
writer (FR-02).
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import threading
import time
import urllib.parse
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import yaml

from providers import ROLES, SAMPLING_KEYS, ConfigError, _log_url, _resolve_api_key, make_provider

NO_PLANNER = "No planner model configured (webui.planner in ai/config.yaml)."
ANTHROPIC_REASON = "not usable: streaming is not supported for kind anthropic (FR-03-02)"
MODELS_TTL = 60.0
FAILURE_TTL = 60.0  # seconds a failed provider construction is remembered (change-6f872f37)
LIST_TIMEOUT = 10.0  # seconds for one GET /models, so an unreachable provider does not hold the list
# change-b6ea5352 (FR-02): sampling fields shown per provider kind; any other kind: all SAMPLING_KEYS
ACCEPTED_SAMPLING: dict[str, tuple[str, ...]] = {
    "omlx": tuple(SAMPLING_KEYS),
    "mistral": tuple(SAMPLING_KEYS),
    "anthropic": (),
}


def accepted_sampling(kind: str | None) -> list[str]:
    """The sampling fields shown for a provider kind (change-b6ea5352, FR-02)."""
    return list(ACCEPTED_SAMPLING.get(kind or "", tuple(SAMPLING_KEYS)))


def read_config(project_root: str | Path) -> dict:
    """ai/config.yaml as a mapping; {} when missing. Raises ConfigError naming the file."""
    path = Path(project_root) / "ai" / "config.yaml"
    if not path.is_file():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        first = (str(e).splitlines() or [type(e).__name__])[0]
        raise ConfigError(f"ai/config.yaml: cannot be read: {first}") from None
    return parse_config(text)


def parse_config(text: str) -> dict:
    """
    The text of ai/config.yaml as a mapping, with read_config's rules
    (change-b5ecda1f, FR-02: shared with services/config_writer.py).
    Raises ConfigError naming the file.
    """
    try:
        data = yaml.safe_load(text) or {}
    except yaml.YAMLError as e:
        first = (str(e).splitlines() or [type(e).__name__])[0]
        raise ConfigError(f"ai/config.yaml: cannot be read: {first}") from None
    if not isinstance(data, dict):
        raise ConfigError("ai/config.yaml: must be a mapping")
    return data


def providers_config(config: dict) -> dict[str, dict]:
    """providers: plus 'omlx' from the legacy omlx: block, as build_role_bindings builds it."""
    raw = config.get("providers") or {}
    if not isinstance(raw, dict):
        raise ConfigError("providers: must be a mapping")
    out = dict(raw)
    omlx_cfg = config.get("omlx")
    if "omlx" not in out and isinstance(omlx_cfg, dict):
        out["omlx"] = {"kind": "omlx", "base_url": omlx_cfg.get("base_url"),
                       "api_key": omlx_cfg.get("api_key", "local")}
        if "request_timeout_seconds" in omlx_cfg:
            out["omlx"]["request_timeout_seconds"] = omlx_cfg["request_timeout_seconds"]
    return out


def configured_keys(config: dict) -> list[str]:
    """
    change-9dac8a16 (FR-05): the keys of the configured providers, to take
    them out of a text: what providers._resolve_api_key gives and, whatever
    its order, a literal api_key and the value of a set api_key_env. A
    provider whose key cannot be read is left out without a message. Blocks
    (the Keychain). ConfigError when providers: is no mapping.
    """
    found: list[Any] = []
    for name, pcfg in providers_config(config).items():
        if not isinstance(pcfg, dict):
            continue
        with contextlib.suppress(Exception):
            found.append(_resolve_api_key(str(name), pcfg, str(pcfg.get("kind") or ""))[0])
        env = pcfg.get("api_key_env")
        found += [pcfg.get("api_key"), os.environ.get(env) if isinstance(env, str) else None]
    return sorted({str(v).strip() for v in found if v is not None and str(v).strip()})


def key_source(config: dict, name: str) -> str:
    """
    Where provider name's key comes from, never the key (change-b6ea5352, FR-04, NFR-02).

    Follows the order of providers._resolve_api_key: an api_key_env that is
    set; api_key_keychain; an api_key_env that is not set; a literal api_key;
    else none. The legacy omlx: block counts as literal only when it holds
    api_key.
    """
    raw = config.get("providers") if isinstance(config.get("providers"), dict) else {}
    if name not in raw and name == "omlx" and isinstance(config.get("omlx"), dict):
        return "literal value in ai/config.yaml" if "api_key" in config["omlx"] else "none"
    pcfg = providers_config(config).get(name)
    if not isinstance(pcfg, dict):
        return "none"
    env, service = pcfg.get("api_key_env"), pcfg.get("api_key_keychain")
    if env and os.environ.get(str(env)):
        return f"environment variable {env}"
    if service:
        return f"Keychain service {service}"
    if env:
        return f"environment variable {env}"
    if "api_key" in pcfg:
        return "literal value in ai/config.yaml"
    return "none"


def endpoint(base_url: Any) -> str | None:
    """
    base_url without credentials, query, fragment and ';' parameters
    (change-b6ea5352, FR-04), as providers._log_url gives it for a log line;
    None without a host part, or when that rule cannot name the address
    (change-9dac8a16, FR-04).
    """
    if not isinstance(base_url, str) or not base_url:
        return None
    try:
        if not urllib.parse.urlsplit(base_url).hostname:
            return None
    except ValueError:
        return None
    shown = _log_url(base_url)
    return shown if shown != "<url>" else None


def engine_roles(config: dict) -> dict[str, tuple[str, str]]:
    """
    role -> (provider, model) of the engine roles in ai/config.yaml, resolved as
    providers.build_role_bindings without constructing providers or CLI
    overrides (change-b6ea5352, FR-04); {} for a configuration it would refuse.
    """
    roles_cfg = config.get("roles")
    omlx_cfg = config.get("omlx")
    out: dict[str, tuple[str, str]] = {}
    if roles_cfg is None:
        if not isinstance(omlx_cfg, dict):
            return {}
        for role in ROLES:
            model = omlx_cfg.get(f"{role}_model") or omlx_cfg.get("default_model")
            if model:
                out[role] = ("omlx", str(model))
        return out
    if not isinstance(roles_cfg, dict):
        return {}
    for role in ROLES:
        rcfg = roles_cfg.get(role)
        if isinstance(rcfg, dict) and rcfg.get("provider") and rcfg.get("model"):
            out[role] = (str(rcfg["provider"]), str(rcfg["model"]))
    return out


def roles_of(config: dict, provider: str, model: str) -> list[str]:
    """The engine roles bound to provider and model (change-b6ea5352, FR-04)."""
    return [role for role, bound in engine_roles(config).items() if bound == (provider, model)]


def planner_binding(config: dict) -> dict[str, str] | None:
    """
    {provider, model} of the planner, or None when none is configured.

    Raises ConfigError for an invalid webui.planner or a provider name that
    is not defined.
    """
    webui = config.get("webui")
    if webui is not None and not isinstance(webui, dict):
        raise ConfigError("webui: must be a mapping")
    planner = (webui or {}).get("planner")
    available = providers_config(config)
    if planner is not None:
        if not isinstance(planner, dict):
            raise ConfigError("webui.planner: must be a mapping {provider, model}")
        name, model = planner.get("provider"), planner.get("model")
        if not isinstance(name, str) or not name:
            raise ConfigError("webui.planner.provider: required")
        if not isinstance(model, str) or not model:
            raise ConfigError("webui.planner.model: required")
        if name not in available:
            # the message of build_role_bindings
            raise ConfigError(f"provider '{name}' is not defined under providers:")
        return {"provider": name, "model": model}
    omlx_cfg = config.get("omlx")
    if isinstance(omlx_cfg, dict) and omlx_cfg.get("default_model"):
        return {"provider": "omlx", "model": str(omlx_cfg["default_model"])}
    return None


def model_key(provider: str, model: str) -> str:
    """'<provider>/<model>', the form the routes and the browser use."""
    return f"{provider}/{model}"


def split_model_key(value: str) -> tuple[str, str] | None:
    """(provider, model) of '<provider>/<model>'; a model id may contain '/'."""
    if not isinstance(value, str) or "/" not in value:
        return None
    provider, _, model = value.partition("/")
    return (provider, model) if provider and model else None


class Providers:
    """
    Provider instances, the planner binding and the cached model list of one
    project. Provider instances are kept per name while their configuration
    is unchanged, so a Keychain key is read once. provider() blocks: callers
    on the event loop run it through asyncio.to_thread (change-6f872f37).
    """

    def __init__(self, project_root: str | Path,
                 factory: Callable[[str, dict], Any] = make_provider,
                 clock: Callable[[], float] = time.monotonic,
                 ttl: float = MODELS_TTL) -> None:
        self.project_root = Path(project_root)
        self.factory = factory
        self.clock = clock
        self.ttl = ttl
        self._instances: dict[str, tuple[str, Any]] = {}
        # name -> (fingerprint, error text, clock time) of a failed construction (change-6f872f37)
        self._failures: dict[str, tuple[str, str, float]] = {}
        self._build_lock = threading.Lock()  # one construction at a time (change-6f872f37)
        self._models: tuple[float, dict] | None = None
        self._lock = asyncio.Lock()

    def config(self) -> dict:
        return read_config(self.project_root)

    def planner(self) -> tuple[dict[str, str] | None, str | None]:
        """(binding or None, message for the chat or None). Never raises ConfigError."""
        try:
            binding = planner_binding(self.config())
        except ConfigError as e:
            return None, f"Planner model: {e}"
        return binding, (None if binding else NO_PLANNER)

    def provider(self, name: str, config: dict | None = None) -> Any:
        """
        The provider instance for a configured name. Raises ConfigError.

        Blocking: never call it on the event loop thread (change-6f872f37,
        audit-e534ddb0 F-01). A ConfigError of the factory is raised again,
        without calling the factory, for FAILURE_TTL seconds while the
        provider's configuration is unchanged.
        """
        available = providers_config(config if config is not None else self.config())
        if name not in available:
            raise ConfigError(f"provider '{name}' is not defined under providers:")
        pcfg = available[name]
        fingerprint = json.dumps(pcfg, sort_keys=True, default=str)
        with self._build_lock:
            cached = self._instances.get(name)
            if cached is not None and cached[0] == fingerprint:
                return cached[1]
            failed = self._failures.get(name)
            if failed is not None:
                if failed[0] == fingerprint and self.clock() - failed[2] < FAILURE_TTL:
                    raise ConfigError(failed[1])
                del self._failures[name]
            try:
                instance = self.factory(name, pcfg)
            except ConfigError as e:
                self._failures[name] = (fingerprint, str(e), self.clock())
                raise
            self._instances[name] = (fingerprint, instance)
            return instance

    def kind(self, name: str, config: dict | None = None) -> str | None:
        pcfg = providers_config(config if config is not None else self.config()).get(name)
        return pcfg.get("kind") if isinstance(pcfg, dict) else None

    def invalidate(self) -> None:
        self._models = None
        with self._build_lock:
            self._failures.clear()

    async def models(self) -> dict[str, Any]:
        """
        {providers: [{name, kind, usable, reason, error, models, checked}], planner, notice}.

        Cached for ttl seconds. Errors become text: a configuration error in
        notice, a provider failure in that provider's error.
        """
        async with self._lock:
            now = self.clock()
            if self._models is not None and now - self._models[0] < self.ttl:
                return self._models[1]
            result = await self._list()
            self._models = (now, result)
            return result

    async def _list(self) -> dict[str, Any]:
        binding, notice = self.planner()
        try:
            config = self.config()
            available = providers_config(config)
        except ConfigError as e:
            return {"providers": [], "planner": None, "notice": str(e)}
        out = []
        for name, pcfg in available.items():
            kind = pcfg.get("kind") if isinstance(pcfg, dict) else None
            entry: dict[str, Any] = {"name": name, "kind": kind, "usable": True,
                                     "reason": None, "error": None, "models": []}
            if kind == "anthropic":
                entry.update(usable=False, reason=ANTHROPIC_REASON)
            else:
                provider = None
                try:
                    # off the loop: make_provider may block (change-6f872f37)
                    provider = await asyncio.to_thread(self.provider, name, config)
                    page = await asyncio.wait_for(provider.client.models.list(), LIST_TIMEOUT)
                    ids = [getattr(m, "id", None) for m in getattr(page, "data", None) or []]
                    entry["models"] = sorted(i for i in ids if isinstance(i, str) and i)
                except ConfigError as e:
                    entry.update(usable=False, reason=str(e), error=str(e))
                except Exception as e:  # noqa: BLE001 - unreachable, refused, ...
                    text = f"{type(e).__name__}: {e}"
                    entry["error"] = provider.redact(text) if provider is not None else text
            # change-b5ecda1f (FR-07): the local time of this provider's check
            entry["checked"] = datetime.now().astimezone().isoformat(timespec="seconds")
            if binding and binding["provider"] == name and binding["model"] not in entry["models"]:
                entry["models"].insert(0, binding["model"])
            out.append(entry)
        return {"providers": out,
                "planner": model_key(binding["provider"], binding["model"]) if binding else None,
                "notice": notice}


def find_model(listing: dict[str, Any], key: str) -> dict[str, Any] | None:
    """The provider entry of listing that is usable and lists the model of key, else None."""
    parts = split_model_key(key)
    if parts is None:
        return None
    provider, model = parts
    for entry in listing.get("providers", []):
        if entry["name"] == provider and entry["usable"] and model in entry["models"]:
            return entry
    return None
