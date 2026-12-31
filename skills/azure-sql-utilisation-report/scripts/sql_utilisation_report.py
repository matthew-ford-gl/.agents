#!/usr/bin/env python3
"""Azure SQL utilisation report for one resource group.

Covers elastic pools and standalone databases: CPU (5-minute samples, sustained
saturation detection), storage fill per pool and per database, recent
configuration writes, and per-resource recommendations. Writes a self-contained
HTML file (and optionally JSON). Read-only: only `az` list/show/metrics calls.

Requires: Azure CLI (logged in), Python 3.9+. No third-party packages.
"""
import argparse, datetime as dt, html, json, shutil, subprocess, sys
from urllib.parse import unquote
from concurrent.futures import ThreadPoolExecutor

AZ = shutil.which("az") or shutil.which("az.cmd")
GB = 2 ** 30
VCORE_STEPS = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 32, 40, 80, 128]
DTU_TIERS = {"basic", "standard", "premium"}
_warned = set()


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def az(args, sub=None, retries=3, quiet=False):
    cmd = [AZ, *args, "-o", "json"] + (["--subscription", sub] if sub else [])
    err = ""
    for _ in range(retries):
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 and (r.stdout or "").strip():
            try:
                return json.loads(r.stdout)
            except ValueError:
                pass
        err = (r.stderr or "").strip()
    if err and not quiet and err[:80] not in _warned:
        _warned.add(err[:80])
        log("az warning: " + err.splitlines()[-1][:200])
    return None


def rest_list(url):
    out, params = [], ["api-version=2021-11-01"]
    while url:
        r = az(["rest", "--method", "get", "--url", url, "--url-parameters", *params])
        if not r:
            break
        out += r.get("value", [])
        nxt = r.get("nextLink")
        if not nxt:
            break
        url, _, q = nxt.partition("?")
        params = [unquote(p) for p in q.split("&") if p]
    return out


def find_subscription(rg, given):
    if given:
        return given
    cur = az(["account", "show"], quiet=True)
    subs = [s["id"] for s in (az(["account", "list", "--all"]) or []) if s.get("state") == "Enabled"]
    if cur:
        subs.sort(key=lambda s: s != cur["id"])
    hits = [s for s in subs if az(["group", "exists", "-n", rg], sub=s, retries=1, quiet=True) is True]
    if len(hits) == 1:
        return hits[0]
    sys.exit(f"Resource group '{rg}' found in {len(hits)} subscriptions {hits}; pass --subscription." if hits
             else f"Resource group '{rg}' not found in any enabled subscription.")


def metrics(rid, names, interval, offset, aggs, sub):
    m = az(["monitor", "metrics", "list", "--resource", rid, "--metric", *names, "--aggregation", *aggs,
            "--interval", interval, "--offset", offset], sub=sub)
    out = {n: [] for n in names}
    for v in (m or {}).get("value", []):
        ts = v.get("timeseries") or []
        if ts:
            out[v["name"]["value"]] = ts[0].get("data", [])
    return out


def parse_ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def runs_of(pts, hi):
    """Consecutive 5-minute samples with average >= hi -> (start_ts, minutes, avg, peak)."""
    res, cur = [], []
    for p in pts + [None]:
        if p and p["avg"] >= hi:
            cur.append(p)
        elif cur:
            res.append((cur[0]["ts"], 5 * len(cur), sum(x["avg"] for x in cur) / len(cur), max(x["max"] for x in cur)))
            cur = []
    return res


