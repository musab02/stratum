"""Stripe billing integration for setup fees and monthly retainers."""

from __future__ import annotations

import os
from typing import Any

from stratum.models import EngagementTier
from stratum.packages import get_package

STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

# Optional Stripe Price IDs per tier (setup + monthly)
STRIPE_PRICE_IDS: dict[str, dict[str, str]] = {
    "starter": {
        "setup": os.getenv("STRIPE_PRICE_STARTER_SETUP", ""),
        "monthly": os.getenv("STRIPE_PRICE_STARTER_MONTHLY", ""),
    },
    "growth": {
        "setup": os.getenv("STRIPE_PRICE_GROWTH_SETUP", ""),
        "monthly": os.getenv("STRIPE_PRICE_GROWTH_MONTHLY", ""),
    },
    "enterprise": {
        "setup": os.getenv("STRIPE_PRICE_ENTERPRISE_SETUP", ""),
        "monthly": os.getenv("STRIPE_PRICE_ENTERPRISE_MONTHLY", ""),
    },
}


def stripe_enabled() -> bool:
    return bool(STRIPE_SECRET_KEY)


def _stripe():
    import stripe

    stripe.api_key = STRIPE_SECRET_KEY
    return stripe


def create_checkout_session(
    *,
    tier: EngagementTier,
    customer_email: str,
    success_url: str,
    cancel_url: str,
    engagement_id: str | None = None,
    mode: str = "setup",
) -> dict[str, Any]:
    """Create a Stripe Checkout session for setup fee or monthly retainer."""
    if not stripe_enabled():
        pkg = get_package(tier)
        amount = pkg.setup_fee_usd if mode == "setup" else pkg.monthly_retainer_usd
        if amount <= 0 and mode == "monthly":
            raise ValueError(f"Tier {tier.value} has no monthly retainer")
        return {
            "id": f"demo_checkout_{tier.value}_{mode}",
            "url": success_url,
            "demo_mode": True,
            "amount_usd": amount,
            "tier": tier.value,
            "mode": mode,
        }

    stripe = _stripe()
    pkg = get_package(tier)
    prices = STRIPE_PRICE_IDS.get(tier.value, {})
    price_id = prices.get("setup" if mode == "setup" else "monthly")

    line_items: list[dict[str, Any]] = []
    if price_id:
        line_items.append({"price": price_id, "quantity": 1})
    else:
        amount = pkg.setup_fee_usd if mode == "setup" else pkg.monthly_retainer_usd
        if amount <= 0:
            raise ValueError(f"No price configured for {tier.value} {mode}")
        line_items.append(
            {
                "price_data": {
                    "currency": "usd",
                    "unit_amount": amount * 100,
                    "product_data": {
                        "name": f"Stratum {pkg.name} — {mode.replace('_', ' ').title()}",
                        "description": pkg.description,
                    },
                },
                "quantity": 1,
            }
        )

    session = stripe.checkout.Session.create(
        mode="payment" if mode == "setup" else "subscription",
        customer_email=customer_email,
        line_items=line_items,
        success_url=success_url + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=cancel_url,
        metadata={
            "tier": tier.value,
            "mode": mode,
            "engagement_id": engagement_id or "",
        },
    )
    return {"id": session.id, "url": session.url, "demo_mode": False}


def verify_webhook(payload: bytes, sig_header: str) -> dict[str, Any]:
    if not stripe_enabled():
        raise RuntimeError("Stripe not configured")
    stripe = _stripe()
    return stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
