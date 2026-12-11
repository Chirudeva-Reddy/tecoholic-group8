"""Smoke-test the configured Foundry deployment without printing any secret.

Usage: python scripts/check_foundry_connection.py
"""

import json

from supplychain_copilot.config import get_settings
from supplychain_copilot.llm.gateway import create_chat_model


def main() -> None:
    settings = get_settings()
    print(json.dumps(settings.status(), indent=2))
    model = create_chat_model(settings)
    run = model.run(
        system="You are a connectivity check.",
        user="Reply with exactly: Foundry connection successful.",
        max_tokens=2000,
    )
    print(run.text)
    print(json.dumps({
        "deployment": run.deployment, "auth_mode": run.auth_mode,
        "latency_ms": run.latency_ms, "input_tokens": run.usage.input_tokens,
        "output_tokens": run.usage.output_tokens, "cost_usd": run.cost_usd,
    }, indent=2))


if __name__ == "__main__":
    main()
