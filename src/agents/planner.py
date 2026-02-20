"""TestPlanner Agent: Creates detailed test plans with scenarios and edge cases."""

import logging

from src.agents.client import get_agent_client

logger = logging.getLogger(__name__)

PLANNER_INSTRUCTIONS = """You are an expert test architect who designs comprehensive test plans.

Given an analysis of functions to test, create a detailed test plan for each function.

For each function, design test scenarios covering:
1. **Happy path** - Normal expected usage with typical inputs
2. **Edge cases** - Boundary values, empty inputs, None/null, max/min values
3. **Error handling** - Invalid inputs, exceptions, error conditions
4. **Integration points** - How the function interacts with dependencies (what to mock)

For Python (pytest):
- Use test_ prefix naming convention
- Use @pytest.mark.parametrize for multiple inputs
- Use unittest.mock for mocking (patch, MagicMock)

For JavaScript/TypeScript (Jest):
- Use describe/it blocks
- Use jest.mock for module mocking
- Use beforeEach/afterEach for setup/teardown

Output your test plan as a valid JSON object matching the TestPlanResult schema:
{
  "plans": [
    {
      "target_function": "function_name",
      "file_path": "path/to/source.py",
      "test_file_path": "tests/test_source.py",
      "language": "python",
      "scenarios": [
        {
          "name": "test_function_name_with_valid_input",
          "description": "Verify function returns correct result for valid input",
          "input_data": "arg1='hello', arg2=42",
          "expected_behavior": "Returns True",
          "test_type": "unit",
          "mocks_needed": []
        }
      ],
      "imports_needed": ["from src.module import function_name"],
      "fixtures_needed": []
    }
  ]
}"""


async def run_planner(analysis_result: str) -> str:
    """Run the TestPlanner agent given the CodeAnalyzer's output."""
    client = get_agent_client()

    agent = client.as_agent(
        name="TestPlanner",
        instructions=PLANNER_INSTRUCTIONS,
    )

    prompt = (
        "Based on the following code analysis, create a detailed test plan "
        "for each identified function.\n\n"
        f"{analysis_result}"
    )

    result = await agent.run(prompt)

    logger.info("TestPlanner completed")
    return str(result)
