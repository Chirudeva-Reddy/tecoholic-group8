"""Typed, secret-safe application settings read from the environment and `.env`.

Secrets are wrapped in `Secret`, whose `repr`/`str` never show the value, so a
settings object can be logged or put in a trace without leaking keys.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from dotenv import load_dotenv

AppEnv = Literal["local", "ci", "demo", "production"]
ModelApi = Literal["anthropic", "openai"]

# Key fallback is a convenience for laptops and live demos only. Deployed
# environments must use Microsoft Entra ID (managed identity or az login).
KEY_FALLBACK_ENVS: frozenset[str] = frozenset({"local", "demo"})


class Secret:
    """A string that never prints its value."""

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __bool__(self) -> bool:
        return bool(self._value)

    def __repr__(self) -> str:
        return "Secret('***')" if self._value else "Secret('')"

    __str__ = __repr__

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Secret) and other._value == self._value

    def __hash__(self) -> int:
        return hash(self._value)


def _env(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _resource_from_endpoint(endpoint: str) -> str:
    """`https://name.services.ai.azure.com/api/projects/p` -> `name`."""
    host = urlparse(endpoint).hostname or ""
    return host.split(".", 1)[0] if host.endswith(".azure.com") else ""


@dataclass(frozen=True)
class Settings:
    app_env: AppEnv = "local"
    log_level: str = "INFO"

    foundry_resource: str = ""
    foundry_project_endpoint: str = ""
    foundry_api_key: Secret = field(default_factory=lambda: Secret(""))
    model_deployment: str = ""
    model_api: ModelApi = "anthropic"
    fallback_deployment: str = ""
    model_effort: str = "medium"

    search_endpoint: str = ""
    search_api_key: Secret = field(default_factory=lambda: Secret(""))
    search_index: str = "supplychain-policies"

    content_safety_endpoint: str = ""
    content_safety_api_key: Secret = field(default_factory=lambda: Secret(""))

    appinsights_connection_string: Secret = field(default_factory=lambda: Secret(""))

    @property
    def foundry_configured(self) -> bool:
        return bool(self.model_deployment and (self.foundry_resource or self.foundry_project_endpoint))

    @property
    def key_fallback_allowed(self) -> bool:
        return self.app_env in KEY_FALLBACK_ENVS and bool(self.foundry_api_key)

    def status(self) -> dict[str, object]:
        """What is configured, for health checks. Never includes secret values."""
        return {
            "app_env": self.app_env,
            "foundry": {
                "configured": self.foundry_configured,
                "resource": self.foundry_resource or None,
                "deployment": self.model_deployment or None,
                "api": self.model_api,
                "key_fallback_allowed": self.key_fallback_allowed,
                "refusal_fallback_deployment": self.fallback_deployment or None,
            },
            "azure_ai_search": bool(self.search_endpoint),
            "content_safety": bool(self.content_safety_endpoint),
            "application_insights": bool(self.appinsights_connection_string),
        }


def _model_api(deployment: str) -> ModelApi:
    explicit = _env("FOUNDRY_MODEL_API").lower()
    if explicit in ("anthropic", "openai"):
        return explicit  # type: ignore[return-value]
    if explicit:
        raise ValueError("FOUNDRY_MODEL_API must be 'anthropic' or 'openai'")
    return "anthropic" if deployment.lower().startswith("claude") else "openai"


def load_settings() -> Settings:
    load_dotenv()
    app_env = _env("APP_ENV", "local").lower()
    if app_env not in ("local", "ci", "demo", "production"):
        raise ValueError("APP_ENV must be local, ci, demo or production")
    endpoint = _env("FOUNDRY_PROJECT_ENDPOINT")
    deployment = _env("FOUNDRY_MODEL_DEPLOYMENT")
    return Settings(
        app_env=app_env,  # type: ignore[arg-type]
        log_level=_env("LOG_LEVEL", "INFO").upper(),
        foundry_resource=_env("FOUNDRY_RESOURCE") or _resource_from_endpoint(endpoint),
        foundry_project_endpoint=endpoint,
        foundry_api_key=Secret(_env("FOUNDRY_API_KEY")),
        model_deployment=deployment,
        model_api=_model_api(deployment),
        fallback_deployment=_env("FOUNDRY_FALLBACK_DEPLOYMENT"),
        model_effort=_env("FOUNDRY_MODEL_EFFORT", "medium").lower(),
        search_endpoint=_env("AZURE_SEARCH_ENDPOINT"),
        search_api_key=Secret(_env("AZURE_SEARCH_API_KEY")),
        search_index=_env("AZURE_SEARCH_INDEX", "supplychain-policies"),
        content_safety_endpoint=_env("AZURE_CONTENT_SAFETY_ENDPOINT"),
        content_safety_api_key=Secret(_env("AZURE_CONTENT_SAFETY_API_KEY")),
        appinsights_connection_string=Secret(_env("APPLICATIONINSIGHTS_CONNECTION_STRING")),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