def analyse_cpu(data, hi, sustain):
    pts = [{"ts": d["timeStamp"], "avg": d.get("average") or 0.0, "max": d.get("maximum") or 0.0} for d in data]
    if not pts:
        return None
    days = {}
    for p in pts:
        days.setdefault(p["ts"][:10], []).append(p)
    daily = {d: dict(avg=sum(x["avg"] for x in v) / len(v), max=max(x["max"] for x in v), zero=max(x["max"] for x in v) == 0)
             for d, v in days.items()}
    zero_days = [d for d, v in daily.items() if v["zero"]]
    active = [p for p in pts if not daily[p["ts"][:10]]["zero"]]
    all_zero = not active
    use = pts if all_zero else active
    avgs = sorted(p["avg"] for p in use)
    runs = runs_of(use, hi)
    events = [r for r in runs if r[1] >= sustain]
    last = use[-288:]
    prior = use[:-288]
    last_avg = sum(p["avg"] for p in last) / len(last)
    prior_avg = sum(p["avg"] for p in prior) / len(prior) if prior else None
    return dict(
        avg=sum(avgs) / len(avgs), p95=avgs[int(len(avgs) * .95)], p99=avgs[int(len(avgs) * .99)],
        max=max(p["max"] for p in use), pct_hi=100 * sum(a >= hi for a in avgs) / len(avgs),
        hrs_hi=sum(a >= hi for a in avgs) * 5 / 60, longest=max([r[1] for r in runs] or [0]), events=events,
        last24_avg=last_avg, prior_avg=prior_avg, zero_days=zero_days, all_zero=all_zero, daily=daily,
        surge=bool(prior_avg is not None and last_avg >= 40 and last_avg > 3 * max(prior_avg, 5)))


def next_size(cap, up=True):
    if cap not in VCORE_STEPS:
        return None
    i = VCORE_STEPS.index(cap) + (1 if up else -1)
    return VCORE_STEPS[i] if 0 <= i < len(VCORE_STEPS) else None


def recommend(e, args):
    recs = []
    c, kind = e.get("cpu"), e["kind"]
    unit = "DTU" if e.get("dtu") else "CPU"
    if c is None:
        recs.append(("warn", f"No {unit} metric data returned."))
    elif c["all_zero"]:
        recs.append(("warn", f"{unit} reads 0% for the whole window. Metrics gap or unused; verify."))
    else:
        if c["events"] or c["pct_hi"] >= 2:
            n = next_size(e["cap"]) if kind == "pool" and not e.get("dtu") else None
            step = f" Next size up: {n} vCores." if n else " Scale up one step."
            recs.append(("bad", f"SKU UP: {unit} at {args.cpu_hi:.0f}%+ for {c['hrs_hi']:.1f} h in the window. "
                                f"Longest unbroken run {c['longest']} min, {len(c['events'])} run(s) of {args.sustain_min}+ min." + step))
        elif c["pct_hi"] >= 0.25:
            recs.append(("warn", f"Watch: brief {unit} spikes to {args.cpu_hi:.0f}%+ ({c['hrs_hi']:.1f} h total, "
                                 f"longest {c['longest']} min). Not sustained."))
        elif c["p95"] < 10 and c["max"] < 50:
            n = next_size(e["cap"], up=False) if kind == "pool" and not e.get("dtu") else None
            recs.append(("info", f"Scale-down candidate: p95 {c['p95']:.0f}%, max {c['max']:.0f}%."
                                 + (f" Next size down: {n} vCores." if n else "")
                                 + (" Replicas: keep in step with the primary if you rely on failover." if e.get("replica") else "")))
        if c["surge"]:
            recs.append(("warn", f"Recent surge: last 24 h average {c['last24_avg']:.0f}% vs {c['prior_avg']:.0f}% before. "
                                 "Find the cause before treating it as new baseline."))
        if c["zero_days"] and c["max"] >= 5:
            recs.append(("info", f"{len(c['zero_days'])} day(s) read exactly 0% and were excluded from statistics: {', '.join(sorted(c['zero_days']))}."))
    if e.get("fill") is not None:
        f = e["fill"]
        if f >= args.sto_bad:
            recs.append(("bad", f"Storage at {f:.0f}% of max size. Raise max size."))
        elif f >= args.sto_warn:
            recs.append(("warn", f"Storage at {f:.0f}% of max size. Plan an increase."))
    if e.get("writes"):
        recs.append(("info", f"{len(e['writes'])} configuration write(s) in the window (latest {e['writes'][0]['time'][:16]}Z by {e['writes'][0]['caller']}). "
                             "CPU history before that may reflect a previous size."))
    if not recs:
        recs.append(("ok", "No change needed."))
    return recs


