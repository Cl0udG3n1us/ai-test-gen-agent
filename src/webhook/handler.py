"""GitHub webhook handler with signature validation."""

import hashlib
import hmac
import json
import logging

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from src.config import settings
from src.webhook.models import PullRequestEvent

logger = logging.getLogger(__name__)
router = APIRouter()


def verify_signature(payload: bytes, signature: str | None, secret: str) -> bool:
    """Verify GitHub webhook signature using HMAC-SHA256."""
    if not signature or not secret:
        return not secret  # Allow if no secret configured (dev mode)
    expected = "sha256=" + hmac.new(
        secret.encode("utf-8"), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def process_pull_request(event: PullRequestEvent) -> None:
    """Process a pull request event through the agent pipeline."""
    from src.agents.pipeline import run_test_generation_pipeline

    logger.info(
        "Processing PR #%d (%s) on %s",
        event.number,
        event.action,
        event.repository.full_name,
    )
    try:
        await run_test_generation_pipeline(event)
    except Exception:
        logger.exception("Failed to process PR #%d", event.number)


@router.post("/github")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(None),
    x_github_event: str | None = Header(None),
) -> dict[str, str]:
    """Receive and validate GitHub webhook events."""
    payload = await request.body()

    if not verify_signature(payload, x_hub_signature_256, settings.github_webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    if x_github_event != "pull_request":
        return {"status": "ignored", "reason": f"Event type: {x_github_event}"}

    data = json.loads(payload)
    event = PullRequestEvent(**data)

    if event.action not in ("opened", "synchronize", "reopened"):
        return {"status": "ignored", "reason": f"Action: {event.action}"}

    # Process asynchronously to respond within GitHub's 10s timeout
    background_tasks.add_task(process_pull_request, event)

    return {"status": "accepted", "pr_number": str(event.number)}
