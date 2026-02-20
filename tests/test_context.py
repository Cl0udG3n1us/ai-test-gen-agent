"""Tests for GitHub context building utilities."""


from src.github.context import (
    detect_language,
    infer_test_path,
    is_test_file,
    is_testable_file,
)


class TestIsTestFile:
    def test_python_test_file(self):
        assert is_test_file("tests/test_utils.py") is True
        assert is_test_file("test_utils.py") is True

    def test_python_test_suffix(self):
        assert is_test_file("utils_test.py") is True

    def test_javascript_test_file(self):
        assert is_test_file("utils.test.js") is True
        assert is_test_file("utils.test.ts") is True

    def test_javascript_spec_file(self):
        assert is_test_file("utils.spec.js") is True
        assert is_test_file("utils.spec.tsx") is True

    def test_tests_directory(self):
        assert is_test_file("tests/conftest.py") is True
        assert is_test_file("test/helper.py") is True

    def test_dunder_tests_directory(self):
        assert is_test_file("__tests__/utils.test.js") is True

    def test_source_file_not_test(self):
        assert is_test_file("src/utils.py") is False
        assert is_test_file("lib/helpers.js") is False


class TestIsTestableFile:
    def test_python_source(self):
        assert is_testable_file("src/utils.py") is True

    def test_javascript_source(self):
        assert is_testable_file("src/helpers.js") is True
        assert is_testable_file("src/App.tsx") is True

    def test_typescript_source(self):
        assert is_testable_file("lib/service.ts") is True

    def test_test_file_not_testable(self):
        assert is_testable_file("tests/test_utils.py") is False
        assert is_testable_file("utils.test.js") is False

    def test_non_code_file(self):
        assert is_testable_file("README.md") is False
        assert is_testable_file("Dockerfile") is False
        assert is_testable_file("style.css") is False


class TestInferTestPath:
    def test_python_file(self):
        assert infer_test_path("src/utils.py") == "tests/test_utils.py"
        assert infer_test_path("src/services/auth.py") == "tests/test_auth.py"

    def test_javascript_file(self):
        assert infer_test_path("src/helpers.js") == "__tests__/helpers.test.js"

    def test_typescript_file(self):
        assert infer_test_path("lib/service.ts") == "__tests__/service.test.ts"

    def test_tsx_file(self):
        assert infer_test_path("src/App.tsx") == "__tests__/App.test.tsx"

    def test_jsx_file(self):
        assert infer_test_path("src/Component.jsx") == "__tests__/Component.test.jsx"


class TestDetectLanguage:
    def test_python(self):
        assert detect_language("foo.py") == "python"

    def test_javascript(self):
        assert detect_language("foo.js") == "javascript"
        assert detect_language("foo.jsx") == "javascript"

    def test_typescript(self):
        assert detect_language("foo.ts") == "typescript"
        assert detect_language("foo.tsx") == "typescript"

    def test_unknown(self):
        assert detect_language("foo.rs") == "unknown"
        assert detect_language("Makefile") == "unknown"
