"""Application configuration using Pydantic Settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # FastAPI
    app_name: str = "AI Test Gen Agent"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    debug: bool = False

    # GitHub
    github_webhook_secret: str = ""
    github_token: str = ""

    # Azure OpenAI
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment: str = "gpt-4o"
    azure_ai_project_endpoint: str = ""

    # GitHub MCP Server
    github_mcp_server_url: str = ""
    use_github_mcp: bool = False

    # Validation
    enable_test_execution: bool = True
    max_retry_attempts: int = 2
    test_execution_timeout: int = 60

    # Logging
    log_level: str = "INFO"
    applicationinsights_connection_string: str = ""


settings = Settings()
