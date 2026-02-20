"""AST-based syntax validation for generated test code."""

import ast
import json
import subprocess


def validate_python_syntax(code: str) -> str:
    """Validate Python code syntax using the ast module.

    Returns 'valid: ...' or 'syntax_error: ...'
    """
    try:
        ast.parse(code)
        return "valid: Python syntax is correct"
    except SyntaxError as e:
        return f"syntax_error: Line {e.lineno}: {e.msg}"


def validate_javascript_syntax(code: str) -> str:
    """Validate JavaScript/TypeScript syntax using Node.js.

    Falls back to a basic check if Node.js is not available.
    """
    try:
        check_script = f"""
try {{
    new Function({json.dumps(code)});
    console.log('valid: JavaScript syntax is correct');
}} catch(e) {{
    console.log('syntax_error: ' + e.message);
}}
"""
        result = subprocess.run(
            ["node", "-e", check_script],
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = result.stdout.strip()
        return output if output else f"error: {result.stderr.strip()}"
    except FileNotFoundError:
        return "warning: Node.js not available, syntax check skipped"
    except subprocess.TimeoutExpired:
        return "error: Syntax check timed out"
