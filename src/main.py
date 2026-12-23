"""Apify Actor wrapper for OSS Bounty Aggregator."""
from __future__ import annotations

from apify import Actor
from .aggregator import run_aggregator_job


async def main() -> None:
    async with Actor:
        actor_input = await Actor.get_input() or {}
        Actor.log.info("Aggregating live open-source micro-bounties")
        items = run_aggregator_job(actor_input)
        if items:
            await Actor.push_data(items)
            try:
                await Actor.charge(event_name="bounty-record", count=len(items))
            except Exception:
                pass
        Actor.log.info(f"Pushed {len(items)} deduplicated bounty items")
