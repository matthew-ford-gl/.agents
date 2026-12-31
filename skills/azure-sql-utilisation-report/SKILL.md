---
name: azure-sql-utilisation-report
description: "Generate an HTML utilisation and sizing report for the Azure SQL elastic pools and databases in one resource group: 7-day CPU/DTU averages, p95/p99, sustained-saturation runs with timestamps, recent-surge and zero-data-day detection, storage fill per pool and per database, recent configuration writes, and per-resource scale-up/scale-down recommendations. Use when asked for an Azure SQL utilisation, capacity, sizing, or right-sizing report, which SQL pools or databases need a SKU change or more storage, or how full SQL storage is. Not for: Managed Instances, query-level tuning, cost/spend analysis (use cost-analysis), or making any change to the resources."
---

# Azure SQL utilisation report

Read-only. Runs `az` list/show/metrics/activity-log calls only. Never resizes or edits anything.

## Run it

```sh
python <this-skill-dir>/scripts/sql_utilisation_report.py -g <resource-group> [options]
```

Prerequisites: Azure CLI on PATH and logged in (`az login`), Python 3.9+. No packages to install.

| Option | Default | Notes |
|---|---|---|
| `-g/--resource-group` | required | |
| `-s/--subscription` | auto | Searches enabled subscriptions for the resource group. Fails with the list if it matches several. |
| `--days` | 7 | 1 to 30. CPU window at 5-minute samples. |
| `--out` | `./sql-report-<rg>-<date>.html` | |
| `--json` | none | Also writes a JSON summary, useful for comparing runs. |
| `--cpu-hi` | 90 | CPU/DTU % counted as saturated. |
| `--sustain-min` | 30 | Minutes at saturation that count as a sustained event. |
| `--sto-warn` / `--sto-bad` | 70 / 85 | Storage fill thresholds. |
| `--skip-db-storage` | off | Skips per-database storage metrics. Use for a quick run. |
| `--db-days` | 1 | Window for the per-database storage peak. |

Timing: pool metrics take about a minute. Per-database storage is one metrics call per database, so about 20 minutes for ~700 databases. Use `--skip-db-storage` first when speed matters. A shell call may time out; run it in the background and poll.

Tell the user the output path afterwards (open it if they ask).

## What the report does

- Pools: CPU (or DTU) avg, p95, p99, max, time at saturation, longest run, count of sustained runs, last-24-hour average. A pool is flagged **SKU UP** when it has any sustained run or spends 2% or more of the window saturated. Scale-down is suggested when p95 is under 10% and max under 50%.
- Standalone (non-pooled) databases get the same CPU/DTU analysis. Pooled databases are covered by their pool.
- Storage: pool fill (current and window peak), every database's fill against its own max size.
- Flags a recent surge (last 24 h average at least 3x the earlier days), days that read exactly 0% (excluded from statistics as likely missing data), and configuration writes in the window (history before a resize reflects the old size).

## Reading and presenting results

- Lead with the findings: which resources need scaling up, which need storage, which look oversized.
- Check the sustained-events table before recommending a SKU change. Averages hide saturation.
- If a pool was resized in the window, say the history reflects the old size and suggest re-running in a few days.
- Replicas are idle by design. Do not recommend sizing them down without noting failover needs.
- Zero-data days and an all-zero resource are unverified: say so, do not present them as real zero load.
- Managed Instances are out of scope. Say so if the resource group has them.

## Limits

- Window max is 30 days. Metrics come from Azure Monitor, so gaps are possible.
- The caller shown for configuration writes is whatever the activity log records (often an object id).
