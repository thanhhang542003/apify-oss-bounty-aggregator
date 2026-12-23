"""Pure stdlib aggregator for open-source bounties across GitHub, Algora, Opire, Lightning, and Superteam."""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

POOL_LINE_RE = re.compile(
    r"(total\s+(?:bounty\s+)?pool|prize\s+pool|monthly\s+budget|quarterly\s+budget|up\s+to\s+\$|per\s+quarter|grant\s+pool)",
    re.I,
)
REWARD_LINE_RE = re.compile(r"(bounty|reward|payout|prize|💎|algora|/bounty|lightningbounties|sats?)", re.I)
BUG_CLAIM_RE = re.compile(
    r"(please consider this as|minimal bug-report bounty|this is a sizing calculation report)",
    re.I,
)


def extract_usd_amount(text: str) -> float:
    # Strip URLs so encoded query strings like %20USDC never parse as $20
    txt = re.sub(r"https?://\S+", " ", text or "")
    vals: list[float] = []
    patterns = [
        (r"(?:\$|US\$)\s*([0-9]{1,5}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)", 1.0),
        (r"\b([0-9]{1,5}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)\s*(?:USD|USDC|USDT)\b", 1.0),
        (r"(?:[-–:\[\(]|\b(?:reward|bounty|payout|prize)\b\s*[:\-]?)\s*([0-9]{1,5}(?:\.[0-9]{1,2})?)\s*U\b", 1.0),
        (r"\b([0-9]{1,5}(?:\.[0-9]{1,2})?)\s*U\s*$", 1.0),
        (r"\b([0-9]{1,7}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)\s*(?:sats?|satoshis?)\b", 0.0009),
        (r"\b([0-9]+(?:\.[0-9]{1,2})?)\s*SOL\b", 180.0),
    ]
    for pat, mult in patterns:
        for m in re.findall(pat, txt, flags=re.I | re.M):
            try:
                vals.append(round(float(m.replace(",", "")) * mult, 2))
            except ValueError:
                pass
    return max(vals) if vals else 0.0


def extract_bounty_usd(title: str, labels: list[str], body: str) -> float:
    tv = extract_usd_amount(title or "")
    if tv > 0:
        return tv
    lv = extract_usd_amount(" ".join(labels or []))
    if lv > 0:
        return lv
    line_vals = []
    for line in (body or "").splitlines():
        if POOL_LINE_RE.search(line):
            continue
        if REWARD_LINE_RE.search(line):
            v = extract_usd_amount(line)
            if v > 0:
                line_vals.append(v)
    if line_vals:
        return min(line_vals) if len(line_vals) > 1 and max(line_vals) >= 500 else max(line_vals)
    cleaned = "\n".join(l for l in (body or "").splitlines() if not POOL_LINE_RE.search(l))
    return extract_usd_amount(cleaned)


def _get_json(url: str, headers: dict[str, str] | None = None, timeout: int = 15) -> Any:
    hdrs = {"User-Agent": "OSSBountyAggregator/1.0", **(headers or {})}
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))


def fetch_github_source(query: str, source: str, gh_token: str = "", per_page: int = 15) -> list[dict[str, Any]]:
    hdrs = {"Accept": "application/vnd.github+json"}
    if gh_token:
        hdrs["Authorization"] = f"Bearer {gh_token}"
    q = urllib.parse.quote(query)
    url = f"https://api.github.com/search/issues?q={q}&sort=updated&order=desc&per_page={per_page}"
    try:
        res = _get_json(url, headers=hdrs, timeout=15)
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for it in (res.get("items") or [] if isinstance(res, dict) else []):
        if it.get("pull_request"):
            continue
        html_url = it.get("html_url") or ""
        m = re.match(r"https?://github\.com/([^/]+/[^/]+)/issues/(\d+)", html_url)
        if not m:
            continue
        title = (it.get("title") or "").strip()
        body = (it.get("body") or "")[:3000]
        if BUG_CLAIM_RE.search(f"{title}\n{body}"):
            continue
        labels = [lb.get("name", "") for lb in (it.get("labels") or [])]
        usd = extract_bounty_usd(title, labels, body)
        out.append({
            "id": f"{source}:{m.group(1)}#{m.group(2)}",
            "source": source,
            "title": title,
            "url": html_url,
            "repo": m.group(1),
            "amountUsd": usd,
            "currency": "USD",
            "labels": labels,
            "createdAt": it.get("created_at") or "",
            "deadline": "",
            "comments": int(it.get("comments") or 0),
            "isAgentEligible": True,
        })
    return out


