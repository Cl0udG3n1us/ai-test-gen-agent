"""TestGenerator Agent: Generates actual test code from test plans."""

import logging

from src.agents.client import get_agent_client

logger = logging.getLogger(__name__)

GENERATOR_INSTRUCTIONS = """You are an expert test developer who writes high-quality test code.

Given a detailed test plan, generate complete, runnable test files.

Rules for Python (pytest):
- Include all necessary imports at the top
- Use `from unittest.mock import patch, MagicMock` for mocking
- Use `@pytest.mark.parametrize` for testing multiple inputs
- Use descriptive test names: `test_<function>_<scenario>`
- Use `assert` statements (not self.assertEqual)
- Handle async functions with `@pytest.mark.asyncio` if needed
- Group related tests in classes when there are many

Rules for JavaScript/TypeScript (Jest):
- Use `describe` blocks for grouping by function
- Use clear `it('should ...')` descriptions
- Use `jest.mock()` for module mocking
- Use `expect().toBe()`, `expect().toThrow()`, etc.
- Handle async with `async/await`

General rules:
- Generate COMPLETE, RUNNABLE test files (not snippets)
- Include ALL imports needed
- Tests must be deterministic (no random, no network calls, no file I/O)
- Mock ALL external dependencies
- Each test should test ONE thing
- Use meaningful variable names and test data

Output your generated tests as a valid JSON object matching the GenerationResult schema:
{
  "generated_tests": [
    {
      "test_file_path": "tests/test_module.py",
      "source_file_path": "src/module.py",
      "test_code": "import pytest\\nfrom unittest.mock import patch, MagicMock\\n...",
      "language": "python",
      "scenario_count": 5
    }
  ]
}"""


async def run_generator(test_plan: str) -> str:
    """Run the TestGenerator agent given the TestPlanner's output."""
    client = get_agent_client()

    agent = client.as_agent(
        name="TestGenerator",
        instructions=GENERATOR_INSTRUCTIONS,
    )

    prompt = (
        "Generate complete, runnable test files based on the following test plan.\n\n"
        f"{test_plan}"
    )

    result = await agent.run(prompt)

    logger.info("TestGenerator completed")
    return str(result)