def collect(args, sub):
    rg, off = args.resource_group, f"{args.days}d"
    base = f"https://management.azure.com/subscriptions/{sub}/resourceGroups/{rg}/providers/Microsoft.Sql/servers"
    servers = [s["name"] for s in (az(["resource", "list", "-g", rg, "--resource-type", "Microsoft.Sql/servers"], sub=sub) or [])]
    if not servers:
        sys.exit(f"No SQL servers in resource group '{rg}' (subscription {sub}).")
    log(f"{len(servers)} SQL server(s): {', '.join(servers)}")
    pools, dbs = [], []
    for s in servers:
        for p in rest_list(f"{base}/{s}/elasticPools"):
            p["_server"] = s
            pools.append(p)
        for d in rest_list(f"{base}/{s}/databases"):
            if d["name"] != "master":
                d["_server"] = s
                dbs.append(d)
    log(f"{len(pools)} elastic pool(s), {len(dbs)} database(s)")

    writes = {}
    ev = az(["monitor", "activity-log", "list", "-g", rg, "--offset", off, "--status", "Succeeded", "--max-events", "5000"], sub=sub) or []
    for x in ev:
        op = (x.get("operationName") or {}).get("value", "")
        rid = (x.get("resourceId") or "").lower()
        if op.lower().startswith("microsoft.sql") and op.lower().endswith("/write") and ("/elasticpools/" in rid or "/databases/" in rid):
            writes.setdefault(rid, []).append(dict(time=x["eventTimestamp"], caller=x.get("caller") or "unknown", op=op))
    for v in writes.values():
        v.sort(key=lambda w: w["time"], reverse=True)

    def pool_job(p):
        rid, sku = p["id"], p.get("sku") or {}
        pr = p.get("properties", {})
        dtu = (sku.get("tier") or "").lower() in DTU_TIERS
        cpu = metrics(rid, ["dtu_consumption_percent" if dtu else "cpu_percent"], "PT5M", off, ["Average", "Maximum"], sub)
        sto = metrics(rid, ["storage_percent", "storage_used"], "PT1H", off, ["Maximum"], sub)
        lim = metrics(rid, ["workers_percent", "sessions_percent"], "PT1H", off, ["Maximum"], sub)
        used = [d.get("maximum") for d in sto.get("storage_used", []) if d.get("maximum") is not None]
        maxb = pr.get("maxSizeBytes") or 0
        mine = [d for d in dbs if (d["properties"].get("elasticPoolId") or "").lower() == rid.lower()]
        e = dict(kind="pool", server=p["_server"], name=p["name"], sku=sku.get("name"), tier=sku.get("tier"), cap=sku.get("capacity"),
                 dtu=dtu, replica="replica" in p["_server"].lower() or any(d["properties"].get("secondaryType") for d in mine),
                 max_gb=maxb / GB, used_now_gb=(used[-1] / GB if used else None), used_peak_gb=(max(used) / GB if used else None),
                 ndb=len(mine), commit_gb=sum(d["properties"].get("maxSizeBytes") or 0 for d in mine) / GB,
                 per_db=pr.get("perDatabaseSettings"),
                 workers_max=max([d.get("maximum") or 0 for d in lim.get("workers_percent", [])] or [0]),
                 sessions_max=max([d.get("maximum") or 0 for d in lim.get("sessions_percent", [])] or [0]),
                 cpu=analyse_cpu(next(iter(cpu.values())), args.cpu_hi, args.sustain_min), writes=writes.get(rid.lower(), []))
        e["fill"] = (e["used_peak_gb"] / e["max_gb"] * 100) if e["max_gb"] and e["used_peak_gb"] is not None else None
        return e

    def sa_job(d):
        rid, sku = d["id"], d.get("sku") or {}
        dtu = (sku.get("tier") or "").lower() in DTU_TIERS
        cpu = metrics(rid, ["dtu_consumption_percent" if dtu else "cpu_percent"], "PT5M", off, ["Average", "Maximum"], sub)
        e = dict(kind="db", server=d["_server"], name=d["name"], sku=sku.get("name"), tier=sku.get("tier"), cap=sku.get("capacity"), dtu=dtu,
                 replica=bool(d["properties"].get("secondaryType")), cpu=analyse_cpu(next(iter(cpu.values())), args.cpu_hi, args.sustain_min),
                 writes=writes.get(rid.lower(), []))
        return e

    def db_job(d):
        mx = d["properties"].get("maxSizeBytes") or 0
        used = None
        if not args.skip_db_storage:
            s = metrics(d["id"], ["storage"], "PT1H", f"{args.db_days}d", ["Maximum"], sub)["storage"]
            vals = [x["maximum"] for x in s if x.get("maximum") is not None]
            used = max(vals) if vals else None
        pool = (d["properties"].get("elasticPoolId") or "").split("/")[-1]
        return dict(server=d["_server"], name=d["name"], pool=pool, max_gb=mx / GB, used_gb=(used / GB if used is not None else None),
                    fill=(used / mx * 100 if used is not None and mx else None))

    log("Collecting pool metrics...")
    with ThreadPoolExecutor(8) as ex:
        pool_rows = list(ex.map(pool_job, pools))
    standalone = [d for d in dbs if not d["properties"].get("elasticPoolId") and (d.get("sku") or {}).get("tier") != "System"]
    log(f"Collecting CPU for {len(standalone)} standalone database(s)...")
    with ThreadPoolExecutor(8) as ex:
        sa_rows = list(ex.map(sa_job, standalone))
    log("Collecting database storage..." + (" (skipped)" if args.skip_db_storage else ""))
    with ThreadPoolExecutor(12) as ex:
        db_rows = list(ex.map(db_job, dbs))
    for e in pool_rows + sa_rows:
        e["recs"] = recommend(e, args)
    return pool_rows, sa_rows, db_rows


