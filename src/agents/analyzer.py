"""CodeAnalyzer Agent: Reads PR diff, identifies functions to test."""

import logging

from src.agents.client import get_agent_client
from src.github.client import PRContext

logger = logging.getLogger(__name__)

ANALYZER_INSTRUCTIONS = """You are a senior software engineer specializing in code analysis.
Your task is to analyze a Pull Request and identify functions/methods that need unit tests.

Analyze each changed file and:
1. Identify NEW or MODIFIED functions/methods that need tests
2. Determine the test framework (pytest for Python, Jest for JS/TS)
3. Note dependencies that need mocking
4. Summarize each function's purpose and signature

Focus on:
- Public functions and methods
- Functions with clear input/output contracts
- Modified functions where behavior may have changed

Skip:
- Trivial getters/setters
- __init__ with no logic
- Constants and configuration

Output your analysis as a valid JSON object matching the AnalysisResult schema:
{
  "functions_to_test": [
    {
      "name": "function_name",
      "file_path": "path/to/file.py",
      "class_name": null,
      "signature": "def function_name(arg1: str, arg2: int) -> bool",
      "docstring": "Does something useful",
      "body_summary": "Validates input, processes data, returns result",
      "dependencies": ["requests", "database"],
      "language": "python"
    }
  ],
  "project_context": "Python project using pytest with ...",
  "test_framework": "pytest",
  "skip_reason": null
}"""


def build_analyzer_prompt(pr_context: PRContext) -> str:
    """Build the prompt for the CodeAnalyzer agent from PR context."""
    sections = [
        "# Pull Request Analysis Request",
        f"**Repository:** {pr_context.repo_full_name}",
        f"**PR #{pr_context.pr_number}:** {pr_context.pr_title}",
        f"**Description:** {pr_context.pr_body or 'No description'}",
        "",
    ]

    # Changed files with diffs
    sections.append("## Changed Files\n")
    for f in pr_context.changed_files:
        sections.append(f"### {f.filename} ({f.status}, +{f.additions}/-{f.deletions})")
        sections.append(f"```diff\n{f.patch}\n```\n")

    # Full source contents
    sections.append("## Full Source Contents\n")
    for filepath, content in pr_context.source_contents.items():
        lang = "python" if filepath.endswith(".py") else "javascript"
        sections.append(f"### {filepath}")
        sections.append(f"```{lang}\n{content}\n```\n")

    # Existing tests
    if pr_context.existing_tests:
        sections.append("## Existing Tests\n")
        for filepath, content in pr_context.existing_tests.items():
            sections.append(f"### {filepath}")
            sections.append(f"```\n{content}\n```\n")

    # Project config
    if pr_context.project_config:
        sections.append("## Project Configuration\n")
        for name, content in pr_context.project_config.items():
            sections.append(f"### {name}")
            sections.append(f"```\n{content[:1000]}\n```\n")

    return "\n".join(sections)


async def run_analyzer(pr_context: PRContext) -> str:
    """Run the CodeAnalyzer agent and return its analysis as JSON string."""
    client = get_agent_client()

    agent = client.as_agent(
        name="CodeAnalyzer",
        instructions=ANALYZER_INSTRUCTIONS,
    )

    prompt = build_analyzer_prompt(pr_context)
    result = await agent.run(prompt)

    logger.info("CodeAnalyzer completed for PR #%d", pr_context.pr_number)
    return str(result)
