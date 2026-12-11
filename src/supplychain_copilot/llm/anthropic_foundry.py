"""Claude deployments on Microsoft Foundry through the Anthropic Messages API."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from anthropic import AnthropicFoundry, BetaFallbackState, BetaRefusalFallbackMiddleware

from supplychain_copilot.config import Settings
from supplychain_copilot.llm.gateway import (
    FOUNDRY_SCOPE,
    AgentRun,
    AuthMode,
    ModelError,
    ModelRefusal,
    ToolCall,
    ToolHandler,
    ToolSpec,
    _Trace,
    choose_auth_mode,
)
from supplychain_copilot.observability.telemetry import TokenUsage, span


def build_client(settings: Settings, auth_mode: AuthMode) -> AnthropicFoundry:
    middleware = []
    if settings.fallback_deployment:
        # Foundry has no server-side `fallbacks`; the SDK middleware retries a
        # refused request on the configured fallback deployment instead.
        middleware.append(BetaRefusalFallbackMiddleware([{"model": settings.fallback_deployment}]))
    if auth_mode == "api_key":
        return AnthropicFoundry(
            resource=settings.foundry_resource,
            api_key=settings.foundry_api_key.reveal(),
            middleware=middleware,
        )
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider

    return AnthropicFoundry(
        resource=settings.foundry_resource,
        azure_ad_token_provider=get_bearer_token_provider(DefaultAzureCredential(), FOUNDRY_SCOPE),
        middleware=middleware,
    )


def _usage(response: Any) -> TokenUsage:
    usage = response.usage
    return TokenUsage(
        input_tokens=usage.input_tokens or 0,
        output_tokens=usage.output_tokens or 0,
        cache_read_tokens=getattr(usage, "cache_read_input_tokens", None) or 0,
        cache_write_tokens=getattr(usage, "cache_creation_input_tokens", None) or 0,
    )


@dataclass
class AnthropicFoundryModel:
    client: Any
    deployment: str
    auth_mode: AuthMode
    effort: str = "medium"

    @classmethod
    def from_settings(cls, settings: Settings) -> AnthropicFoundryModel:
        auth_mode = choose_auth_mode(settings, FOUNDRY_SCOPE)
        return cls(
            client=build_client(settings, auth_mode),
            deployment=settings.model_deployment,
            auth_mode=auth_mode,
            effort=settings.model_effort,
        )

    def run(
        self,
        *,
        system: str,
        user: str,
        tools: tuple[ToolSpec, ...] = (),
        handler: ToolHandler | None = None,
        max_turns: int = 6,
        max_tokens: int = 16000,
    ) -> AgentRun:
        trace = _Trace()
        messages: list[dict[str, Any]] = [{"role": "user", "content": user}]
        tool_params = [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in tools
        ]
        fallback_used = False
        # The system prompt and tool list are fixed per release, so they cache.
        system_blocks = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        with BetaFallbackState(), span(
            "gen_ai.agent.run",
            **{"gen_ai.system": "anthropic", "gen_ai.request.model": self.deployment},
        ) as run_span:
            for turn in range(1, max_turns + 1):
                kwargs: dict[str, Any] = {
                    "model": self.deployment,
                    "max_tokens": max_tokens,
                    "system": system_blocks,
                    "messages": messages,
                    "output_config": {"effort": self.effort},
                }
                if tool_params:
                    kwargs["tools"] = tool_params
                with span("gen_ai.chat", **{"gen_ai.request.model": self.deployment}) as call_span:
                    response = self.client.beta.messages.create(**kwargs)
                    call_span.set_attribute("gen_ai.usage.input_tokens", response.usage.input_tokens or 0)
                    call_span.set_attribute("gen_ai.usage.output_tokens", response.usage.output_tokens or 0)
                trace.usage = trace.usage + _usage(response)
                fallback_used = fallback_used or any(b.type == "fallback" for b in response.content)

                if response.stop_reason == "refusal":
                    raise ModelRefusal("The model declined this request")
                if response.stop_reason == "max_tokens":
                    raise ModelError("The model hit max_tokens before finishing")

                # Keep every block (thinking included) unchanged in the history.
                messages.append({"role": "assistant", "content": response.content})
                calls = [b for b in response.content if b.type == "tool_use"]
                if response.stop_reason != "tool_use" or not calls:
                    text = "".join(b.text for b in response.content if b.type == "text")
                    if not text.strip():
                        raise ModelError("The model returned an empty answer")
                    run_span.set_attribute("masar.turns", turn)
                    return trace.finish(text, turn, self.deployment, self.auth_mode, fallback_used)

                results = []
                for block in calls:
                    content, is_error = trace.call_tool(
                        handler, ToolCall(block.id, block.name, dict(block.input or {}))
                    )
                    results.append(
                        {"type": "tool_result", "tool_use_id": block.id,
                         "content": content, "is_error": is_error}
                    )
                # All results of one turn go back in a single user message.
                messages.append({"role": "user", "content": results})
        raise ModelError(f"The model did not finish within {max_turns} turns")
