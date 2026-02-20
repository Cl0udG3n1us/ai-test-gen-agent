"""Sandboxed test execution."""

import asyncio
import logging
import tempfile
from pathlib import Path

from src.config import settings

logger = logging.getLogger(__name__)


async def run_tests_in_sandbox(
    test_code: str,
    language: str,
    source_code: str = "",
) -> str:
    """Run tests in an isolated temp directory subprocess.

    Returns stdout+stderr from the test run.
    """
    timeout = settings.test_execution_timeout

    with tempfile.TemporaryDirectory(prefix="testgen_") as tmpdir:
        tmp_path = Path(tmpdir)

        if language == "python":
            return await _run_python_tests(tmp_path, test_code, source_code, timeout)
        elif language in ("javascript", "typescript"):
            return await _run_js_tests(tmp_path, test_code, source_code, timeout)
        else:
            return f"error: Unsupported language: {language}"


async def _run_python_tests(
    tmp_path: Path,
    test_code: str,
    source_code: str,
    timeout: int,
) -> str:
    """Run Python tests with pytest in a temp directory."""
    if source_code:
        (tmp_path / "module_under_test.py").write_text(source_code)

    test_file = tmp_path / "test_generated.py"
    test_file.write_text(test_code)

    proc = await asyncio.create_subprocess_exec(
        "python",
        "-m",
        "pytest",
        str(test_file),
        "-v",
        "--tb=short",
        "--no-header",
        cwd=str(tmp_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        output = stdout.decode() + "\n" + stderr.decode()
        return output.strip()
    except TimeoutError:
        proc.kill()
        return "error: Test execution timed out"


async def _run_js_tests(
    tmp_path: Path,
    test_code: str,
    source_code: str,
    timeout: int,
) -> str:
    """Run JavaScript tests with a simple Node.js assertion runner."""
    if source_code:
        (tmp_path / "module_under_test.js").write_text(source_code)

    test_file = tmp_path / "test_generated.test.js"
    test_file.write_text(test_code)

    (tmp_path / "package.json").write_text('{"type": "commonjs"}')

    proc = await asyncio.create_subprocess_exec(
        "npx",
        "jest",
        str(test_file),
        "--no-cache",
        cwd=str(tmp_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        output = stdout.decode() + "\n" + stderr.decode()
        return output.strip()
    except TimeoutError:
        proc.kill()
        return "error: Test execution timed out"
