# Actuarial Loss Modeling Pipeline

Autonomous actuarial pipeline that ingests historical claims data, builds loss development triangles,
estimates IBNR reserves using chain-ladder and Bornhuetter-Ferguson methods, calculates rate
indications with trend and credibility adjustments, and assembles regulatory rate filing packages.

## Workflow Diagram

```
annual-rate-filing
──────────────────────────────────────────────────────────────────────────────

ingest-claims ──► validate-claims ──► build-triangles ──► estimate-development
                                                               │
                                              ┌────────────────▼─────────────────┐
                                              │      check-reserve-adequacy       │
                                              └───┬────────────┬─────────────────┘
                                          adequate│      deficient│
                                          marginal│              │
                                                  ▼              ▼
                                          fit-distributions  [MANUAL GATE]
                                                  │         escalate-reserve-deficiency
                                                  ▼
                                      calculate-rate-indication
                                                  │
                                       ┌──────────▼───────────┐
                                       │  check-rate-indication│
                                       └──┬──────┬──────┬─────┘
                                 decrease │      │      │ significant-increase
                                 adequate │      │      │
                                          │      │      ▼
                                          │      │  [MANUAL GATE]
                                          │      │  request-additional-data
                                          ▼      │
                                   prepare-filing◄┘
                                          │
                              ┌───────────▼──────────────┐
                              │       review-filing       │
                              └──┬──────────┬────────────┘
                          approved│    rework│    escalate│
                                  │          │            ▼
                                  │          │      [MANUAL GATE]
                                  │          │      escalate-filing-review
                                  │          ▼
                                  │    revise-filing ──► review-filing (retry)
                                  │
                                  ▼
                           finalize-filing
                                  │
                                  ▼
                          [PR created + merged]


monthly-reserve-update (cron: 1st of month)
───────────────────────────────────────────

monthly-reserve-update ──► validate-claims ──► build-triangles ──► estimate-development
                                                                           │
                                                           check-reserve-adequacy
                                                                   │
                                                          generate-reserve-study


quarterly-loss-development (cron: Jan/Apr/Jul/Oct 1st)
───────────────────────────────────────────────────────

monthly-reserve-update ──► validate-claims ──► build-triangles ──► generate-loss-development-report
```

## Quick Start

```bash
cd examples/actuarial-modeler

# Start the autonomous daemon
ao daemon start

# Trigger the full annual rate filing cycle
ao queue enqueue \
  --title "rate-filing-2026" \
  --description "Annual rate filing for commercial auto, effective 2026-07-01" \
  --workflow-ref annual-rate-filing

# Or run specific workflows
ao workflow run monthly-reserve-update     # Refresh reserves with latest data
ao workflow run quarterly-loss-development # Lightweight quarterly development check
ao workflow run rate-indication-only       # Rate indication without full filing

# Watch progress
ao daemon stream --pretty

# View reports
ls reports/reserve-studies/
ls reports/rate-filings/
```

## Agents

| Agent | Model | Role |
|---|---|---|
| `claims-cleaner` | claude-haiku-4-5 | Validates and normalizes raw claims data, flags anomalies, assigns accident years |
| `triangle-builder` | claude-haiku-4-5 | Constructs paid loss, incurred loss, and claim count development triangles |
| `development-estimator` | claude-sonnet-4-6 | Applies chain-ladder and BF methods, selects development factors, calculates IBNR |
| `distribution-fitter` | claude-sonnet-4-6 | Fits severity/frequency distributions, computes trends and pure premiums |
| `rate-calculator` | claude-opus-4-6 | Executes CAS ratemaking procedure: on-level premium, trend, credibility, expense loading |
| `filing-preparer` | claude-sonnet-4-6 | Assembles 9-document regulatory filing packages with actuarial memoranda and exhibits |
| `reserve-reviewer` | claude-opus-4-6 | Senior actuarial review: validates methodology, reasonableness, ASOP compliance |

## AO Features Demonstrated

