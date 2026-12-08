"""Generate an offline chart report from results/benchmark.csv."""
import csv
import json
from pathlib import Path

results = Path("results")
with (results / "benchmark.csv").open(newline="") as source:
    rows = [{key: float(value) for key, value in row.items()}
            for row in csv.DictReader(source)]
if not rows:
    raise SystemExit("Run ./ayush benchmark first.")

template = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AyushHealth benchmark results</title>
<style>
*{box-sizing:border-box}body{font:15px system-ui,sans-serif;max-width:1000px;margin:20px auto;padding:25px;color:#272538;background:#f0eff8}a{color:#6b66ad;font-weight:700;text-decoration:none}header{background:#242135;color:white;padding:26px;border-radius:22px;margin:20px 0}header a{color:#d4d0ff;font-size:13px}h1{margin:12px 0 5px;letter-spacing:-1px}header p{margin:0;color:#d5d2e5;font-size:13px}.controls{background:white;padding:18px;border-radius:18px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}select{font:inherit;color:#5e589c;background:#f5f3fb;border:1px solid #e0ddef;border-radius:8px;padding:7px}article{background:white;padding:20px;border-radius:18px;margin:15px 0;box-shadow:0 6px 18px #29254e09}h2{font-size:17px;margin:0 0 15px}.row{display:grid;grid-template-columns:105px minmax(0,1fr) 110px;gap:8px;align-items:center;margin:10px 0;font-size:13px}.row span:last-child{text-align:right;font-variant-numeric:tabular-nums}.track{background:#f0eef7;border-radius:20px;overflow:hidden}.bar{height:13px;background:#8e88d1;border-radius:20px}.hash{background:#343149}#unit{color:#726d86;font-size:13px}@media(max-width:480px){body{padding:10px}article{padding:14px}.row{grid-template-columns:76px minmax(0,1fr) 80px;font-size:11px}}
</style></head><body>
<header><a href="/">← Dashboard</a><h1>Benchmark insights</h1><p>Compare saved AVL Tree and Hash Table measurements across dataset sizes.</p></header>
<div class="controls"><label>Metric <select id="metric"></select></label>
<label>Hash load threshold <select id="load"></select></label><a href="benchmark.csv" download>Download CSV ↓</a></div>
<p id="unit"></p><main id="chart"></main>
<script>
const rows = __DATA__;
const metrics = [
  ["Lookup latency", "ns per lookup", "avl_lookup_ns", "hash_lookup_ns"],
  ["Insertion time", "ms per dataset", "avl_build_ms", "hash_build_ms"],
  ["Estimated index memory", "bytes", "avl_bytes", "hash_bytes"],
  ["AVL height", "levels", "avl_height", null],
  ["AVL rotations", "rotations", "avl_rotations", null],
  ["Hash collisions", "inserts into occupied buckets", null, "hash_collisions"],
  ["Hash resizing time", "ms per dataset", null, "hash_resize_ms"],
  ["Hash resizes", "resizes", null, "hash_resizes"]
];
const metric = document.querySelector("#metric");
const load = document.querySelector("#load");
const chart = document.querySelector("#chart");
metrics.forEach(([name], i) => metric.add(new Option(name, i)));
[...new Set(rows.map(row => row.max_hash_load))].forEach(value => load.add(new Option(value, value)));
if ([...load.options].some(option => option.value === "0.75")) load.value = "0.75";
function render() {
  const [, unit, avl, hash] = metrics[Number(metric.value)];
  document.querySelector("#unit").textContent = "Unit: " + unit;
  const selected = rows.filter(row => row.max_hash_load === Number(load.value));
  const limit = Math.max(1, ...selected.flatMap(row => [row[avl] || 0, row[hash] || 0]));
  chart.replaceChildren();
  for (const row of selected) {
    const article = document.createElement("article");
    const title = document.createElement("h2");
    title.textContent = row.records.toLocaleString() + " records";
    article.append(title);
    for (const [key, name, css] of [[avl, "AVL Tree", ""], [hash, "Hash Table", "hash"]]) {
      if (!key) continue;
      const line = document.createElement("div");
      line.className = "row";
      const label = document.createElement("span");
      label.textContent = name;
      const track = document.createElement("div");
      track.className = "track";
      const bar = document.createElement("div");
      bar.className = "bar " + css;
      bar.style.width = (100 * row[key] / limit) + "%";
      track.append(bar);
      const value = document.createElement("span");
      value.textContent = row[key].toLocaleString(undefined, {maximumFractionDigits: 4});
      line.append(label, track, value);
      article.append(line);
    }
    chart.append(article);
  }
}
metric.addEventListener("change", render);
load.addEventListener("change", render);
render();
</script></body></html>
"""
(results / "charts.html").write_text(template.replace("__DATA__", json.dumps(rows)), encoding="utf-8")
print("Saved results/charts.html")