def fetch_superteam_public() -> list[dict[str, Any]]:
    try:
        rows = _get_json("https://superteam.fun/api/listings", headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
    except Exception:
        return []
    now_dt = datetime.now(timezone.utc)
    out: list[dict[str, Any]] = []
    for it in (rows if isinstance(rows, list) else []):
        if (it.get("type") or "").lower() != "bounty":
            continue
        dl = it.get("deadline") or ""
        if dl:
            try:
                if datetime.fromisoformat(dl.replace("Z", "+00:00")) <= now_dt:
                    continue
            except Exception:
                pass
        tok = (it.get("token") or "USDC").upper()
        raw_amt = float(it.get("rewardAmount") or 0)
        mult = 180.0 if tok == "SOL" else (1.0 if tok in ("USDC", "USD", "USDG", "USDT") else 0.0)
        usd = round(raw_amt * mult, 2)
        slug = (it.get("slug") or it.get("id") or "").strip()
        acc = str(it.get("agentAccess") or "HUMAN_ONLY").upper()
        out.append({
            "id": f"superteam:{it.get('id')}",
            "source": "superteam",
            "title": (it.get("title") or "").strip(),
            "url": f"https://superteam.fun/listings/bounties/{slug}",
            "repo": f"superteam/{slug}",
            "amountUsd": usd,
            "currency": tok,
            "labels": [acc],
            "createdAt": "",
            "deadline": dl,
            "comments": int(((it.get("_count") or {}).get("Submission")) or 0),
            "isAgentEligible": acc in ("AGENT_ALLOWED", "AGENT_ONLY"),
        })
    return out


_LIGHTNING_SSR_RE = re.compile(
    r'"html_url":"(https://github\.com/([^/"]+/[^/"]+)/issues/(\d+))",'
    r'"is_closed":(true|false),"winner_id":(null|"[^"]+"),"claimed_at":(null|"[^"]+")'
    r'.*?"total_reward_sats":(\d+),"unlocked_total_rewards":(\d+),"unexpired_total_rewards":(\d+)',
    re.S,
)


def parse_opire_rows(rows: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in (rows if isinstance(rows, list) else []):
        if not isinstance(row, dict):
            continue
        url = (row.get("url") or "").strip()
        m = re.match(r"https?://github\.com/([^/]+/[^/]+)/issues/(\d+)", url)
        if not m or row.get("claimerUsers"):
            continue
        price = row.get("pendingPrice") or {}
        val = float(price.get("value") or 0)
        unit = (price.get("unit") or "USD_CENT").upper()
        usd = round(val / 100.0 if "CENT" in unit else val, 2)
        if usd <= 0:
            continue
        out.append({
            "id": f"opire:{m.group(1)}#{m.group(2)}",
            "source": "opire",
            "title": (row.get("title") or "").strip(),
            "url": url,
            "repo": m.group(1),
            "amountUsd": usd,
            "currency": "USD",
            "labels": list(row.get("programmingLanguages") or []),
            "createdAt": row.get("createdAt") or "",
            "deadline": "",
            "comments": len(row.get("tryingUsers") or []),
            "isAgentEligible": True,
        })
    return out


def fetch_opire_direct() -> list[dict[str, Any]]:
    try:
        rows = _get_json("https://api.opire.dev/rewards", headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        return parse_opire_rows(rows)
    except Exception:
        return []


def parse_lightning_rsc_html(html: str, btc_usd: float = 90000.0) -> list[dict[str, Any]]:
    parts: list[str] = []
    for raw in re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html or "", re.S):
        try:
            parts.append(json.loads(raw))
        except Exception:
            pass
    blob = "".join(parts) if parts else (html or "")
    out: list[dict[str, Any]] = []
    seen_urls: set[str] = set()
    for m in _LIGHTNING_SSR_RE.finditer(blob):
        url, repo, num_s, is_closed, winner, claimed, _tot, _unl, unexp_s = m.groups()
        if url in seen_urls or is_closed != "false" or winner != "null" or claimed != "null":
            continue
        unexp_sats = int(unexp_s)
        if unexp_sats < 1000:
            continue
        seen_urls.add(url)
        obj_start = max(0, blob.rfind('{"id":', 0, m.start()))
        win = blob[obj_start : m.start()]
        title = ""
        m_titles = re.findall(r'"title":("(?:[^"\\]|\\.)*")', win)
        if m_titles:
            try:
                title = json.loads(m_titles[-1])[:240]
            except Exception:
                title = ""
        usd = round(unexp_sats * btc_usd / 100_000_000.0, 2)
        out.append({
            "id": f"lightning:{repo}#{num_s}",
            "source": "lightning",
            "title": title,
            "url": url,
            "repo": repo,
            "amountUsd": usd,
            "currency": "sats",
            "labels": [f"{unexp_sats} sats"],
            "createdAt": "",
            "deadline": "",
            "comments": 0,
            "isAgentEligible": True,
        })
    return out


def fetch_lightning_direct(btc_usd: float = 90000.0) -> list[dict[str, Any]]:
    try:
        req = urllib.request.Request("https://app.lightningbounties.com/", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read().decode("utf-8", errors="replace")
        return parse_lightning_rsc_html(html, btc_usd=btc_usd)
    except Exception:
        return []


def run_aggregator_job(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    sources = [str(s).lower() for s in (actor_input.get("sources") or ["algora", "opire", "lightning", "github_bounty", "superteam"])]
    min_usd = float(actor_input.get("minUsd", 1))
    max_usd = float(actor_input.get("maxUsd", 5000))
    langs = [str(x).strip() for x in (actor_input.get("languages") or []) if str(x).strip()]
    max_items = max(1, min(int(actor_input.get("maxItems", 40)), 200))
    gh_tok = str(actor_input.get("githubToken") or "").strip()

    raw: list[dict[str, Any]] = []
    if "algora" in sources:
        raw.extend(fetch_github_source("is:issue is:open commenter:algora-pbc", "algora", gh_tok, 15))
    if "opire" in sources:
        op_direct = fetch_opire_direct()
        raw.extend(op_direct if op_direct else fetch_github_source('is:issue is:open "opire.dev"', "opire", gh_tok, 15))
    if "lightning" in sources:
        lb_direct = fetch_lightning_direct()
        raw.extend(lb_direct if lb_direct else fetch_github_source("lightningbounties state:open type:issue", "lightning", gh_tok, 15))
    if "github_bounty" in sources:
        if langs:
            for lg in langs[:3]:
                raw.extend(fetch_github_source(f"is:issue is:open label:bounty language:{lg}", "github_bounty", gh_tok, 12))
        else:
            raw.extend(fetch_github_source('is:issue is:open label:bounty "$" in:title', "github_bounty", gh_tok, 15))
    if "superteam" in sources:
        raw.extend(fetch_superteam_public())

    dedup: dict[str, dict[str, Any]] = {}
    for item in raw:
        amt = float(item.get("amountUsd") or 0)
        if amt > 0 and not (min_usd <= amt <= max_usd):
            continue
        if amt == 0 and min_usd > 0:
            # Keep Lightning issues only when minUsd == 0; otherwise require positive extracted amount
            continue
        dedup.setdefault(item["url"], item)

    items = sorted(dedup.values(), key=lambda x: (-float(x.get("amountUsd") or 0), x.get("comments", 0)))
    return items[:max_items]
