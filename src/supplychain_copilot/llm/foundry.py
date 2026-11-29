from dataclasses import dataclass
import os

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from openai import OpenAI


@dataclass(frozen=True)
class FoundryModel:
    project_client: AIProjectClient
    client: OpenAI
    deployment: str


def create_foundry_model() -> FoundryModel:
    load_dotenv()

    endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
    deployment = os.getenv("FOUNDRY_MODEL_DEPLOYMENT")
    if not endpoint or not deployment:
        raise RuntimeError(
            "Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL_DEPLOYMENT in .env"
        )

    project_client = AIProjectClient(
        endpoint=endpoint,
        credential=DefaultAzureCredential(),
    )
    return FoundryModel(
        project_client=project_client,
        client=project_client.get_openai_client(),
        deployment=deployment,
    )