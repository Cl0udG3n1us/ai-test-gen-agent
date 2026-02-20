"""Tests for the GitHub webhook handler."""

import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from src.main import app
from src.webhook.handler import verify_signature

TEST_SECRET = "test-webhook-secret"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr("src.webhook.handler.settings.github_webhook_secret", TEST_SECRET)
    return TestClient(app)


def _sign_payload(payload: bytes, secret: str = TEST_SECRET) -> str:
    """Generate HMAC-SHA256 signature for a payload."""
    return "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()


class TestVerifySignature:
    def test_valid_signature(self):
        payload = b'{"action": "opened"}'
        secret = "test-secret"
        signature = "sha256=" + hmac.new(
            secret.encode(), payload, hashlib.sha256
        ).hexdigest()
        assert verify_signature(payload, signature, secret) is True

    def test_invalid_signature(self):
        payload = b'{"action": "opened"}'
        secret = "test-secret"
        assert verify_signature(payload, "sha256=invalid", secret) is False

    def test_missing_signature_with_secret(self):
        payload = b'{"action": "opened"}'
        assert verify_signature(payload, None, "test-secret") is False

    def test_missing_signature_no_secret(self):
        payload = b'{"action": "opened"}'
        assert verify_signature(payload, None, "") is True


class TestGitHubWebhook:
    def _make_pr_payload(self, action="opened"):
        return {
            "action": action,
            "number": 1,
            "pull_request": {
                "number": 1,
                "title": "Test PR",
                "body": "Test body",
                "state": "open",
                "user": {"login": "testuser", "id": 1},
                "head": {"ref": "feature-branch", "sha": "abc123"},
                "base": {"ref": "main", "sha": "def456"},
                "diff_url": "https://github.com/owner/repo/pull/1.diff",
                "html_url": "https://github.com/owner/repo/pull/1",
                "changed_files": 2,
                "additions": 10,
                "deletions": 5,
            },
            "repository": {
                "full_name": "owner/repo",
                "clone_url": "https://github.com/owner/repo.git",
                "default_branch": "main",
            },
            "sender": {"login": "testuser", "id": 1},
        }

    def test_ignores_non_pr_events(self, client):
        payload = b"{}"
        response = client.post(
            "/webhook/github",
            content=payload,
            headers={
                "X-GitHub-Event": "push",
                "X-Hub-Signature-256": _sign_payload(payload),
            },
        )
        assert response.status_code == 200
        assert response.json()["status"] == "ignored"

    def test_ignores_closed_action(self, client):
        payload = json.dumps(self._make_pr_payload("closed")).encode()
        response = client.post(
            "/webhook/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": _sign_payload(payload),
            },
        )
        assert response.status_code == 200
        assert response.json()["status"] == "ignored"

    def test_accepts_opened_pr(self, client, monkeypatch):
        monkeypatch.setattr(
            "src.webhook.handler.process_pull_request",
            lambda event: None,
        )
        payload = json.dumps(self._make_pr_payload("opened")).encode()
        response = client.post(
            "/webhook/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": _sign_payload(payload),
            },
        )
        assert response.status_code == 200
        assert response.json()["status"] == "accepted"

    def test_rejects_invalid_signature(self, client):
        payload = json.dumps(self._make_pr_payload("opened")).encode()
        response = client.post(
            "/webhook/github",
            content=payload,
            headers={
                "X-GitHub-Event": "pull_request",
                "X-Hub-Signature-256": "sha256=invalid",
            },
        )
        assert response.status_code == 401

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
