"""Structured data models for inter-agent communication."""

from pydantic import BaseModel, Field


class FunctionToTest(BaseModel):
    """A function or method identified for test generation."""

    name: str = Field(description="Function or method name")
    file_path: str = Field(description="Path to the source file")
    class_name: str | None = Field(default=None, description="Enclosing class name, if any")
    signature: str = Field(description="Full function signature")
    docstring: str | None = Field(default=None, description="Function docstring")
    body_summary: str = Field(description="Brief summary of what the function does")
    dependencies: list[str] = Field(default_factory=list, description="External dependencies to mock")
    language: str = Field(description="Programming language: python, javascript, typescript")


class AnalysisResult(BaseModel):
    """Output of the CodeAnalyzer agent."""

    functions_to_test: list[FunctionToTest] = Field(description="Functions identified for testing")
    project_context: str = Field(description="Summary of project setup and conventions")
    test_framework: str = Field(description="Detected test framework: pytest, jest, etc.")
    skip_reason: str | None = Field(default=None, description="If set, skip test generation")


class TestScenario(BaseModel):
    """A single test scenario."""

    name: str = Field(description="Test function name, e.g., test_add_positive_numbers")
    description: str = Field(description="What this test verifies")
    input_data: str = Field(description="Description of input data or fixture")
    expected_behavior: str = Field(description="Expected result or assertion")
    test_type: str = Field(description="unit, edge_case, error_handling, integration")
    mocks_needed: list[str] = Field(default_factory=list, description="What needs to be mocked")


class TestPlan(BaseModel):
    """Test plan for a single function."""

    target_function: str = Field(description="The function being tested")
    file_path: str = Field(description="Source file path")
    test_file_path: str = Field(description="Where the test file should go")
    language: str = Field(description="python, javascript, typescript")
    scenarios: list[TestScenario] = Field(description="List of test scenarios to generate")
    imports_needed: list[str] = Field(default_factory=list, description="Import statements needed")
    fixtures_needed: list[str] = Field(default_factory=list, description="Fixtures or setup blocks needed")


class TestPlanResult(BaseModel):
    """Collection of test plans for all functions."""

    plans: list[TestPlan] = Field(description="Test plans for each function")


class GeneratedTest(BaseModel):
    """A single generated test file."""

    test_file_path: str = Field(description="Path for the test file")
    source_file_path: str = Field(description="Path of the source file being tested")
    test_code: str = Field(description="Complete test file content")
    language: str = Field(description="python, javascript, typescript")
    scenario_count: int = Field(description="Number of test scenarios included")


class GenerationResult(BaseModel):
    """Output of the TestGenerator agent."""

    generated_tests: list[GeneratedTest] = Field(description="All generated test files")


class ValidationIssue(BaseModel):
    """A problem found during validation."""

    file_path: str
    issue_type: str  # syntax_error, import_error, assertion_error, runtime_error
    message: str
    line_number: int | None = None


class ValidationResult(BaseModel):
    """Output of the TestValidator agent."""

    is_valid: bool = Field(description="Whether all tests passed validation")
    validated_tests: list[GeneratedTest] = Field(description="Tests after any fixes")
    issues_found: list[ValidationIssue | str] = Field(default_factory=list)
    issues_fixed: list[str] = Field(default_factory=list, description="Issues that were auto-fixed")
    execution_output: str = Field(default="", description="stdout/stderr from test execution")
