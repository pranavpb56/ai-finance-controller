"""
Reads ../report.json and writes dashboard.html - a single, standalone file
with the report data embedded, so it can be opened directly or dropped in
the repo with no server required.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

with open(os.path.join(ROOT, "report.json")) as f:
    report = json.load(f)

REPORT_JSON = json.dumps(report)

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI Finance Controller — Reconciliation Ledger</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;0,9..144,600;1,9..144,500&family=Source+Serif+4:wght@400;500&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{
  --void:#0B0A08;
  --panel:#15130F;
  --panel-2:#1C1912;
  --hairline:#2E2A21;
  --copper:#C2793C;
  --copper-bright:#E3A458;
  --amber:#E8B04B;
  --ink:#EDE6D8;
  --ink-dim:#A69C89;
  --ink-faint:#6E6656;
  --sage:#8A9B6E;
  --sage-dim:#5E6B4C;
  --rust:#B25A42;
  --rust-dim:#7A3D2C;
  --font-display:'Fraunces', serif;
  --font-body:'Source Serif 4', serif;
  --font-mono:'IBM Plex Mono', monospace;
}
*{box-sizing:border-box;margin:0;padding:0;}
body{
  background:var(--void);
  color:var(--ink);
  font-family:var(--font-body);
  line-height:1.6;
  padding:0 0 6rem;
}
.wrap{max-width:920px;margin:0 auto;padding:0 2rem;}

header.top{
  padding:3.5rem 2rem 2.5rem;
  border-bottom:1px solid var(--hairline);
  margin-bottom:3rem;
}
.eyebrow{
  font-family:var(--font-mono);
  font-size:12px;
  letter-spacing:.12em;
  text-transform:uppercase;
  color:var(--copper);
  margin-bottom:.9rem;
}
h1{
  font-family:var(--font-display);
  font-weight:500;
  font-size:clamp(28px,4vw,42px);
  color:var(--ink);
  max-width:16ch;
}
.sub{
  font-family:var(--font-mono);
  font-size:13px;
  color:var(--ink-faint);
  margin-top:.75rem;
}

.stamp{
  position:relative;
  width:100%;
  border:1px solid var(--hairline);
  background:var(--panel);
  padding:2.5rem 2rem;
  margin-bottom:1.5rem;
  display:flex;
  align-items:center;
  gap:2.5rem;
  flex-wrap:wrap;
}
.stamp-figure{flex-shrink:0;}
.stamp-num{
  font-family:var(--font-display);
  font-weight:600;
  font-size:76px;
  color:var(--copper-bright);
  line-height:1;
}
.stamp-num small{font-size:32px;font-weight:500;color:var(--copper);}
.stamp-label{
  font-family:var(--font-mono);
  font-size:12px;
  letter-spacing:.08em;
  text-transform:uppercase;
  color:var(--ink-dim);
  margin-top:.5rem;
}
.stamp-desc{
  flex:1;
  min-width:220px;
  font-size:15px;
  color:var(--ink-dim);
  border-left:1px solid var(--hairline);
  padding-left:2rem;
}
.stamp-desc b{color:var(--ink);font-weight:500;}

.stat-row{
  display:grid;
  grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
  gap:1px;
  background:var(--hairline);
  border:1px solid var(--hairline);
  margin-bottom:3rem;
}
.stat-cell{
  background:var(--panel);
  padding:1.3rem 1.4rem;
}
.stat-cell .v{
  font-family:var(--font-mono);
  font-size:22px;
  font-weight:600;
  color:var(--amber);
}
.stat-cell .l{
  font-family:var(--font-mono);
  font-size:11px;
  letter-spacing:.06em;
  text-transform:uppercase;
  color:var(--ink-faint);
  margin-top:.35rem;
}

section{margin-bottom:3.5rem;}
h2{
  font-family:var(--font-display);
  font-weight:500;
  font-size:20px;
  color:var(--ink);
  margin-bottom:1.2rem;
  display:flex;
  align-items:baseline;
  gap:.6rem;
}
h2 .count{
  font-family:var(--font-mono);
  font-size:12px;
  color:var(--ink-faint);
  font-weight:400;
}

table.ledger{
  width:100%;
  border-collapse:collapse;
  font-family:var(--font-mono);
  font-size:13px;
}
table.ledger th{
  text-align:left;
  font-weight:500;
  font-size:11px;
  letter-spacing:.06em;
  text-transform:uppercase;
  color:var(--ink-faint);
  border-bottom:1px solid var(--hairline);
  padding:.6rem .8rem;
}
table.ledger td{
  padding:.65rem .8rem;
  border-bottom:1px solid var(--hairline);
  color:var(--ink-dim);
}
table.ledger tr:hover td{background:var(--panel);}
table.ledger td.num{text-align:right;color:var(--ink);}
.bar-track{
  width:80px;height:6px;background:var(--panel-2);
  display:inline-block;vertical-align:middle;position:relative;
}
.bar-fill{position:absolute;top:0;left:0;height:100%;background:var(--sage);}

.case{
  border:1px solid var(--hairline);
  background:var(--panel);
  padding:1.3rem 1.5rem;
  margin-bottom:1px;
}
.case-head{
  display:flex;
  justify-content:space-between;
  align-items:baseline;
  gap:1rem;
  margin-bottom:.6rem;
  flex-wrap:wrap;
}
.case-id{font-family:var(--font-mono);font-size:13px;color:var(--copper-bright);}
.case-amt{font-family:var(--font-mono);font-size:14px;color:var(--ink);}
.badge{
  font-family:var(--font-mono);
  font-size:10px;
  letter-spacing:.05em;
  text-transform:uppercase;
  padding:.2rem .55rem;
  border:1px solid var(--rust-dim);
  color:var(--rust);
}
.badge.dup{border-color:var(--copper);color:var(--copper-bright);}
.case-meta{font-family:var(--font-mono);font-size:11px;color:var(--ink-faint);margin-bottom:.7rem;}
.case-explain{
  font-family:var(--font-body);
  font-size:15px;
  color:var(--ink-dim);
  border-left:2px solid var(--copper);
  padding-left:1rem;
  font-style:italic;
}
.confidence{
  font-family:var(--font-mono);
  font-size:10px;
  color:var(--ink-faint);
  margin-top:.6rem;
  text-transform:uppercase;
  letter-spacing:.05em;
}

footer{
  border-top:1px solid var(--hairline);
  margin-top:3rem;
  padding-top:1.5rem;
  font-family:var(--font-mono);
  font-size:12px;
  color:var(--ink-faint);
  line-height:1.8;
}
footer b{color:var(--ink-dim);font-weight:500;}
</style>
</head>
<body>
<header class="top">
  <div class="wrap">
    <div class="eyebrow">AI Finance Controller — reconciliation loop</div>
    <h1>Bank statement vs. internal ledger, closed end to end</h1>
    <div class="sub" id="run-meta"></div>
  </div>
</header>

<div class="wrap">
  <div class="stamp">
    <div class="stamp-figure">
      <div class="stamp-num" id="hero-num">—</div>
      <div class="stamp-label">Overall accuracy vs. ground truth</div>
    </div>
    <div class="stamp-desc" id="hero-desc"></div>
  </div>

  <div class="stat-row" id="stat-row"></div>

  <section>
    <h2>Per-scenario breakdown <span class="count" id="scenario-count"></span></h2>
    <table class="ledger">
      <thead><tr><th>Scenario</th><th style="text-align:right">Records</th><th style="text-align:right">Correct</th><th>Accuracy</th></tr></thead>
      <tbody id="scenario-body"></tbody>
    </table>
  </section>

  <section>
    <h2>Exception ledger <span class="count" id="exc-count"></span></h2>
    <div id="exceptions"></div>
  </section>

  <footer>
    <b>Methodology.</b> 50+ synthetic bank/ledger records generated with a fixed random seed,
    covering exact matches, date drift, rounding deltas, reference typos, partial payments,
    duplicate bookings, missing counterparts, and adversarial same-merchant collisions with
    intentionally mismatched references. Ground truth is held out from the matching engine
    and used only for scoring, never for matching. The exception agent runs against Groq's
    Llama 3.3 70B when GROQ_API_KEY is set, and falls back to deterministic, data-grounded
    reasoning otherwise — it never fabricates a match. Full source in the repo.
  </footer>
</div>

<script>
const R = __REPORT_JSON__;
const m = R.metrics, t = R.throughput;

document.getElementById('run-meta').textContent =
  `${m.total_transactions} bank transactions · ${t.total_records} total records · ${t.records_per_second.toLocaleString()} records/sec`;

document.getElementById('hero-num').innerHTML = `${Math.round(m.overall_accuracy_pct)}<small>%</small>`;
document.getElementById('hero-desc').innerHTML =
  `<b>${m.match_rate_pct}%</b> of transactions were matched outright, at <b>${m.match_correctness_pct}%</b> correctness on those matches. ` +
  `The remaining <b>${(100 - m.match_rate_pct).toFixed(1)}%</b> were honestly flagged as exceptions rather than forced — ` +
  `<b>${m.correctly_flagged_exceptions}</b> genuine unmatched items and <b>${m.real_duplicates_caught}</b> real duplicate bookings caught.`;

const stats = [
  [m.total_transactions, 'Bank transactions'],
  [m.match_rate_pct + '%', 'Match rate'],
  [m.match_correctness_pct + '%', 'Match correctness'],
  [m.resolved_wrong, 'Wrong matches'],
  [t.records_per_second.toLocaleString(), 'Records / sec'],
  [t.total_seconds + 's', 'Total run time'],
];
document.getElementById('stat-row').innerHTML = stats.map(([v,l]) =>
  `<div class="stat-cell"><div class="v">${v}</div><div class="l">${l}</div></div>`).join('');

const scenarios = Object.entries(m.per_scenario_breakdown).sort((a,b) => b[1].total - a[1].total);
document.getElementById('scenario-count').textContent = `(${scenarios.length} types)`;
document.getElementById('scenario-body').innerHTML = scenarios.map(([name, s]) => `
  <tr>
    <td>${name.replace(/_/g,' ')}</td>
    <td class="num">${s.total}</td>
    <td class="num">${s.correct}</td>
    <td><span class="bar-track"><span class="bar-fill" style="width:${s.accuracy_pct}%"></span></span> ${s.accuracy_pct}%</td>
  </tr>`).join('');

document.getElementById('exc-count').textContent = `(${R.exceptions.length})`;
document.getElementById('exceptions').innerHTML = R.exceptions.map(e => `
  <div class="case">
    <div class="case-head">
      <span class="case-id">${e.bank_id}</span>
      <span class="badge ${e.status === 'flagged_duplicate' ? 'dup' : ''}">${e.status.replace(/_/g,' ')}</span>
      <span class="case-amt">₹${e.bank_transaction.amount.toLocaleString('en-IN',{minimumFractionDigits:2})}</span>
    </div>
    <div class="case-meta">${e.bank_transaction.counterparty} · ${e.bank_transaction.date} · ref ${e.bank_transaction.reference} · category: ${e.agent_category.replace(/_/g,' ')}</div>
    <div class="case-explain">${e.agent_explanation}</div>
    <div class="confidence">agent confidence: ${e.agent_confidence}</div>
  </div>`).join('');
</script>
</body>
</html>
"""

html = TEMPLATE.replace("__REPORT_JSON__", REPORT_JSON)

out_path = os.path.join(HERE, "dashboard.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Wrote {out_path} ({len(html)} bytes)")
