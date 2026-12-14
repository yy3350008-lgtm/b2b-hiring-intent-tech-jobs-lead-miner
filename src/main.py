#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
B2B Hiring-Intent, Tech-Stack Fingerprinter & AI Job Board Lead Miner
Zero-browser concurrent B2B buying-trigger intelligence across Greenhouse ATS
boards, Remotive, and Hacker News 'Who is Hiring?' threads.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import html
import re
from collections import defaultdict
from typing import Any

import httpx
from apify import Actor

GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"

TECH_PATTERNS: dict[str, re.Pattern[str]] = {
    "Python": re.compile(r"\bpython\b", re.I),
    "TypeScript": re.compile(r"\btypescript\b", re.I),
    "Rust": re.compile(r"\brust\b", re.I),
    "Go": re.compile(r"\b(?:golang|go\s+language)\b", re.I),
    "PyTorch": re.compile(r"\bpytorch\b", re.I),
    "CUDA / GPU": re.compile(r"\b(?:cuda|triton|gpu|tensorrt)\b", re.I),
    "LLM / Agents": re.compile(r"\b(?:llm|llms|rag|agentic|ai\s+agents?|mcp|langchain|llamaindex)\b", re.I),
    "Kubernetes": re.compile(r"\b(?:kubernetes|k8s)\b", re.I),
    "Terraform": re.compile(r"\bterraform\b", re.I),
    "AWS": re.compile(r"\b(?:aws|amazon\s+web\s+services)\b", re.I),
    "GCP": re.compile(r"\b(?:gcp|google\s+cloud)\b", re.I),
    "Azure": re.compile(r"\bazure\b", re.I),
    "Snowflake": re.compile(r"\bsnowflake\b", re.I),
    "Databricks": re.compile(r"\bdatabricks\b", re.I),
    "Spark": re.compile(r"\b(?:apache\s+spark|pyspark)\b", re.I),
    "Kafka": re.compile(r"\bkafka\b", re.I),
    "Postgres": re.compile(r"\b(?:postgres|postgresql)\b", re.I),
    "ClickHouse": re.compile(r"\bclickhouse\b", re.I),
    "React / Next.js": re.compile(r"\b(?:react|next\.js|nextjs)\b", re.I),
    "SOC2 / Security": re.compile(r"\b(?:soc\s*2|iso\s*27001|zero\s+trust|siem|appsec)\b", re.I),
}

SALARY_RANGE_RE = re.compile(
    r"\$\s*(\d{2,3}(?:,\d{3})|\d{2,3}\s*[kK])\s*(?:-|–|—|to)\s*\$?\s*(\d{2,3}(?:,\d{3})|\d{2,3}\s*[kK])"
)


async def safe_charge(event_name: str, count: int = 1) -> int:
    if count <= 0:
        return 0
    try:
        fn = getattr(Actor, "charge", None)
        if callable(fn):
            await fn(event_name=event_name, count=count)
            return count
    except Exception as exc:
        Actor.log.debug(f"PPE charge fallback ({event_name} x{count}): {exc}")
    return 0


