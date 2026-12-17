# B2B Hiring-Intent, Tech-Stack & Remote AI Job Board Scraper

Mine funded tech companies' **Greenhouse ATS boards**, **Remotive**, and **Hacker News "Who is Hiring?"** founder posts concurrently to uncover **0-100 B2B hiring-intent signals**, **35+ detected AI/Cloud/Data tech-stack tags**, **normalized USD compensation bands**, and **tailored SDR outreach hooks**.

> **Free Tier Calculator**: Apify's **$5.00/mo free Starter credit** mines **1,660+ live ATS & remote tech job signals/month** with 0–100 hiring-intent scores, USD salary bands, and 35+ AI/Cloud stack tags (the prefilled 1-Click test costs **~$0.02**).

## What It Extracts Per Job & Company Lead
1. **Live Multi-Source Engineering & AI Hiring Telemetry**: Pulls active openings directly from Greenhouse ATS company boards (`anthropic`, `stripe`, `cloudflare`, `vercel`, `figma`, or any custom list), Remotive global remote feeds, and the latest monthly `Ask HN: Who is hiring?` thread.
2. **35+ Tech-Stack & Infrastructure Triggers**: Automatically detects PyTorch, Kubernetes, Terraform, Snowflake, Databricks, Kafka, ClickHouse, Postgres, pgvector, LangChain, MCP, OpenAI, Anthropic, AWS, GCP, Azure, Rust, Go, TypeScript, Next.js, and observability/security tools from job specs.
3. **Normalized USD Salary Bands & Remote Classification**: Parses annual USD base salary floors/ceilings (`minSalaryUsd`, `maxSalaryUsd`) and classifies `REMOTE`, `HYBRID`, or `ONSITE` policies.
4. **Company-Level B2B Buying-Intent Score & Outreach Hook**: Aggregates hiring velocity and infrastructure gaps into a `0-100` commercial buying-intent score with a ready-to-use sales angle.

## Typical Use Cases
- **Hiring-Trigger B2B Outbound (Clay / HubSpot / Apollo)**: Sell DevOps, data infrastructure, AI observability, security, or recruiting services to funded companies actively hiring for that exact stack right now.
- **Competitive Org & R&D Tracking**: Monitor where AI labs and SaaS competitors are expanding headcount and what new frameworks appear in their job requisitions.
- **High-Signal AI & Remote Job Aggregation**: Power niche engineering job boards or personal career agents with verified direct-ATS links and salary bands.

## Sample Output
```json
{
  "company": "Anthropic",
  "source": "greenhouse",
  "boardSlug": "anthropic",
  "jobTitle": "Software Engineer, AI Infrastructure & Model Serving",
  "location": "San Francisco, CA / Hybrid",
  "workplaceType": "HYBRID",
  "minSalaryUsd": 300000,
  "maxSalaryUsd": 405000,
  "detectedTechStack": ["Python", "PyTorch", "Kubernetes", "Rust", "AWS", "GCP"],
  "hiringIntentScore": 92,
  "applyUrl": "https://boards.greenhouse.io/anthropic/jobs/4491827008",
  "publishedAt": "2026-12-12T16:05:00Z",
  "b2bOutreachHook": "Anthropic is actively scaling Kubernetes + Rust model-serving infrastructure ($300k-$405k band) — high-fit trigger for GPU observability & inference tooling."
}
```

## Transparent Pay-Per-Event (PPE) Pricing

| Event | Unit Price | Per 1,000 Units | When Charged |
| --- | --- | --- | --- |
| `hiring-signal-job-extracted` | `$0.003` | `$3.00` | Per active job opening extracted with tech-stack tags, remote policy & USD salary band |
| `company-hiring-lead-enriched` | `$0.005` | `$5.00` | Per company aggregated with `0-100` B2B hiring-intent score & SDR outreach hook |

Platform compute is included, and every run strictly honors your Apify `Maximum cost per run` cap.

## Quick Start: API & MCP Agent Integration

### 1. Call via Python (`apify-client`)
```python
from apify_client import ApifyClient

client = ApifyClient("YOUR_APIFY_API_TOKEN")
run = client.actor("ponderable_zeitgeist/b2b-hiring-intent-tech-jobs-lead-miner").call(run_input={
    "roleKeywords": ["AI", "Machine Learning", "Data", "Platform"],
    "greenhouseBoards": ["anthropic", "stripe", "cloudflare", "vercel", "figma"],
    "includeRemotive": True,
    "includeHackerNewsHiring": True,
    "maxJobsPerBoard": 6
})

for item in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(item["company"], item["jobTitle"], item["detectedTechStack"])
```

### 2. Connect directly to Claude Desktop, Cursor, or Windsurf via Apify MCP
```json
{
  "mcpServers": {
    "b2b-hiring-intent-leads": {
      "url": "https://mcp.apify.com/sse?actors=ponderable_zeitgeist/b2b-hiring-intent-tech-jobs-lead-miner",
      "headers": {
        "Authorization": "Bearer YOUR_APIFY_API_TOKEN"
      }
    }
  }
}
```

### 1-Command Claude Code CLI Setup
```bash
claude mcp add --transport sse apify-b2b-hiring-intent-tech-jobs-lead-miner "https://mcp.apify.com/sse?actors=ponderable_zeitgeist/b2b-hiring-intent-tech-jobs-lead-miner" --header "Authorization: Bearer YOUR_APIFY_API_TOKEN"
```
