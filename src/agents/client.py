"""Factory for creating Azure OpenAI chat clients for agents."""

import logging

from src.config import settings

logger = logging.getLogger(__name__)


def get_agent_client():
    """Create an agent client using the Microsoft Agent Framework.

    Uses AzureOpenAIChatClient with the Chat Completions API for broad
    Azure OpenAI endpoint compatibility.

    Returns a client that can create agents via .as_agent().
    """
    from agent_framework.azure import AzureOpenAIChatClient

    if settings.azure_openai_api_key:
        return AzureOpenAIChatClient(
            api_key=settings.azure_openai_api_key,
            endpoint=settings.azure_openai_endpoint,
            deployment_name=settings.azure_openai_deployment,
        )

    from azure.identity import AzureCliCredential, DefaultAzureCredential

    credential = AzureCliCredential() if settings.debug else DefaultAzureCredential()

    return AzureOpenAIChatClient(
        endpoint=settings.azure_openai_endpoint,
        deployment_name=settings.azure_openai_deployment,
        credential=credential,
    )
