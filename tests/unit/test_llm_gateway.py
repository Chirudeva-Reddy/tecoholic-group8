from types import SimpleNamespace

import pytest

from supplychain_copilot.config import Secret, Settings, load_settings
from supplychain_copilot.llm.anthropic_foundry import AnthropicFoundryModel
from supplychain_copilot.llm.foundry import OpenAIResponsesModel
from supplychain_copilot.llm.gateway import (
    ModelError,
    ModelRefusal,
    ToolSpec,
    choose_auth_mode,
)
from supplychain_copilot.observability.telemetry import TokenUsage, estimate_cost_usd

STOCK_TOOL = ToolSpec(
    name="days_of_cover",
    description="Days until stockout.",
    input_schema={"type": "object", "properties": {"stock": {"type": "number"}}, "required": ["stock"]},
)


def test_secret_never_prints_its_value():
    secret = Secret("super-secret-key")
    settings = Settings(foundry_api_key=secret, search_api_key=Secret("k2"))

    assert "super-secret-key" not in repr(settings)
    assert "super-secret-key" not in str(settings.status())
    assert secret.reveal() == "super-secret-key"


def test_settings_detect_model_api_and_resource(monkeypatch):
    monkeypatch.setattr("supplychain_copilot.config.load_dotenv", lambda: None)
    monkeypatch.setenv("FOUNDRY_PROJECT_ENDPOINT", "https://group8.services.ai.azure.com/api/projects/masar")
    monkeypatch.setenv("FOUNDRY_MODEL_DEPLOYMENT", "masar-gpt-41-mini-live")
    monkeypatch.delenv("FOUNDRY_RESOURCE", raising=False)
    monkeypatch.delenv("FOUNDRY_MODEL_API", raising=False)

    settings = load_settings()

    assert settings.foundry_resource == "group8"
    assert settings.model_api == "openai"
    monkeypatch.setenv("FOUNDRY_MODEL_DEPLOYMENT", "claude-opus-5-5")
    assert load_settings().model_api == "anthropic"


def test_settings_reject_unknown_app_env(monkeypatch):
    monkeypatch.setattr("supplychain_copilot.config.load_dotenv", lambda: None)
    monkeypatch.setenv("APP_ENV", "staging")
    with pytest.raises(ValueError):
        load_settings()


@pytest.mark.parametrize(
    ("app_env", "key", "entra_ok", "expected"),
    [
        ("production", "k", True, "entra_id"),
        ("local", "k", True, "entra_id"),
        ("local", "k", False, "api_key"),
        ("demo", "k", False, "api_key"),
    ],
)
def test_entra_first_then_key_only_where_allowed(app_env, key, entra_ok, expected):
    settings = Settings(app_env=app_env, foundry_api_key=Secret(key))
    assert choose_auth_mode(settings, "scope", probe=lambda _: entra_ok) == expected


@pytest.mark.parametrize("app_env", ["production", "ci"])
def test_key_fallback_refused_outside_local_and_demo(app_env):
    settings = Settings(app_env=app_env, foundry_api_key=Secret("k"))
    with pytest.raises(ModelError, match="az login"):
        choose_auth_mode(settings, "scope", probe=lambda _: False)


def test_cost_estimate_uses_list_prices():
    usage = TokenUsage(input_tokens=1_000_000, output_tokens=100_000)
    assert estimate_cost_usd("claude-opus-5-5", usage) == pytest.approx(6.0)
    assert estimate_cost_usd("masar-gpt-41-mini-live", usage) is None


# --- Anthropic tool loop ----------------------------------------------------


def _block(**fields):
    return SimpleNamespace(**fields)


def _message(stop_reason, *content, input_tokens=10, output_tokens=5):
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=list(content),
        usage=SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens,
                              cache_read_input_tokens=0, cache_creation_input_tokens=0),
    )