CSS = """
:root{color-scheme:dark}
body{font:14px/1.45 Segoe UI,Arial,sans-serif;margin:0;background:#0f1419;color:#e1e6ee}
header{background:#0b1f3d;color:#fff;padding:22px 32px;border-bottom:1px solid #26364d}header h1{margin:0;font-size:22px}header p{margin:4px 0 0;opacity:.75}
main{padding:24px 32px;max-width:1300px;margin:auto}section{background:#171d26;border:1px solid #232c38;border-radius:8px;padding:18px 22px;margin-bottom:22px}
h2{margin:0 0 10px;font-size:17px;color:#fff}table{border-collapse:collapse;width:100%}th,td{padding:6px 10px;border-bottom:1px solid #263040;text-align:left;vertical-align:top}
th{background:#202938;color:#aeb9c9;font-size:12px;text-transform:uppercase;letter-spacing:.03em;position:sticky;top:0}small{color:#8b97a8}
.bar{position:relative;background:#2a3444;border-radius:4px;height:18px;min-width:120px}.bar .fill{height:100%;border-radius:4px}
.bar span{position:absolute;left:6px;top:0;font-size:12px;line-height:18px;font-weight:600;color:#fff;text-shadow:0 0 3px #000}
.ok{color:#4ade80}.fill.ok{background:#1f8a4c}.warn{color:#fbbf24}.fill.warn{background:#b7791f}.bad{color:#f87171;font-weight:600}.fill.bad{background:#c53030}
td.h{text-align:center;font-weight:600}td.h.ok{background:#12301f;color:#4ade80}td.h.warn{background:#3a2e0e;color:#fbbf24}td.h.bad{background:#401818;color:#f87171}td.nodata{background:#2a3038;color:#8b97a8}
.pill{padding:5px 10px;border-radius:6px;margin:2px 0}.pill.bad{background:#401818;color:#fca5a5}.pill.warn{background:#3a2e0e;color:#fde68a}
.pill.ok{background:#12301f;color:#86efac}.pill.info{background:#15294a;color:#93c5fd}
.note{background:#2b2410;border-left:4px solid #d69e0b;padding:10px 14px;margin:8px 0;border-radius:4px}.crit{background:#3a1717;border-left-color:#ef4444}
.good{background:#12301f;border-left-color:#22c55e}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px;align-items:center}
input,select{padding:6px 10px;background:#0f1419;color:#e1e6ee;border:1px solid #34425a;border-radius:4px}input{width:260px}
.scroll{max-height:560px;overflow:auto}th.s{cursor:pointer}th.s:hover{color:#fff}#cnt{color:#8b97a8}
"""
JS = """
function flt(){
 var q=document.getElementById('f').value.toLowerCase(),sv=document.getElementById('fs').value,pl=document.getElementById('fp').value,
 mn=parseFloat(document.getElementById('ff').value)||0,jr=document.getElementById('fj').value,n=0;
 document.querySelectorAll('#t tbody tr').forEach(function(r){var c=r.cells,nm=c[1].textContent,
  ok=(!q||r.textContent.toLowerCase().indexOf(q)>=0)&&(!sv||c[0].textContent===sv)&&(!pl||c[2].textContent===pl)&&(parseFloat(c[5].dataset.v)>=mn)&&
  (!jr||(jr==='j'?/_journal$/i.test(nm):!/_journal$/i.test(nm)));
  r.style.display=ok?'':'none';if(ok)n++});
 document.getElementById('cnt').textContent=n+' shown'}
document.querySelectorAll('#t th').forEach(function(h,i){h.onclick=function(){var b=document.querySelector('#t tbody'),rs=Array.prototype.slice.call(b.rows),d=h.dir=-(h.dir||-1);
rs.sort(function(x,y){var a=x.cells[i],c=y.cells[i],av=a.dataset.v,cv=c.dataset.v;return (av?av-cv:a.textContent.localeCompare(c.textContent))*d*-1});rs.forEach(function(r){b.appendChild(r)})}});
flt();
"""


