"""Pydantic models for GitHub webhook payloads."""

from pydantic import BaseModel


class GitHubUser(BaseModel):
    login: str
    id: int


class GitHubRepo(BaseModel):
    full_name: str
    clone_url: str
    default_branch: str


class GitHubBranch(BaseModel):
    ref: str
    sha: str


class GitHubPullRequest(BaseModel):
    number: int
    title: str
    body: str | None = None
    state: str
    user: GitHubUser
    head: GitHubBranch
    base: GitHubBranch
    diff_url: str
    html_url: str
    changed_files: int = 0
    additions: int = 0
    deletions: int = 0


class PullRequestEvent(BaseModel):
    action: str  # opened, synchronize, reopened
    number: int
    pull_request: GitHubPullRequest
    repository: GitHubRepo
    sender: GitHubUser
