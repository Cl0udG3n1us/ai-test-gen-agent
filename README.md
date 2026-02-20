# AI Test Generation Agent

An AI-powered agent that automatically generates unit tests for code changes in GitHub Pull Requests. Built with **Microsoft Agent Framework**, deployed on **Azure Container Apps**, and integrated with **GitHub** via webhooks and MCP.

## How It Works

When a Pull Request is created or updated, the agent:

1. **Analyzes** the PR diff to identify new/modified functions
2. **Plans** comprehensive test scenarios (happy path, edge cases, error handling)
3. **Generates** complete, runnable test code (pytest for Python, Jest for JS/TS)
4. **Validates** the tests via AST parsing and sandboxed execution
5. **Posts** results as a rich PR comment with collapsible test code

## Architecture

```mermaid
flowchart TB
    subgraph GitHub
        PR[Pull Request<br/>opened / synchronize]
        Comment[PR Comment<br/>with generated tests]
    end

    subgraph Azure Container Apps
        Webhook[FastAPI Webhook Handler<br/>HMAC-SHA256 validation]
        Context[Context Builder<br/>PyGithub]

        subgraph Microsoft Agent Framework
            A1[CodeAnalyzer Agent<br/>Identify functions to test]
            A2[TestPlanner Agent<br/>Design test scenarios]
            A3[TestGenerator Agent<br/>Write test code]
            A4[TestValidator Agent<br/>AST check + execution]
        end

        Formatter[Result Formatter<br/>Rich Markdown]
    end

    subgraph Azure Services
        Foundry[Microsoft Foundry<br/>Azure OpenAI GPT-4o]
        KV[Azure Key Vault<br/>Secrets]
        ACR[Azure Container Registry]
    end

    PR -->|webhook| Webhook
    Webhook --> Context
    Context --> A1
    A1 --> A2
    A2 --> A3
    A3 --> A4
    A4 --> Formatter
    Formatter --> Comment

    A1 & A2 & A3 & A4 -->|LLM calls| Foundry
    Webhook -->|secrets| KV
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Agent Framework | Microsoft Agent Framework (`agent-framework[azure-ai]`) |
| LLM | Azure OpenAI GPT-4o via Microsoft Foundry |
| Web Server | FastAPI + uvicorn |
| GitHub Integration | PyGithub + GitHub MCP Server |
| Deployment | Azure Container Apps |
| Secrets | Azure Key Vault |
| Infrastructure | Bicep (IaC) |
| CI/CD | GitHub Actions |
| Language | Python 3.12 |

## Hero Technologies

- **Microsoft Agent Framework** - 4-agent sequential workflow for code analysis, test planning, generation, and validation
- **Microsoft Foundry** - Azure OpenAI GPT-4o model access for all agent LLM calls
- **Azure MCP** - GitHub MCP Server integration for repository file access
- **GitHub Copilot Agent Mode** - Used during development of this project

## Project Structure

```
src/
├── main.py              # FastAPI app entry point
├── config.py            # Environment configuration
├── webhook/
│   ├── handler.py       # GitHub webhook endpoint
│   └── models.py        # Webhook payload models
├── agents/
│   ├── analyzer.py      # CodeAnalyzer agent
│   ├── planner.py       # TestPlanner agent
│   ├── generator.py     # TestGenerator agent
│   ├── validator.py     # TestValidator agent
│   ├── pipeline.py      # Sequential workflow orchestration
│   ├── models.py        # Inter-agent data models
│   ├── formatter.py     # PR comment formatter
│   └── client.py        # Azure OpenAI client factory
├── github/
│   ├── client.py        # PyGithub wrapper
│   └── context.py       # PR context builder
└── validation/
    ├── ast_check.py     # Syntax validation
    └── runner.py        # Sandboxed test execution
```

## Setup

### Prerequisites

- Python 3.12+
- Azure subscription with:
  - Azure OpenAI resource (GPT-4o deployment)
  - Azure AI Foundry project
- GitHub Personal Access Token

### Local Development

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/ai-test-gen-agent.git
cd ai-test-gen-agent

# Install dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Run the server
uvicorn src.main:app --reload --port 8000

# In another terminal, expose via ngrok for webhook testing
ngrok http 8000
```

### Configure GitHub Webhook

1. Go to your test repository Settings > Webhooks > Add webhook
2. Set Payload URL to `https://YOUR_NGROK_URL/webhook/github`
3. Set Content type to `application/json`
4. Set Secret to match your `GITHUB_WEBHOOK_SECRET`
5. Select "Pull requests" event
6. Save

### Run Tests

```bash
pytest tests/ -v --cov=src
```

### Deploy to Azure

```bash
# Login to Azure
az login

# Create resource group
az group create --name ai-test-gen-rg --location eastus

# Deploy infrastructure
az deployment group create \
  --resource-group ai-test-gen-rg \
  --template-file infra/main.bicep \
  --parameters environmentName=aitestgen \
    containerImage=YOUR_ACR.azurecr.io/ai-test-gen-agent:latest \
    acrLoginServer=YOUR_ACR.azurecr.io \
    acrUsername=YOUR_ACR_USER \
    acrPassword=YOUR_ACR_PASS \
    githubWebhookSecret=YOUR_SECRET \
    githubToken=YOUR_GITHUB_TOKEN \
    azureOpenAIEndpoint=YOUR_OPENAI_ENDPOINT \
    azureAIProjectEndpoint=YOUR_PROJECT_ENDPOINT
```

## Supported Languages

| Language | Test Framework | Status |
|----------|---------------|--------|
| Python | pytest | Supported |
| JavaScript | Jest | Supported |
| TypeScript | Jest | Supported |

## How the Agent Pipeline Works

### 1. CodeAnalyzer Agent
Receives the PR diff and full source files. Uses the LLM to identify functions/methods that need testing, their signatures, dependencies, and what the code does.

### 2. TestPlanner Agent
Takes the analysis and creates a structured test plan: specific scenarios for each function including happy paths, edge cases, error handling, and what to mock.

### 3. TestGenerator Agent
Converts the test plan into complete, runnable test files with all imports, proper mocking, descriptive names, and meaningful assertions.

### 4. TestValidator Agent
Validates generated tests through:
- **AST parsing** - catches syntax errors before execution
- **Sandboxed execution** - runs tests in a temp directory with pytest/jest
- **Auto-fix** - uses LLM to fix issues and retries (up to 2 times)

## License

MIT
