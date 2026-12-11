from dataclasses import dataclass
import os
from typing import Any

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.responses import Response
from opentelemetry.trace import SpanKind, StatusCode

from supplychain_copilot.observability.tracing import trace_operation


class FoundryConfigurationError(RuntimeError):
    """The project's Foundry endpoint or deployment is missing."""


@dataclass(frozen=True)
class FoundryModel:
    project_client: AIProjectClient
    client: OpenAI
    deployment: str


def read_foundry_settings() -> tuple[str, str]:
    load_dotenv()
    endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT", "").strip()
    deployment = os.getenv("FOUNDRY_MODEL_DEPLOYMENT", "").strip()
    if not endpoint or not deployment:
        raise FoundryConfigurationError(
            "Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL_DEPLOYMENT in .env"
        )
    return endpoint, deployment


def create_foundry_model() -> FoundryModel:
    endpoint, deployment = read_foundry_settings()
    project_client = AIProjectClient(
        endpoint=endpoint,
        credential=DefaultAzureCredential(),
    )
    return FoundryModel(
        project_client=project_client,
        client=project_client.get_openai_client(),
        deployment=deployment,
    )


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate vectors using the resource endpoint and Entra credentials."""
    load_dotenv()
    endpoint = os.getenv("FOUNDRY_EMBEDDING_ENDPOINT", "").strip()
    deployment = os.getenv("FOUNDRY_EMBEDDING_DEPLOYMENT", "").strip()
    if not endpoint or not deployment:
        raise FoundryConfigurationError(
            "Set FOUNDRY_EMBEDDING_ENDPOINT and FOUNDRY_EMBEDDING_DEPLOYMENT"
        )
    with trace_operation("foundry.embeddings.create", SpanKind.CLIENT):
        with DefaultAzureCredential() as credential:
            token_provider = get_bearer_token_provider(
                credential, "https://cognitiveservices.azure.com/.default"
            )
            with OpenAI(
                base_url=endpoint, api_key=token_provider, max_retries=4
            ) as client:
                result = client.embeddings.create(model=deployment, input=texts)
    return [item.embedding for item in sorted(result.data, key=lambda item: item.index)]


def generate_foundry_response(
    instructions: str,
    input_text: str | list[Any],
    max_output_tokens: int,
    **options: Any,
) -> Response:
    """Generate a response with Entra authentication and metadata-only tracing.

    options passes Responses API settings such as tools and the output format.
    """
    with trace_operation("foundry.responses.create", SpanKind.CLIENT) as span:
        model = create_foundry_model()
        span.set_attribute("gen_ai.provider.name", "azure.ai.openai")
        span.set_attribute("gen_ai.request.model", model.deployment)
        with model.project_client, model.client:
            response = model.client.responses.create(
                model=model.deployment,
                instructions=instructions,
                input=input_text,
                max_output_tokens=max_output_tokens,
                **options,
            )
        if response.status is not None:
            span.set_attribute("masar.foundry.response.status", response.status)
        if response.status != "completed":
            span.set_status(StatusCode.ERROR)
        if response.usage is not None:
            span.set_attribute("gen_ai.usage.input_tokens", response.usage.input_tokens)
            span.set_attribute(
                "gen_ai.usage.output_tokens", response.usage.output_tokens
            )
        return response
