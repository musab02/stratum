"""Stripe billing routes."""

from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException, Request

from api.deps import get_current_user, get_store
from stratum.billing import STRIPE_WEBHOOK_SECRET, create_checkout_session, stripe_enabled, verify_webhook
from stratum.models import EngagementStatus, EngagementTier, UserOut
from stratum.packages import list_packages
from stratum.store import StratumStore

router = APIRouter(prefix="/api/billing", tags=["billing"])


@router.get("/packages")
async def packages():
    return [p.model_dump() for p in list_packages()]


@router.get("/status")
async def billing_status():
    return {"stripe_enabled": stripe_enabled(), "demo_mode": not stripe_enabled()}


@router.post("/checkout")
async def checkout(
    tier: EngagementTier,
    mode: str = "setup",
    engagement_id: str | None = None,
    user: UserOut = Depends(get_current_user),
):
    base = os.getenv("STRATUM_PUBLIC_URL", "http://127.0.0.1:8090")
    try:
        session = create_checkout_session(
            tier=tier,
            customer_email=user.email,
            success_url=f"{base}/portal?checkout=success",
            cancel_url=f"{base}/portal?checkout=cancel",
            engagement_id=engagement_id,
            mode=mode,
        )
        return session
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/webhook")
async def stripe_webhook(request: Request, store: StratumStore = Depends(get_store)):
    if not stripe_enabled() or not STRIPE_WEBHOOK_SECRET:
        raise HTTPException(400, "Webhooks not configured")
    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    try:
        event = verify_webhook(payload, sig)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        meta = session.get("metadata", {})
        engagement_id = meta.get("engagement_id")
        if engagement_id:
            store.update_engagement_stripe(
                engagement_id,
                customer_id=session.get("customer"),
                subscription_id=session.get("subscription"),
                status=EngagementStatus.ACTIVE_RETAINER,
            )
    return {"received": True}