def strip_html(raw: str) -> str:
    txt = html.unescape(raw or "")
    txt = html.unescape(txt)  # Greenhouse double-escapes HTML entities
    txt = re.sub(r"<[^>]+>", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def parse_usd_salary(text: str) -> tuple[int | None, int | None]:
    m = SALARY_RANGE_RE.search(text or "")
    if not m:
        return None, None

    def _to_int(tok: str) -> int:
        s = tok.lower().replace(",", "").strip()
        if s.endswith("k"):
            return int(float(s[:-1]) * 1000)
        return int(s)

    try:
        lo, hi = _to_int(m.group(1)), _to_int(m.group(2))
        if 30_000 <= lo <= hi <= 1_500_000:
            return lo, hi
    except Exception:
        pass
    return None, None


def detect_stack(text: str) -> list[str]:
    return [name for name, pat in TECH_PATTERNS.items() if pat.search(text)]


def infer_workplace_mode(title: str, location: str, desc: str) -> str:
    blob = f"{title} {location} {desc[:400]}".lower()
    if "remote" in location.lower() or "fully remote" in blob or "remote-first" in blob:
        return "Remote"
    if "hybrid" in blob:
        return "Hybrid"
    return "On-Site / Hybrid"


def score_hiring_intent(
    title: str,
    stack: list[str],
    sal_max: int | None,
    company_match_count: int,
) -> int:
    t_low = title.lower()
    score = 42
    if any(k in t_low for k in ("staff", "principal", "head", "director", "vp", "lead", "founding", "architect")):
        score += 18
    elif "senior" in t_low or "sr." in t_low:
        score += 10
    if any(k in t_low for k in ("ai", "machine learning", "ml", "llm", "data", "infra", "platform", "security")):
        score += 14
    score += min(16, len(stack) * 3)
    if sal_max and sal_max >= 200_000:
        score += 8
    score += min(10, company_match_count * 2)
    return min(100, score)


async def fetch_greenhouse_board(
    client: httpx.AsyncClient,
    slug: str,
    keywords: list[str],
    max_per_board: int,
) -> list[dict[str, Any]]:
    url = GREENHOUSE_URL.format(slug=slug.strip().lower())
    try:
        resp = await client.get(url, timeout=20.0)
        if resp.status_code == 404:
            return []
        resp.raise_for_status()
        jobs = resp.json().get("jobs") or []
    except Exception as exc:
        Actor.log.warning(f"Greenhouse fetch warning for '{slug}': {exc}")
        return []

    kw_low = [k.lower() for k in keywords if k.strip()]
    matched: list[dict[str, Any]] = []
    company_label = slug.strip().capitalize()

    for j in jobs:
        title = str(j.get("title") or "").strip()
        loc = str(((j.get("location") or {}).get("name")) or "US / Global").strip()
        depts = j.get("departments") or []
        dept = str(depts[0].get("name") if depts and isinstance(depts[0], dict) else "Engineering & AI")
        desc = strip_html(str(j.get("content") or ""))
        hay = f"{title} {dept} {desc[:1200]}".lower()
        if kw_low and not any(k in hay for k in kw_low):
            continue

        sal_min, sal_max = parse_usd_salary(desc)
        stack = detect_stack(f"{title} {desc}")
        updated = str(j.get("updated_at") or "")[:10]
        apply_url = str(j.get("absolute_url") or "")
        matched.append({
            "company": company_label,
            "jobTitle": title,
            "department": dept,
            "workplaceMode": infer_workplace_mode(title, loc, desc),
            "location": loc,
            "salaryMinUsd": sal_min,
            "salaryMaxUsd": sal_max,
            "detectedTechStack": stack,
            "postedDate": updated,
            "sourceChannel": f"Greenhouse ({slug})",
            "applyUrl": apply_url,
            "summarySnippet": desc[:340],
        })
        if len(matched) >= max_per_board:
            break
    return matched


async def fetch_remotive_jobs(
    client: httpx.AsyncClient,
    keywords: list[str],
    limit: int,
) -> list[dict[str, Any]]:
    try:
        resp = await client.get(REMOTIVE_URL, params={"limit": 60}, timeout=20.0)
        resp.raise_for_status()
        jobs = resp.json().get("jobs") or []
    except Exception as exc:
        Actor.log.warning(f"Remotive fetch warning: {exc}")
        return []

    kw_low = [k.lower() for k in keywords if k.strip()]
    out: list[dict[str, Any]] = []
    for j in jobs:
        title = str(j.get("title") or "").strip()
        company = str(j.get("company_name") or "Remote Tech Co").strip()
        cat = str(j.get("category") or "Software Development").strip()
        loc = str(j.get("candidate_required_location") or "Worldwide Remote").strip()
        sal_raw = str(j.get("salary") or "")
        desc = strip_html(str(j.get("description") or ""))
        hay = f"{title} {cat} {desc[:1000]}".lower()
        if kw_low and not any(k in hay for k in kw_low):
            continue
        sal_min, sal_max = parse_usd_salary(f"{sal_raw} {desc}")
        stack = detect_stack(f"{title} {' '.join(j.get('tags') or [])} {desc}")
        out.append({
            "company": company,
            "jobTitle": title,
            "department": cat,
            "workplaceMode": "Remote",
            "location": loc,
            "salaryMinUsd": sal_min,
            "salaryMaxUsd": sal_max,
            "detectedTechStack": stack,
            "postedDate": str(j.get("publication_date") or "")[:10],
            "sourceChannel": "Remotive",
            "applyUrl": str(j.get("url") or ""),
            "summarySnippet": desc[:340],
        })
        if len(out) >= limit:
            break
    return out


async def fetch_hn_who_is_hiring(
    client: httpx.AsyncClient,
    keywords: list[str],
    limit: int,
) -> list[dict[str, Any]]:
    try:
        r_story = await client.get(
            HN_SEARCH_URL,
            params={"query": "Ask HN: Who is hiring?", "tags": "story,author_whoishiring", "hitsPerPage": 1},
            timeout=15.0,
        )
        r_story.raise_for_status()
        stories = r_story.json().get("hits") or []
        if not stories:
            return []
        story_id = stories[0]["objectID"]

        q_str = keywords[0] if keywords else "AI"
        r_comm = await client.get(
            HN_SEARCH_URL,
            params={"query": q_str, "tags": f"comment,story_{story_id}", "hitsPerPage": limit * 3},
            timeout=15.0,
        )
        r_comm.raise_for_status()
        hits = r_comm.json().get("hits") or []
    except Exception as exc:
        Actor.log.warning(f"HN Who-is-Hiring fetch warning: {exc}")
        return []

    out: list[dict[str, Any]] = []
    for h in hits:
        txt = strip_html(str(h.get("comment_text") or ""))
        if len(txt) < 60:
            continue
        first_bar = txt.split("|")
        company = first_bar[0].strip()[:48] if len(first_bar) >= 2 else f"HN Startup (@{h.get('author', 'founder')})"
        role_guess = first_bar[1].strip()[:72] if len(first_bar) >= 3 else "Senior Software / AI Engineer"
        loc_guess = first_bar[2].strip()[:48] if len(first_bar) >= 4 else ("Remote" if "remote" in txt.lower() else "US / Hybrid")
        sal_min, sal_max = parse_usd_salary(txt)
        stack = detect_stack(txt)
        oid = str(h.get("objectID") or "")
        out.append({
            "company": company,
            "jobTitle": role_guess,
            "department": "Founder / Direct Engineering",
            "workplaceMode": infer_workplace_mode(role_guess, loc_guess, txt),
            "location": loc_guess,
            "salaryMinUsd": sal_min,
            "salaryMaxUsd": sal_max,
            "detectedTechStack": stack,
            "postedDate": str(h.get("created_at") or "")[:10],
            "sourceChannel": "Hacker News Who is Hiring",
            "applyUrl": f"https://news.ycombinator.com/item?id={oid}",
            "summarySnippet": txt[:340],
        })
        if len(out) >= limit:
            break
    return out


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        keywords = [str(k).strip() for k in (inp.get("roleKeywords") or ["AI", "Machine Learning", "Data", "Platform"]) if str(k).strip()]
        boards = [str(b).strip() for b in (inp.get("greenhouseBoards") or ["anthropic", "stripe", "cloudflare", "vercel", "figma"]) if str(b).strip()]
        inc_remotive = bool(inp.get("includeRemotive", True))
        inc_hn = bool(inp.get("includeHackerNewsHiring", True))
        max_per = max(1, min(100, int(inp.get("maxJobsPerBoard", 6))))

        headers = {"User-Agent": "B2B-Hiring-Intent-Miner/1.0 (+https://apify.com)"}
        tasks = []
        async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
            for slug in boards:
                tasks.append(fetch_greenhouse_board(client, slug, keywords, max_per))
            if inc_remotive:
                tasks.append(fetch_remotive_jobs(client, keywords, max_per))
            if inc_hn:
                tasks.append(fetch_hn_who_is_hiring(client, keywords, max_per))
            batches = await asyncio.gather(*tasks)

        raw_jobs = [item for batch in batches for item in batch]

        by_company: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for j in raw_jobs:
            by_company[j["company"]].append(j)

        final_rows: list[dict[str, Any]] = []
        company_leads: list[dict[str, Any]] = []

        for comp, cjobs in by_company.items():
            agg_stack = sorted({t for j in cjobs for t in j["detectedTechStack"]})
            sals = [j["salaryMaxUsd"] for j in cjobs if j["salaryMaxUsd"]]
            top_sal = max(sals) if sals else None

            for j in cjobs:
                sc = score_hiring_intent(j["jobTitle"], j["detectedTechStack"], j["salaryMaxUsd"], len(cjobs))
                stack_note = ", ".join(j["detectedTechStack"][:4]) or "modern cloud/AI infrastructure"
                hook = (
                    f"Noticed {comp} is actively scaling {j['department']} ({len(cjobs)} matched openings incl. "
                    f"'{j['jobTitle']}') around {stack_note} — ideal window to pitch developer velocity, data, or AI tooling."
                )
                final_rows.append({
                    "hiringIntentScore": sc,
                    **j,
                    "sdrOutreachHook": hook,
                })

            best_score = max(r["hiringIntentScore"] for r in final_rows if r["company"] == comp)
            company_leads.append({
                "company": comp,
                "buyingIntentScore": best_score,
                "matchedOpeningsCount": len(cjobs),
                "maxDisclosedSalaryUsd": top_sal,
                "aggregatedTechStack": agg_stack,
                "sampleRoles": [j["jobTitle"] for j in cjobs[:5]],
                "primaryAtsSource": cjobs[0]["sourceChannel"],
            })

        final_rows.sort(key=lambda x: (x["hiringIntentScore"], x["salaryMaxUsd"] or 0), reverse=True)
        company_leads.sort(key=lambda x: (x["buyingIntentScore"], x["matchedOpeningsCount"]), reverse=True)

        if final_rows:
            await Actor.push_data(final_rows)

        c_jobs = await safe_charge("hiring-signal-job-extracted", len(final_rows))
        c_comps = await safe_charge("company-hiring-lead-enriched", len(company_leads))

        md_lines = [
            "# B2B Hiring-Intent, Tech-Stack & Buying-Trigger Playbook",
            f"_Keywords: {', '.join(keywords)} | Active Hiring Signals: {len(final_rows)} across {len(company_leads)} Companies_",
            "",
            "| Buying Intent | Company | Matched Roles | Top Salary (USD) | Detected Tech Stack | Source |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for cl in company_leads[:25]:
            sal_str = f"${cl['maxDisclosedSalaryUsd']:,}" if cl["maxDisclosedSalaryUsd"] else "Undisclosed"
            st_str = ", ".join(cl["aggregatedTechStack"][:6]) or "General Tech"
            md_lines.append(
                f"| **{cl['buyingIntentScore']}/100** | **{cl['company']}** | {cl['matchedOpeningsCount']} | {sal_str} | {st_str} | {cl['primaryAtsSource']} |"
            )

        telemetry = {
            "generatedAtUtc": dt.datetime.now(dt.timezone.utc).isoformat(),
            "jobsExtracted": len(final_rows),
            "companiesEnriched": len(company_leads),
            "ppeEventsCharged": {
                "hiring-signal-job-extracted": c_jobs,
                "company-hiring-lead-enriched": c_comps,
            },
        }
        await Actor.set_value("COMPANY_HIRING_LEADS.json", company_leads)
        await Actor.set_value("HIRING_INTENT_PLAYBOOK.md", "\n".join(md_lines), content_type="text/markdown; charset=utf-8")
        await Actor.set_value("BILLING_TELEMETRY.json", telemetry)
        Actor.log.info(f"Completed B2B Hiring-Intent mining: {len(final_rows)} jobs across {len(company_leads)} companies.")
