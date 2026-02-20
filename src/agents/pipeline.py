"""Agent pipeline orchestration using Microsoft Agent Framework."""

import json
import logging

from src.agents.analyzer import run_analyzer
from src.agents.formatter import format_pr_comment
from src.agents.generator import run_generator
from src.agents.models import ValidationResult
from src.agents.planner import run_planner
from src.agents.validator import run_validator
from src.github.client import GitHubClient, PRContext
from src.github.context import build_pr_context
from src.webhook.models import PullRequestEvent

logger = logging.getLogger(__name__)


async def run_test_generation_pipeline(event: PullRequestEvent) -> None:
    """Run the full test generation pipeline for a PR event.

    Sequential workflow:
    1. Build PR context (fetch diff, source, existing tests, config)
    2. CodeAnalyzer agent - identifies functions to test
    3. TestPlanner agent - creates detailed test scenarios
    4. TestGenerator agent - writes actual test code
    5. TestValidator - validates syntax + execution, fixes issues
    6. Post results as PR comment
    """
    logger.info("Starting pipeline for %s PR #%d", event.repository.full_name, event.number)

    # Step 1: Build PR context
    pr_context = await build_pr_context(event)

    if not pr_context.changed_files:
        logger.info("No testable files in PR #%d, skipping", event.number)
        client = GitHubClient()
        client.post_pr_comment(
            pr_context.repo_full_name,
            pr_context.pr_number,
            "**AI Test Gen Agent**: No testable source files found in this PR. "
            "Currently supports: Python (.py), JavaScript (.js/.jsx), TypeScript (.ts/.tsx).",
        )
        return

    logger.info(
        "Found %d testable files: %s",
        len(pr_context.changed_files),
        [f.filename for f in pr_context.changed_files],
    )

    # Step 2: CodeAnalyzer
    logger.info("Step 2/5: Running CodeAnalyzer...")
    analysis_result = await run_analyzer(pr_context)
    logger.info("CodeAnalyzer output: %s", analysis_result[:200])

    # Step 3: TestPlanner
    logger.info("Step 3/5: Running TestPlanner...")
    test_plan = await run_planner(analysis_result)
    logger.info("TestPlanner output: %s", test_plan[:200])

    # Step 4: TestGenerator
    logger.info("Step 4/5: Running TestGenerator...")
    generation_result = await run_generator(test_plan)
    logger.info("TestGenerator output: %s", generation_result[:200])

    # Step 5: TestValidator
    logger.info("Step 5/5: Running TestValidator...")
    validation_result = await run_validator(generation_result, pr_context.source_contents)
    logger.info("TestValidator output: %s", validation_result[:200])

    # Step 6: Post results to PR
    logger.info("Posting results to PR #%d...", event.number)
    await post_results_to_pr(pr_context, validation_result)
    logger.info("Pipeline complete for PR #%d", event.number)


async def post_results_to_pr(pr_context: PRContext, validator_output: str) -> None:
    """Format and post results to the GitHub PR."""
    comment_body = format_pr_comment(validator_output, pr_context)

    client = GitHubClient()
    client.post_pr_comment(pr_context.repo_full_name, pr_context.pr_number, comment_body)

    # Optionally commit tests to a branch
    try:
        json_str = _extract_json(validator_output)
        data = json.loads(json_str)
        result = ValidationResult(**data)
        if result.is_valid and result.validated_tests:
            tests_to_commit = [
                {"path": t.test_file_path, "content": t.test_code}
                for t in result.validated_tests
            ]
            branch = client.create_branch_and_commit_tests(
                pr_context.repo_full_name,
                pr_context.head_branch,
                tests_to_commit,
                pr_context.pr_number,
            )
            if branch:
                logger.info("Committed tests to branch: %s", branch)
    except Exception:
        logger.debug("Could not auto-commit tests", exc_info=True)


def _extract_json(text: str) -> str:
    """Extract JSON from text that may contain markdown code blocks."""
    if "```json" in text:
        start = text.index("```json") + 7
        end = text.index("```", start)
        return text[start:end].strip()
    if "```" in text:
        start = text.index("```") + 3
        end = text.index("```", start)
        return text[start:end].strip()
    return text.strip()
