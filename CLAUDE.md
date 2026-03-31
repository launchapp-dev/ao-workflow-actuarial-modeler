# Actuarial Modeler — Agent Context

## What This Project Does

Autonomous actuarial loss modeling pipeline with four workflows:
1. **annual-rate-filing** — Full actuarial cycle: claims ingestion → triangles → reserves →
   rate indication → regulatory filing package
2. **monthly-reserve-update** — Monthly refresh of reserves with latest claims data
3. **quarterly-loss-development** — Lightweight quarterly actual-vs-expected development check
4. **rate-indication-only** — Rate indication for management reporting without regulatory filing

## Actuarial Glossary

| Term | Definition |
|---|---|
| **Accident Year (AY)** | Calendar year in which the loss-causing event occurred |
| **Development Age** | Months elapsed since the start of the accident year |
| **Loss Triangle** | Matrix of cumulative losses indexed by AY × development age |
| **IBNR** | Incurred But Not Reported — reserve for unknown future claim development |
| **Chain-Ladder** | Method that applies historical age-to-age factors to project ultimates |
| **Bornhuetter-Ferguson (BF)** | Method blending actual data with a priori loss ratio expectations |
| **Credibility (Z)** | Weight given to company experience vs industry benchmark (0 to 1) |
| **Rate Indication** | Required premium change to restore target loss ratio |
| **On-Level Premium** | Historical premium adjusted to current rate level |
| **Loss Ratio** | Losses / Earned Premium |
| **Permissible Loss Ratio** | 1 - variable expenses - profit provision |
| **A Priori Loss Ratio** | Expected loss ratio used as BF complement (from pricing or industry) |
| **Tail Factor** | Factor accounting for development beyond the oldest available diagonal |
| **SERFF** | System for Electronic Rate and Form Filing (state insurance department portal) |

## Data Files (source of truth — human maintained)

| File | Purpose |
|---|---|
| `data/claims/raw-claims.json` | Raw claims extract — add new records monthly |
| `data/rates/exposures.json` | Earned premium and exposure counts by accident year |
| `data/rates/rate-level-history.json` | Rate changes by effective date for on-level calculation |
| `data/rates/a-priori-loss-ratios.json` | Expected loss ratios by LOB — update annually |
| `data/rates/tail-factors.json` | Ultimate tail factors by LOB — update with each study |
| `data/rates/industry-benchmarks.json` | Industry loss ratios for credibility complement |
| `data/rates/expense-structure.json` | Fixed/variable expense ratios and profit provision |
| `data/rates/prior-reserves.json` | Prior period selected IBNR for year-over-year comparison |
| `data/rates/filing-config.json` | State, LOB, effective date, company details for filings |

## Generated Files (written by agents — do not hand-edit)

| File | Written By |
|---|---|
| `data/claims/clean-claims.json` | `claims-cleaner` — validated, normalized claims |
| `data/claims/data-quality-report.json` | `claims-cleaner` — error and warning counts |
| `data/triangles/<lob>-*-triangle.json` | `triangle-builder` — development triangles |
| `data/triangles/<lob>-development-factors.json` | `development-estimator` — selected factors |
| `data/triangles/<lob>-ultimates.json` | `development-estimator` — CL and BF ultimates |
| `data/triangles/<lob>-reserve-summary.json` | `development-estimator` — IBNR with adequacy assessment |
| `data/rates/distribution-fits.json` | `distribution-fitter` — severity/frequency model results |
| `data/rates/rate-indication.json` | `rate-calculator` — full ratemaking calculation |
| `reports/reserve-studies/` | `development-estimator`, `reserve-reviewer` |
| `reports/rate-filings/` | `filing-preparer`, `reserve-reviewer` |

## Decision Flow

```
check-reserve-adequacy verdict:
  adequate   → proceed to fit-distributions (normal path)
  marginal   → proceed to fit-distributions (document in study)
  deficient  → STOP: escalate-reserve-deficiency (manual gate)

check-rate-indication verdict:
  decrease            → prepare-filing (document the redundancy)
  adequate            → prepare-filing (no action filing)
  moderate-increase   → prepare-filing (standard filing)
  significant-increase → STOP: request-additional-data (manual gate, then continue)

review-filing verdict:
  approved  → finalize-filing (submission ready)
  rework    → revise-filing → re-review (max 2 rework cycles)
  escalate  → STOP: escalate-filing-review (Appointed Actuary review)
```

## Lines of Business

The pipeline handles any LOB present in the claims data. Default sample data includes:
- `commercial-auto` — Commercial automobile liability and physical damage
- `workers-comp` — Workers compensation
- `general-liability` — Commercial general liability

## Actuarial Standards of Practice (ASOPs) Applied

| ASOP | Subject | Where Applied |
|---|---|---|
| ASOP 1 | Introduction | All communications |
| ASOP 13 | Trending | `rate-calculator`: trend period and factors |
| ASOP 25 | Credibility | `rate-calculator`: Z = sqrt(n/1082) standard |
| ASOP 41 | Communications | `filing-preparer`: memorandum format |
| ASOP 43 | P/C Unpaid Claims | `development-estimator`: reserve selection |

## Running Individual Workflows

```bash
# Full annual filing cycle (queued dispatch)
ao queue enqueue \
  --title "annual-filing-2026" \
  --description "Annual rate filing effective 2026-07-01" \
  --workflow-ref annual-rate-filing

# Direct workflow run
ao workflow run monthly-reserve-update
ao workflow run quarterly-loss-development
ao workflow run rate-indication-only

# Check queue and task status
ao queue list
ao task list
ao daemon stream --pretty
```

## Threshold Configuration

Key numeric thresholds are embedded in source data files (not hardcoded in agents):
- Reserve deficiency escalation: $5,000,000 (checked in `check-reserve-adequacy` directive)
- Credibility standard: 1,082 claims (ASOP No. 25, 90/10 normal criterion)
- Rate indication bands: -5%, +5%, +15% (defined in `check-rate-indication` directive)
- Data quality error threshold: 10% error rate triggers a data quality warning
- A/E ratio watch threshold: > 1.1 or < 0.9 flagged in quarterly development report

To change thresholds, update the relevant phase directive in `.ao/workflows/phases.yaml`.
