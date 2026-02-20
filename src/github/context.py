"""Build rich context from a PR for agent consumption."""

import logging
import re
from pathlib import PurePosixPath

from src.github.client import GitHubClient, PRContext
from src.webhook.models import PullRequestEvent

logger = logging.getLogger(__name__)

TESTABLE_EXTENSIONS = {".py", ".js", ".ts", ".jsx", ".tsx"}

TEST_FILE_PATTERNS = [
    r"^tests?/",
    r"test_.*\.py$",
    r".*_test\.py$",
    r".*\.test\.[jt]sx?$",
    r".*\.spec\.[jt]sx?$",
    r"__tests__/",
]


def is_test_file(filename: str) -> bool:
    """Check if a file is a test file."""
    return any(re.search(pattern, filename) for pattern in TEST_FILE_PATTERNS)


def is_testable_file(filename: str) -> bool:
    """Check if a file is a source file we can generate tests for."""
    ext = PurePosixPath(filename).suffix
    return ext in TESTABLE_EXTENSIONS and not is_test_file(filename)


def infer_test_path(source_path: str) -> str:
    """Infer the conventional test file path for a source file.

    Examples:
        src/utils/math.py       -> tests/test_math.py
        lib/helpers.js          -> __tests__/helpers.test.js
        src/components/App.tsx  -> __tests__/App.test.tsx
    """
    p = PurePosixPath(source_path)
    ext = p.suffix

    if ext == ".py":
        return f"tests/test_{p.stem}.py"
    elif ext in (".js", ".jsx", ".ts", ".tsx"):
        return f"__tests__/{p.stem}.test{ext}"
    return f"tests/test_{p.stem}{ext}"


def detect_language(filename: str) -> str:
    """Detect programming language from file extension."""
    ext = PurePosixPath(filename).suffix
    lang_map = {
        ".py": "python",
        ".js": "javascript",
        ".jsx": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
    }
    return lang_map.get(ext, "unknown")


async def build_pr_context(event: PullRequestEvent) -> PRContext:
    """Build complete PR context for the agent pipeline."""
    client = GitHubClient()
    repo_name = event.repository.full_name
    pr_number = event.number
    head_sha = event.pull_request.head.sha
    head_ref = event.pull_request.head.ref
    base_ref = event.pull_request.base.ref

    # Get changed files
    changed_files = client.get_pr_files(repo_name, pr_number)

    # Filter to testable source files only
    testable_files = [f for f in changed_files if is_testable_file(f.filename)]
    logger.info(
        "PR #%d: %d changed files, %d testable",
        pr_number,
        len(changed_files),
        len(testable_files),
    )

    # Fetch full source content
    source_contents: dict[str, str] = {}
    for f in testable_files:
        content = client.get_file_content(repo_name, f.filename, head_ref)
        if content:
            source_contents[f.filename] = content

    # Check for existing tests
    existing_tests: dict[str, str] = {}
    for f in testable_files:
        test_path = infer_test_path(f.filename)
        test_content = client.get_file_content(repo_name, test_path, head_ref)
        if test_content:
            existing_tests[test_path] = test_content

    # Fetch project config files
    project_config: dict[str, str] = {}
    config_files = [
        "pyproject.toml",
        "setup.cfg",
        "pytest.ini",
        "conftest.py",
        "package.json",
        "tsconfig.json",
        "jest.config.js",
        "jest.config.ts",
    ]
    for config_file in config_files:
        content = client.get_file_content(repo_name, config_file, head_ref)
        if content:
            project_config[config_file] = content

    return PRContext(
        repo_full_name=repo_name,
        pr_number=pr_number,
        pr_title=event.pull_request.title,
        pr_body=event.pull_request.body or "",
        base_branch=base_ref,
        head_branch=head_ref,
        head_sha=head_sha,
        changed_files=testable_files,
        source_contents=source_contents,
        existing_tests=existing_tests,
        project_config=project_config,
    )
