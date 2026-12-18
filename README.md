# Greenhouse, Tech Jobs & B2B Hiring-Intent Lead Scraper

Scrape funded tech companies' **Greenhouse ATS job boards**, **Remotive**, and **Hacker News "Who is Hiring?"** founder threads concurrently to extract **0–100 B2B hiring-intent scores**, **35+ AI/Cloud/Data tech-stack tags**, **normalized USD salary bands**, and **tailored SDR outreach hooks** at **$3.00 per 1,000 job signals** (**zero headless browser**).

> **Free Tier Calculator**: Apify's **$5.00/mo free Starter credit** extracts **1,660+ live ATS & remote tech job signals/month** with 0–100 buying-intent scores, USD compensation bands, and tech-stack tags (the prefilled 1-Click test costs **~$0.02**).

> **Zero-Config 1-Click Test**: Click **Start** with the default `anthropic`, `stripe`, `cloudflare`, `vercel`, and `figma` Greenhouse boards to extract live engineering roles, detected tech stacks, and B2B SDR outreach hooks in under 5 seconds.

## Real Output Sample (Dataset Row + Preview Table)

| Buying-Intent | Company | Role Title | Work Mode | Salary Band (USD) | Detected Tech Stack | ATS / Source | B2B SDR Outreach Hook |
| :---: | :--- | :--- | :---: | :---: | :--- | :---: | :--- |
| `92` | `Anthropic` | Software Engineer, AI Infrastructure | `HYBRID` | `$300,000 – $405,000` | `Python, PyTorch, Kubernetes, Rust, AWS, GCP` | `greenhouse` | Reference active Kubernetes + Rust model-serving scale-up ($300k-$405k band) |
| `87` | `Cloudflare` | Systems Engineer, Edge Data Platform | `REMOTE` | `$195,000 – $260,000` | `Rust, Go, ClickHouse, Kafka, Kubernetes` | `greenhouse` | Reference ClickHouse + Kafka streaming expansion on global edge nodes |

```json
{
  "hiringIntentScore": 92,
  "company": "Anthropic",
  "jobTitle": "Software Engineer, AI Infrastructure & Model Serving",
  "department": "Engineering",
  "workplaceMode": "HYBRID",
  "location": "San Francisco, CA",
  "salaryMinUsd": 300000,
  "salaryMaxUsd": 405000,
  "detectedTechStack": ["Python", "PyTorch", "Kubernetes", "Rust", "AWS", "GCP"],
  "sourceChannel": "greenhouse",
  "sdrOutreachHook": "Anthropic is actively scaling Kubernetes + Rust model-serving infrastructure ($300k-$405k band) — high-fit trigger for GPU observability & inference tooling.",
  "applyUrl": "https://boards.greenhouse.io/anthropic/jobs/4491827008"
}
```

## What It Extracts Per Job & Company Lead
1. **Live Multi-Source Engineering & AI Hiring Telemetry**: Pulls active openings directly from Greenhouse ATS company boards, Remotive global remote feeds, and the latest monthly `Ask HN: Who is hiring?` thread via pure async HTTP (`128–256 MB` RAM).
2. **35+ Tech-Stack & Infrastructure Triggers**: Detects PyTorch, Kubernetes, Terraform, Snowflake, Databricks, Kafka, ClickHouse, Postgres, pgvector, LangChain, MCP, OpenAI, Anthropic, AWS, GCP, Azure, Rust, Go, TypeScript, and Next.js.
3. **Normalized USD Salary Bands & Remote Policy**: Parses annual USD base salary floors/ceilings (`salaryMinUsd`, `salaryMaxUsd`) and classifies `REMOTE`, `HYBRID`, or `ONSITE`.
4. **Company-Level B2B Buying-Intent Score (`0–100`) & SDR Hook**: Aggregates hiring velocity and detected stack gaps into a ready-to-send outbound sales angle for Clay, Apollo, HubSpot, or n8n.

## Transparent Pay-Per-Event (PPE) Pricing

| Event | Unit Price | Per 1,000 Units | When Charged |
| :--- | :---: | :---: | :--- |
| `hiring-signal-job-extracted` | `$0.003` | `$3.00` | Per active job opening extracted with tech-stack tags, work mode & USD salary band |
| `company-hiring-lead-enriched` | `$0.005` | `$5.00` | Per company aggregated with `0–100` B2B hiring-intent score & SDR outreach hook |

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
    print(item["hiringIntentScore"], item["company"], item["jobTitle"], item["detectedTechStack"])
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