| Feature | Where Used |
|---|---|
| **Decision contracts** | `check-reserve-adequacy` (adequate/marginal/deficient), `check-rate-indication` (decrease/adequate/moderate-increase/significant-increase), `review-filing` (approved/rework/escalate) |
| **Phase routing** | Deficient reserves → manual escalation gate; significant rate increase → additional data gate; filing issues → revise-filing loop |
| **Rework loops** | `review-filing → revise-filing → review-filing` with max 2 retries |
| **Manual gates** | `escalate-reserve-deficiency`, `request-additional-data`, `escalate-filing-review` for human intervention on critical decisions |
| **Command phases** | `ingest-claims`, `monthly-reserve-update` — Python scripts for data loading |
| **Scheduled workflows** | Monthly reserve refresh, quarterly development review, annual rate filing trigger |
| **Multiple models** | haiku-4-5 for data work, sonnet-4-6 for analysis, opus-4-6 for senior review and complex ratemaking |
| **Multi-workflow** | 4 distinct workflows sharing the same agents and phases |

## Requirements

### No External API Keys Required

All actuarial calculations run locally using Python 3 (standard library) and the filesystem MCP.
No external services or API keys are needed.

### MCP Servers

| Server | Package | Purpose |
|---|---|---|
| `filesystem` | `@modelcontextprotocol/server-filesystem` | Read/write all data and report files |
| `sequential-thinking` | `@modelcontextprotocol/server-sequential-thinking` | Structured multi-step actuarial reasoning |

### Python 3

Standard library only (json, csv, math, statistics, datetime). No pip packages required.

## Data Layout

```
data/
├── claims/
│   ├── raw-claims.json            # Input: raw claims data to process
│   ├── clean-claims.json          # Generated: validated, normalized claims
│   ├── data-quality-report.json   # Generated: validation metrics
│   └── excluded-claims.json       # Generated: rejected records
├── triangles/
│   ├── triangle-index.json        # Index of all triangle files
│   ├── <lob>-paid-triangle.json   # Paid loss development triangles
│   ├── <lob>-incurred-triangle.json
│   ├── <lob>-count-triangle.json
│   ├── <lob>-development-factors.json
│   ├── <lob>-ultimates.json
│   └── <lob>-reserve-summary.json
└── rates/
    ├── exposures.json             # Earned premium and exposure by AY
    ├── rate-level-history.json    # Historical rate changes (for on-level factors)
    ├── a-priori-loss-ratios.json  # BF method complement
    ├── tail-factors.json          # Development tail factors
    ├── industry-benchmarks.json   # External benchmarks for credibility
    ├── expense-structure.json     # Fixed/variable expenses, profit provision
    ├── filing-config.json         # State, LOB, effective date metadata
    └── prior-reserves.json        # Prior period IBNR for comparison

reports/
├── reserve-studies/
│   ├── reserve-study-<YYYY-MM>.md
│   ├── quarterly-development-<YYYY-Q#>.md
│   └── review-memo-<date>.md
└── rate-filings/
    └── <lob>-<state>-<YYYY-MM>/
        ├── actuarial-memorandum.md
        ├── exhibit-a-loss-triangles.md
        ├── exhibit-b-development-factors.md
        ├── exhibit-c-ultimates.md
        ├── exhibit-d-trend-analysis.md
        ├── exhibit-e-credibility.md
        ├── exhibit-f-expenses.md
        ├── exhibit-g-rate-indication.md
        ├── serff-metadata.json
        └── submission-checklist.md
```

## Actuarial Methods

- **Chain-Ladder**: Industry-standard loss development method; projects ultimates by applying
  historical age-to-age development factors to the latest diagonal
- **Bornhuetter-Ferguson**: Blends actual development with an a priori expected loss ratio;
  reduces sensitivity to immature data for recent accident years
- **Credibility Weighting**: Per ASOP No. 25; uses `Z = sqrt(n/1082)` (90/10 normal criterion)
  to blend company experience with industry benchmarks
- **Severity/Frequency Trending**: Per ASOP No. 13; log-linear regression on accident year
  average severity and frequency to project losses to the future policy period
- **On-Level Premium**: Rate history applied to bring historical premiums to current rate level

## Compliance Standards

This pipeline follows:
- **ASOP No. 1** — Introductory Actuarial Standard of Practice
- **ASOP No. 13** — Trending Procedures in P&C Insurance
- **ASOP No. 25** — Credibility Procedures
- **ASOP No. 41** — Actuarial Communications
- **ASOP No. 43** — Property/Casualty Unpaid Claim Estimates
