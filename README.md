# Open-Source Micro-Bounty & Paid Issue Aggregator

**Aggregate live funded open-source bounties from Opire, Superteam Earn, Lightning Bounties, Algora, and GitHub Bounties into one clean, deduplicated, spam-filtered JSON dataset.**

**Pricing: `$0.001` per bounty record (`$1.00` / 1,000 records) — Pay-Per-Event (`bounty-record`). No subscription required.**

---

## Why Use This Actor?
Developers, coding agents, and dev-tool teams waste hours checking five separate bounty platforms and filtering out fake `$10,000` footer mentions or already-claimed issues. This Actor gives you:
- **Multi-source live feed:** Queries Opire, Superteam Earn, Lightning Bounties, Algora, and GitHub Bounties in parallel.
- **Title-first reward parser:** Parses USD, USDC, SOL, sats, and Web3 `U` shorthand accurately without inflating micro-bounties from monthly pool footers.
- **Spam & stale filtering:** Removes expired listings, winners-announced items, and duplicate URLs automatically.
- **Structured JSON:** Consistent schema ready for Slack/Discord alerts, dashboards, Airtable, or autonomous coding agents.

---

## Pricing & Cost Estimate

| Volume | Event Price (`bounty-record`) | Total Cost |
| --- | --- | --- |
| 25 bounties | `$0.001` / record | **`$0.025`** |
| 250 bounties | `$0.001` / record | **`$0.25`** |
| 1,000 bounties | `$0.001` / record | **`$1.00`** |

---

## Input Example

```json
{
  "sources": ["opire", "superteam", "lightning"],
  "minUsd": 5,
  "maxUsd": 1000,
  "languages": ["Python", "TypeScript"],
  "maxItems": 25
}
```

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `sources` | `string[]` | `["opire", "superteam", "lightning", "algora", "github_bounty"]` | Platforms to query |
| `minUsd` | `integer` | `5` | Minimum normalized USD reward |
| `maxUsd` | `integer` | `5000` | Maximum normalized USD reward |
| `languages` | `string[]` | `[]` | Optional language filter (empty = all) |
| `maxItems` | `integer` | `40` | Maximum deduplicated items (`1`–`200`) |
| `githubToken` | `string` | optional | Optional GitHub PAT for higher GitHub Search rate limits |

---

## Output Example

Each row in the default dataset follows this normalized JSON schema:

```json
{
  "id": "opire:clx9k2a1b0001",
  "source": "opire",
  "title": "Fix TypeScript parser edge case for nested generics",
  "url": "https://github.com/example-org/example-repo/issues/142",
  "repo": "example-org/example-repo",
  "rewardUsd": 50.0,
  "rewardRaw": "50 USD",
  "currency": "USD",
  "escrowed": true,
  "languages": ["TypeScript"],
  "deadline": "",
  "fetchedAt": "2026-12-23T18:00:00Z"
}
```

---

## Use via Apify API or MCP Server

### Python (`apify-client`)
```python
from apify_client import ApifyClient

client = ApifyClient("<APIFY_TOKEN>")
run = client.actor("toanhang0504/oss-bounty-aggregator").call(run_input={
    "sources": ["opire", "superteam", "lightning"],
    "minUsd": 10,
    "maxItems": 25,
})
for item in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(f"${item['rewardUsd']} [{item['source']}] {item['title']} -> {item['url']}")
```

### AI Agent / MCP Server Integration
Connect this Actor directly to Claude Desktop, Cursor, or agent workflows:
- Hosted Apify MCP URL: `https://mcp.apify.com/?actors=toanhang0504/oss-bounty-aggregator`
- Instant pay-per-request HTTP feed (**Base + Solana USDC via x402**): `https://mcp-audit-x402.thanhhang542003.workers.dev/v1/bounties` (`$0.003 USDC/call`).

---

## License & Support
Maintained by `ToanHangDev` (`toanhang0504`). Licensed under MIT.