class FakeMessages:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def create(self, **kwargs):
        # Snapshot the history: the loop keeps appending to the same list.
        self.requests.append({**kwargs, **{k: list(kwargs[k]) for k in ("messages", "input") if k in kwargs}})
        return self.responses.pop(0)


def _anthropic_model(responses):
    messages = FakeMessages(responses)
    client = SimpleNamespace(beta=SimpleNamespace(messages=messages))
    return AnthropicFoundryModel(client=client, deployment="claude-opus-5-5", auth_mode="entra_id"), messages


def test_anthropic_loop_runs_tools_and_returns_answer():
    model, messages = _anthropic_model([
        _message("tool_use",
                 _block(type="text", text="Checking."),
                 _block(type="tool_use", id="t1", name="days_of_cover", input={"stock": 90})),
        _message("end_turn", _block(type="text", text="Cover is 6 days.")),
    ])

    run = model.run(system="sys", user="q", tools=(STOCK_TOOL,),
                    handler=lambda call: {"days": call.arguments["stock"] / 15})

    assert run.text == "Cover is 6 days."
    assert run.turns == 2
    assert run.tool_invocations[0].result == {"days": 6.0}
    assert run.usage.input_tokens == 20
    assert run.cost_usd is not None
    tool_result = messages.requests[1]["messages"][-1]["content"][0]
    assert tool_result == {"type": "tool_result", "tool_use_id": "t1", "content": '{"days": 6.0}', "is_error": False}
    assert messages.requests[0]["output_config"] == {"effort": "medium"}


def test_anthropic_loop_returns_tool_errors_to_the_model():
    model, messages = _anthropic_model([
        _message("tool_use", _block(type="tool_use", id="t1", name="days_of_cover", input={})),
        _message("end_turn", _block(type="text", text="I need the stock level.")),
    ])

    def handler(call):
        raise ValueError("stock is required")

    run = model.run(system="s", user="q", tools=(STOCK_TOOL,), handler=handler)

    assert run.tool_invocations[0].is_error
    assert messages.requests[1]["messages"][-1]["content"][0]["is_error"] is True


@pytest.mark.parametrize(("stop_reason", "error"), [("refusal", ModelRefusal), ("max_tokens", ModelError)])
def test_anthropic_loop_raises_on_refusal_and_truncation(stop_reason, error):
    model, _ = _anthropic_model([_message(stop_reason, _block(type="text", text="partial"))])
    with pytest.raises(error):
        model.run(system="s", user="q")


def test_anthropic_loop_stops_after_max_turns():
    looping = _message("tool_use", _block(type="tool_use", id="t", name="days_of_cover", input={"stock": 1}))
    model, _ = _anthropic_model([looping, looping])
    with pytest.raises(ModelError, match="2 turns"):
        model.run(system="s", user="q", tools=(STOCK_TOOL,), handler=lambda c: {}, max_turns=2)


# --- OpenAI Responses tool loop ----------------------------------------------


def test_openai_loop_runs_function_calls():
    call = SimpleNamespace(type="function_call", call_id="c1", name="days_of_cover", arguments='{"stock": 30}')
    first = SimpleNamespace(status="completed", output=[call], output_text="",
                            usage=SimpleNamespace(input_tokens=7, output_tokens=3))
    second = SimpleNamespace(status="completed", output=[], output_text="Two days.",
                             usage=SimpleNamespace(input_tokens=9, output_tokens=4))
    responses = FakeMessages([first, second])
    model = OpenAIResponsesModel(client=SimpleNamespace(responses=responses),
                                 deployment="masar-gpt-41-mini-live", auth_mode="entra_id")

    run = model.run(system="s", user="q", tools=(STOCK_TOOL,), handler=lambda c: {"days": 2})

    assert run.text == "Two days."
    assert run.usage == TokenUsage(16, 7)
    assert responses.requests[1]["input"][-1] == {
        "type": "function_call_output", "call_id": "c1", "output": '{"days": 2}'}
