"""Groupe E tariff API (v2): request params and response parsing.

Spec: https://groupeeapimanagement.developer.azure-api.net/api-details#api=tariffapiapp-func-prod&operation=tariffs
No API key is required (checked 2026-12).
"""

from __future__ import annotations

from datetime import datetime, timezone

BASE_URL = "https://api.tariffs.groupe-e.ch/v2/tariffs"

# Accepted by the API: double, project_1, project_3, vario.
# ponytail: project_1/project_3 return no data yet, add them when they do.
TARIFF_NAMES = ["vario", "double"]

# Price columns a slot can carry. feed-in is accepted as tariff_type but empty (2026-12).
PRICE_TYPES = ["integrated", "grid", "feed-in"]


class ApiError(Exception):
    """API answered with an error payload."""


def build_params(tariff_name: str, start: datetime, end: datetime) -> dict[str, str]:
    """Query params for [start, end). Sent as UTC, which the API accepts."""

    def fmt(d: datetime) -> str:
        return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return {"tariff_name": tariff_name, "start_timestamp": fmt(start), "end_timestamp": fmt(end)}


def parse(payload: dict) -> list[dict]:
    """Flatten a response into [{"start", "end", <price type>: CHF/kWh, ...}], sorted by start."""
    if "error" in payload:
        raise ApiError(payload["error"])
    slots = []
    for p in payload.get("prices", []):
        slot = {
            "start": datetime.fromisoformat(p["start_timestamp"]),
            "end": datetime.fromisoformat(p["end_timestamp"]),
        }
        for price_type in PRICE_TYPES:
            if p.get(price_type):
                slot[price_type] = p[price_type][0]["value"]
        slots.append(slot)
    return sorted(slots, key=lambda s: s["start"])


def price_at(slots: list[dict], price_type: str, at: datetime) -> float | None:
    """Price of the slot containing `at`, or None if not covered."""
    for s in slots:
        if s["start"] <= at < s["end"]:
            return s.get(price_type)
    return None
