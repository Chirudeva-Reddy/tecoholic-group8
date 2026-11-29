from supplychain_copilot.llm.foundry import create_foundry_model


def main() -> None:
    model = create_foundry_model()
    response = model.client.responses.create(
        model=model.deployment,
        input="Reply with exactly: Foundry connection successful.",
    )
    print(response.output_text)


if __name__ == "__main__":
    main()