def e_(s):
    return html.escape(str(s))


def level(v, warn, bad):
    return "bad" if v >= bad else "warn" if v >= warn else "ok"


def bar(pct, args):
    pct = min(pct, 100)
    return f'<div class="bar"><div class="fill {level(pct, args.sto_warn, args.sto_bad)}" style="width:{pct:.0f}%"></div><span>{pct:.0f}%</span></div>'


def label(e):
    size = f"{e['cap']} {'DTU' if e['dtu'] else 'vCores'}" if e.get("cap") else (e.get("sku") or "")
    return f"<b>{e_(e['server'])}</b><br><small>{e_(e['name'])} · {e_(size)}{' · replica' if e.get('replica') else ''}</small>"


def render(args, sub, pool_rows, sa_rows, db_rows, now):
    cpu_rows = [e for e in pool_rows + sa_rows if e["cpu"]]
    findings = []
    for e in pool_rows + sa_rows:
        for lvl, t in e["recs"]:
            if lvl in ("bad", "warn") or (lvl == "info" and t.startswith("Scale-down") and not e.get("replica")):
                findings.append((lvl, f"<b>{e_(e['server'])} / {e_(e['name'])}</b>: {e_(t)}"))
    order = {"bad": 0, "warn": 1, "info": 2}
    findings.sort(key=lambda x: order[x[0]])
    hot = [d for d in db_rows if d["fill"] is not None and d["fill"] >= args.sto_warn]
    if hot:
        findings.append(("warn", f"<b>{len(hot)} of {len(db_rows)} databases</b> are {args.sto_warn:.0f}%+ full against their own max size (see table below)."))
    if args.skip_db_storage:
        findings.append(("info", "Database storage was skipped (--skip-db-storage); pool storage is still shown."))
    fhtml = "".join(f'<div class="note {"crit" if l == "bad" else "" if l == "warn" else "good"}">{t}</div>' for l, t in findings) or \
        '<div class="note good">Nothing needs changing on the thresholds used.</div>'

    rec_t = "".join(f"<tr><td>{label(e)}</td><td>{'pool' if e['kind'] == 'pool' else 'database'}</td><td>"
                    + "".join(f'<div class="pill {l}">{e_(t)}</div>' for l, t in e["recs"]) + "</td></tr>" for e in pool_rows + sa_rows)

    def cpu_tr(e):
        c = e["cpu"]
        return (f"<tr><td>{label(e)}</td><td>{c['avg']:.1f}%</td><td>{c['p95']:.0f}%</td><td>{c['p99']:.0f}%</td><td>{c['max']:.0f}%</td>"
                f"<td class='{level(c['pct_hi'], 0.25, 2)}'>{c['pct_hi']:.1f}% ({c['hrs_hi']:.1f} h)</td>"
                f"<td class='{'bad' if c['longest'] >= args.sustain_min else 'ok'}'>{c['longest']} min</td><td>{len(c['events'])}</td>"
                f"<td>{c['last24_avg']:.0f}%</td></tr>")
    cpu_t = "".join(cpu_tr(e) for e in cpu_rows)

    ev_rows = []
    for e in cpu_rows:
        for ts, mins, avg, peak in sorted(e["cpu"]["events"], reverse=True):
            ev_rows.append(f"<tr><td>{label(e)}</td><td>{e_(ts[:16])}Z</td><td>{mins} min ({mins / 60:.1f} h)</td><td>{avg:.0f}%</td><td>{peak:.0f}%</td></tr>")
    ev_t = "".join(ev_rows) or f"<tr><td colspan=5>No run of {args.sustain_min}+ minutes at {args.cpu_hi:.0f}%+.</td></tr>"

    dates = sorted({d for e in cpu_rows for d in e["cpu"]["daily"]})
    heat = ""
    for e in cpu_rows:
        cells = ""
        for d in dates:
            v = e["cpu"]["daily"].get(d)
            cells += '<td class="h"></td>' if v is None else ('<td class="h nodata">0*</td>' if v["zero"] else
                                                              f'<td class="h {level(v["max"], 60, args.cpu_hi)}">{v["max"]:.0f}</td>')
        heat += f"<tr><td>{label(e)}</td>{cells}</tr>"
    heat_h = "".join(f"<th>{dt.date.fromisoformat(d).strftime('%a %d %b')}</th>" for d in dates)

    sto = ""
    for e in pool_rows:
        if e["used_now_gb"] is None or not e["max_gb"]:
            continue
        sto += (f"<tr><td>{label(e)}</td><td>{e['ndb']}</td><td>{e['used_now_gb']:.0f} / {e['max_gb']:.0f} GB</td>"
                f"<td>{bar(e['used_now_gb'] / e['max_gb'] * 100, args)}</td><td>{e['used_peak_gb']:.0f} GB ({e['fill']:.0f}%)</td>"
                f"<td>{e['commit_gb']:.0f} GB</td><td>{e['workers_max']:.0f}% / {e['sessions_max']:.0f}%</td></tr>")

    dbs = sorted(db_rows, key=lambda d: -(d["fill"] if d["fill"] is not None else -1))
    def db_tr(d):
        used = "n/a" if d["used_gb"] is None else "%.2f GB" % d["used_gb"]
        fill = "n/a" if d["fill"] is None else bar(d["fill"], args)
        return (f"<tr><td>{e_(d['server'])}</td><td>{e_(d['name'])}</td><td>{e_(d['pool'] or '-')}</td>"
                f"<td data-v='{d['used_gb'] or 0:.3f}'>{used}</td><td data-v='{d['max_gb']:.0f}'>{d['max_gb']:.0f} GB</td>"
                f"<td data-v='{d['fill'] or 0:.2f}'>{fill}</td></tr>")
    db_t = "".join(db_tr(d) for d in dbs)

    opt = lambda vals: "".join(f'<option value="{e_(v)}">{e_(v)}</option>' for v in sorted(set(vals)) if v)
    filters = ('<div class="filters"><input id="f" placeholder="Search name, server, pool..." oninput="flt()">'
               f'<select id="fs" onchange="flt()"><option value="">All servers</option>{opt(d["server"] for d in dbs)}</select>'
               f'<select id="fp" onchange="flt()"><option value="">All pools</option>{opt(d["pool"] for d in dbs)}</select>'
               '<select id="ff" onchange="flt()"><option value="0">Any fill</option><option value="50">50%+ full</option>'
               f'<option value="{args.sto_warn:.0f}">{args.sto_warn:.0f}%+ full</option><option value="{args.sto_bad:.0f}">{args.sto_bad:.0f}%+ full</option></select>'
               '<select id="fj" onchange="flt()"><option value="">Data + journal</option><option value="d">Data only</option><option value="j">Journal only</option></select>'
               '<span id="cnt"></span></div>')

    wr = "".join(f"<tr><td>{e_(w['time'][:16])}Z</td><td>{label(e)}</td><td>{e_(w['caller'])}</td></tr>"
                 for e in pool_rows + sa_rows for w in e["writes"])
    wr_sec = (f"<section><h2>Configuration writes in the window</h2><table><tr><th>Time</th><th>Resource</th><th>Caller</th></tr>{wr}</table>"
              "<p><small>Writes include resizes and any other property change. Compare with CPU history before trusting it for the current size.</small></p></section>") if wr else ""

    sa_note = f"{len(sa_rows)} standalone database(s) analysed for CPU/DTU; pooled databases are covered by their pool." if sa_rows else \
        "All databases are pooled, so CPU is analysed per pool."
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{e_(args.resource_group)} SQL utilisation</title><style>{CSS}</style></head><body>
<header><h1>{e_(args.resource_group)}: SQL utilisation and sizing</h1><p>Subscription {e_(sub)} · generated {now:%Y-%m-%d %H:%M} UTC ·
CPU: {args.days} days at 5-min samples · saturation = {args.cpu_hi:.0f}%+ ({args.sustain_min}+ min = sustained) · storage amber {args.sto_warn:.0f}%, red {args.sto_bad:.0f}%</p></header><main>
<section><h2>Key findings</h2>{fhtml}<p><small>{e_(sa_note)}</small></p></section>
<section><h2>Recommendations</h2><table><tr><th>Resource</th><th>Type</th><th>Assessment</th></tr>{rec_t}</table></section>
<section><h2>CPU / DTU ({args.days} days, 5-min samples, zero-data days excluded)</h2><table><tr><th>Resource</th><th>Avg</th><th>p95</th><th>p99</th><th>Max</th><th>Time at {args.cpu_hi:.0f}%+</th><th>Longest run</th><th>Runs {args.sustain_min}+ min</th><th>Last 24 h avg</th></tr>{cpu_t}</table>
<p><small>Sizes shown are as read now. If a resource was resized inside the window, earlier history reflects the older size.</small></p></section>
<section><h2>Sustained saturation events</h2><table><tr><th>Resource</th><th>Start (UTC)</th><th>Duration</th><th>Avg</th><th>Peak</th></tr>{ev_t}</table></section>
<section><h2>Daily peak CPU %</h2><table><tr><th>Resource</th>{heat_h}</tr>{heat}</table><p><small>Grey 0* = day reads exactly 0% (likely missing data). Days are UTC; first and last may be partial.</small></p></section>
{wr_sec}
<section><h2>Storage by pool</h2><table><tr><th>Pool</th><th>Databases</th><th>Used now / max</th><th>Fill</th><th>Window peak</th><th>Sum of DB max sizes</th><th>Peak workers / sessions</th></tr>{sto or '<tr><td colspan=7>No pools.</td></tr>'}</table></section>
<section><h2>Storage by database ({len(dbs)} databases, sorted by % of own max size)</h2>{filters}<div class="scroll"><table id="t"><thead><tr><th class="s">Server</th><th class="s">Database</th><th class="s">Pool</th><th class="s">Used (peak {args.db_days}d)</th><th class="s">Max</th><th class="s">Fill</th></tr></thead><tbody>{db_t}</tbody></table></div></section>
</main><script>{JS}</script></body></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-g", "--resource-group", required=True)
    ap.add_argument("-s", "--subscription", help="id or name; auto-detected from the resource group if omitted")
    ap.add_argument("--days", type=int, default=7, help="CPU/storage window, 1-30 (default 7)")
    ap.add_argument("--out", help="HTML output path (default ./sql-report-<rg>-<date>.html)")
    ap.add_argument("--json", help="also write a JSON summary to this path")
    ap.add_argument("--cpu-hi", type=float, default=90, help="saturation threshold %% (default 90)")
    ap.add_argument("--sustain-min", type=int, default=30, help="minutes at saturation to count as sustained (default 30)")
    ap.add_argument("--sto-warn", type=float, default=70)
    ap.add_argument("--sto-bad", type=float, default=85)
    ap.add_argument("--skip-db-storage", action="store_true", help="skip per-database storage metrics (much faster)")
    ap.add_argument("--db-days", type=int, default=1, help="window for per-database storage peak (default 1)")
    args = ap.parse_args()
    if not AZ:
        sys.exit("Azure CLI (az) not found on PATH.")
    args.days = max(1, min(args.days, 30))
    if not az(["account", "show"], quiet=True):
        sys.exit("Not logged in. Run: az login")
    sub = find_subscription(args.resource_group, args.subscription)
    log(f"Subscription: {sub}")
    pool_rows, sa_rows, db_rows = collect(args, sub)
    now = dt.datetime.now(dt.timezone.utc)
    out = args.out or f"sql-report-{args.resource_group}-{now:%Y%m%d}.html"
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(args, sub, pool_rows, sa_rows, db_rows, now))
    if args.json:
        slim = lambda e: {k: (v if k != "cpu" or v is None else {kk: vv for kk, vv in v.items() if kk != "daily"}) for k, v in e.items()}
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(dict(resource_group=args.resource_group, subscription=sub, generated=now.isoformat(), pools=[slim(e) for e in pool_rows],
                           standalone=[slim(e) for e in sa_rows], databases=db_rows), f, indent=1, default=str)
    print(out)


if __name__ == "__main__":
    main()
