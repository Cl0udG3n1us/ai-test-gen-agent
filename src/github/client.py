"""GitHub API client wrapper using PyGithub."""

import logging
from dataclasses import dataclass, field

from github.PullRequest import PullRequest
from github.Repository import Repository

from github import Github, GithubException
from src.config import settings

logger = logging.getLogger(__name__)


@dataclass
class PRFile:
    """Represents a file changed in a PR."""

    filename: str
    status: str  # added, modified, removed, renamed
    patch: str  # unified diff
    additions: int
    deletions: int


@dataclass
class PRContext:
    """Full context for a pull request."""

    repo_full_name: str
    pr_number: int
    pr_title: str
    pr_body: str
    base_branch: str
    head_branch: str
    head_sha: str
    changed_files: list[PRFile] = field(default_factory=list)
    source_contents: dict[str, str] = field(default_factory=dict)
    existing_tests: dict[str, str] = field(default_factory=dict)
    project_config: dict[str, str] = field(default_factory=dict)


class GitHubClient:
    """Wrapper around PyGithub for PR-related operations."""

    def __init__(self, token: str | None = None) -> None:
        self._gh = Github(token or settings.github_token)

    def get_repo(self, full_name: str) -> Repository:
        return self._gh.get_repo(full_name)

    def get_pr(self, repo_full_name: str, pr_number: int) -> PullRequest:
        repo = self.get_repo(repo_full_name)
        return repo.get_pull(pr_number)

    def get_pr_files(self, repo_full_name: str, pr_number: int) -> list[PRFile]:
        """Get the list of files changed in a PR."""
        pr = self.get_pr(repo_full_name, pr_number)
        files = []
        for f in pr.get_files():
            files.append(
                PRFile(
                    filename=f.filename,
                    status=f.status,
                    patch=f.patch or "",
                    additions=f.additions,
                    deletions=f.deletions,
                )
            )
        return files

    def get_file_content(self, repo_full_name: str, path: str, ref: str) -> str:
        """Get the content of a file at a specific ref (branch/sha)."""
        repo = self.get_repo(repo_full_name)
        try:
            content = repo.get_contents(path, ref=ref)
            if isinstance(content, list):
                return ""
            return content.decoded_content.decode("utf-8")
        except GithubException as e:
            logger.debug("Could not fetch %s at %s: %s", path, ref, e)
            return ""

    def post_pr_comment(self, repo_full_name: str, pr_number: int, body: str) -> None:
        """Post a comment on a PR."""
        pr = self.get_pr(repo_full_name, pr_number)
        pr.create_issue_comment(body)
        logger.info("Posted comment on %s PR #%d", repo_full_name, pr_number)

    def create_branch_and_commit_tests(
        self,
        repo_full_name: str,
        base_branch: str,
        tests: list[dict[str, str]],
        pr_number: int,
    ) -> str | None:
        """Create a branch and commit generated tests.

        Args:
            tests: List of dicts with 'path' and 'content' keys.

        Returns the branch name if successful, None otherwise.
        """
        repo = self.get_repo(repo_full_name)
        branch_name = f"ai-tests/pr-{pr_number}"

        try:
            base_ref = repo.get_git_ref(f"heads/{base_branch}")
            repo.create_git_ref(f"refs/heads/{branch_name}", base_ref.object.sha)
        except GithubException:
            pass  # Branch may already exist

        for test_file in tests:
            try:
                existing = repo.get_contents(test_file["path"], ref=branch_name)
                if isinstance(existing, list):
                    continue
                repo.update_file(
                    test_file["path"],
                    f"Update AI-generated tests for PR #{pr_number}",
                    test_file["content"],
                    existing.sha,
                    branch=branch_name,
                )
            except GithubException:
                repo.create_file(
                    test_file["path"],
                    f"Add AI-generated tests for PR #{pr_number}",
                    test_file["content"],
                    branch=branch_name,
                )

        return branch_name
