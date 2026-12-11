"""Provider-neutral model gateway: the only way the app talks to a model.

`create_chat_model()` returns a client for the configured Foundry deployment:
Claude deployments use the Anthropic Messages API (`AnthropicFoundry`), other
deployments use the OpenAI Responses API through the Foundry project.

Authentication is Microsoft Entra ID first (`DefaultAzureCredential`: managed
identity in Azure, `az login` on a laptop). Only when APP_ENV is local or demo
and FOUNDRY_API_KEY is set does a failed Entra sign-in fall back to the key.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from supplychain_copilot.config import Settings, get_settings
from supplychain_copilot.observability.telemetry import TokenUsage, estimate_cost_usd, span

logger = logging.getLogger(__name__)

AuthMode = Literal["entra_id", "api_key"]
FOUNDRY_SCOPE = "https://ai.azure.com/.default"
COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"


class ModelError(RuntimeError):
    """The model did not return a usable answer."""


class ModelRefusal(ModelError):
    """The model declined the request (stop_reason == "refusal")."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ToolInvocation:
    name: str
    arguments: dict[str, Any]
    result: dict[str, Any]
    is_error: bool


@dataclass(frozen=True)
class AgentRun:
    text: str
    tool_invocations: tuple[ToolInvocation, ...]
    usage: TokenUsage
    turns: int
    deployment: str
    auth_mode: AuthMode
    latency_ms: float
    cost_usd: float | None = None
    fallback_used: bool = False


ToolHandler = Callable[[ToolCall], dict[str, Any]]


class ChatModel(Protocol):
    deployment: str
    auth_mode: AuthMode

    def run(
        self,
        *,
        system: str,
        user: str,
        tools: tuple[ToolSpec, ...] = (),
        handler: ToolHandler | None = None,
        max_turns: int = 6,
        max_tokens: int = 16000,
    ) -> AgentRun: ...


@dataclass
class _Trace:
    """Accumulates usage and tool invocations across the turns of one run."""

    usage: TokenUsage = TokenUsage()
    invocations: list[ToolInvocation] = field(default_factory=list)
    started: float = field(default_factory=time.perf_counter)

    def call_tool(self, handler: ToolHandler | None, call: ToolCall) -> tuple[str, bool]:
        """Run one tool call; return its JSON result and whether it failed."""
        if handler is None:
            result: dict[str, Any] = {"error": f"No tool named {call.name} is available"}
            is_error = True
        else:
            with span("masar.tool", **{"gen_ai.tool.name": call.name}):
                try:
                    result, is_error = handler(call), False
                except (ValueError, LookupError, TypeError) as error:
                    # Validation errors go back to the model so it can correct the call.
                    result, is_error = {"error": str(error)}, True
        self.invocations.append(ToolInvocation(call.name, call.arguments, result, is_error))
        return json.dumps(result, ensure_ascii=False, default=str), is_error

    def finish(self, text: str, turns: int, deployment: str, auth_mode: AuthMode,
               fallback_used: bool = False) -> AgentRun:
        return AgentRun(
            text=text.strip(),
            tool_invocations=tuple(self.invocations),
            usage=self.usage,
            turns=turns,
            deployment=deployment,
            auth_mode=auth_mode,
            latency_ms=round((time.perf_counter() - self.started) * 1000, 1),
            cost_usd=estimate_cost_usd(deployment, self.usage),
            fallback_used=fallback_used,
        )


def entra_token_available(scope: str) -> bool:
    """Whether DefaultAzureCredential can get a token for `scope` right now."""
    from azure.core.exceptions import ClientAuthenticationError
    from azure.identity import CredentialUnavailableError, DefaultAzureCredential

    try:
        DefaultAzureCredential().get_token(scope)
    except (ClientAuthenticationError, CredentialUnavailableError) as error:
        logger.warning("Entra ID sign-in unavailable: %s", type(error).__name__)
        return False
    return True


def choose_auth_mode(settings: Settings, scope: str,
                     probe: Callable[[str], bool] = entra_token_available) -> AuthMode:
    """Entra ID unless it is unavailable and a key fallback is allowed here."""
    if probe(scope):
        return "entra_id"
    if settings.key_fallback_allowed:
        logger.warning("Using FOUNDRY_API_KEY fallback (APP_ENV=%s)", settings.app_env)
        return "api_key"
    raise ModelError(
        "Microsoft Entra ID sign-in failed. Run `az login` (and grant the Azure AI User "
        "role on the Foundry project), or set FOUNDRY_API_KEY with APP_ENV=local or demo."
    )


def create_chat_model(settings: Settings | None = None) -> ChatModel:
    settings = settings or get_settings()
    if not settings.foundry_configured:
        raise ModelError("Set FOUNDRY_RESOURCE (or FOUNDRY_PROJECT_ENDPOINT) and FOUNDRY_MODEL_DEPLOYMENT")
    if settings.model_api == "anthropic":
        from supplychain_copilot.llm.anthropic_foundry import AnthropicFoundryModel

        return AnthropicFoundryModel.from_settings(settings)
    from supplychain_copilot.llm.foundry import OpenAIResponsesModel

    return OpenAIResponsesModel.from_settings(settings)
