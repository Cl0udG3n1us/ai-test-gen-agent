"""TestValidator Agent: Validates generated tests via AST parsing and execution."""

import json
import logging

from src.agents.client import get_agent_client
from src.agents.models import GenerationResult, ValidationResult
from src.config import settings
from src.validation.ast_check import validate_javascript_syntax, validate_python_syntax
from src.validation.runner import run_tests_in_sandbox

logger = logging.getLogger(__name__)

VALIDATOR_INSTRUCTIONS = """You are a test quality assurance engineer.
Your job is to review test validation results and fix any issues in the test code.

You will be given:
1. Generated test code
2. Syntax validation results
3. Test execution results (if available)

If there are issues:
- Fix missing imports
- Fix incorrect mock targets (mock where it's used, not where defined)
- Fix wrong assertion methods
- Fix incorrect async/await usage
- Fix any syntax errors

Output the final validated tests as a valid JSON object matching the ValidationResult schema:
{
  "is_valid": true,
  "validated_tests": [
    {
      "test_file_path": "tests/test_module.py",
      "source_file_path": "src/module.py",
      "test_code": "the corrected test code...",
      "language": "python",
      "scenario_count": 5
    }
  ],
  "issues_found": [],
  "issues_fixed": [],
  "execution_output": ""
}"""


async def run_validator(generation_result: str, source_contents: dict[str, str]) -> str:
    """Run validation on generated tests and use LLM to fix issues if needed."""
    # Parse the generation result
    try:
        json_str = _extract_json(generation_result)
        gen_data = json.loads(json_str)
        gen_result = GenerationResult(**gen_data)
    except (json.JSONDecodeError, Exception) as e:
        logger.warning("Could not parse generation result: %s", e)
        return json.dumps(
            ValidationResult(
                is_valid=False,
                validated_tests=[],
                issues_found=[],
                issues_fixed=[],
                execution_output=f"Failed to parse generation result: {e}",
            ).model_dump()
        )

    # Validate each generated test
    validation_details = []
    for test in gen_result.generated_tests:
        detail = {"test": test.model_dump(), "syntax": "", "execution": ""}

        # Syntax check
        if test.language == "python":
            detail["syntax"] = validate_python_syntax(test.test_code)
        elif test.language in ("javascript", "typescript"):
            detail["syntax"] = validate_javascript_syntax(test.test_code)

        # Execution check
        if settings.enable_test_execution and detail["syntax"].startswith("valid"):
            source_code = source_contents.get(test.source_file_path, "")
            detail["execution"] = await run_tests_in_sandbox(
                test.test_code, test.language, source_code
            )

        validation_details.append(detail)

    # Check if all passed
    all_valid = all(
        d["syntax"].startswith("valid")
        and ("PASSED" in d.get("execution", "") or not d.get("execution"))
        for d in validation_details
    )

    if all_valid:
        # All tests are valid, return directly without LLM call
        return json.dumps(
            ValidationResult(
                is_valid=True,
                validated_tests=gen_result.generated_tests,
                issues_found=[],
                issues_fixed=[],
                execution_output="\n".join(d.get("execution", "") for d in validation_details),
            ).model_dump()
        )

    # Some tests have issues — use LLM to fix them
    logger.info("Some tests have issues, using LLM to fix")
    client = get_agent_client()
    agent = client.as_agent(
        name="TestValidator",
        instructions=VALIDATOR_INSTRUCTIONS,
    )

    prompt = (
        "The following generated tests have validation issues. "
        "Please fix them and output the corrected tests.\n\n"
    )
    for detail in validation_details:
        prompt += f"### Test: {detail['test']['test_file_path']}\n"
        prompt += f"**Syntax check:** {detail['syntax']}\n"
        prompt += f"**Execution result:** {detail.get('execution', 'N/A')}\n"
        prompt += f"**Code:**\n```\n{detail['test']['test_code']}\n```\n\n"

    result = await agent.run(prompt)
    logger.info("TestValidator completed")
    return str(result)


def _extract_json(text: str) -> str:
    """Extract JSON from text that may contain markdown code blocks."""
    # Try to find JSON in code blocks
    if "```json" in text:
        start = text.index("```json") + 7
        end = text.index("```", start)
        return text[start:end].strip()
    if "```" in text:
        start = text.index("```") + 3
        end = text.index("```", start)
        return text[start:end].strip()
    # Try the raw text
    return text.strip()
