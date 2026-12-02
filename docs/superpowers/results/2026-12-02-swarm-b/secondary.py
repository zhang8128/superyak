import json
rows = [json.loads(line) for line in open("rows.jsonl")]
cells = {}
for r in rows:
    name = "b{}-c{}-run{}".format(r["branching"], r["copy_rate"], r["run"])
    s = json.loads(open("runs/{}/out/summary.jsonl".format(name)).readline())
    cells.setdefault((r["branching"], r["copy_rate"]), []).append(s)
print("branching c | bias walks / routes / witnesses | exact walks / routes / witnesses | scored steps (mean)")
for (b, c), ss in cells.items():
    n = len(ss)
    bias = [sum(s[k]["bias"] for s in ss) / n for k in ("walks", "routes", "witnesses")]
    exact = [sum(s[k]["exact"] for s in ss) / n for k in ("walks", "routes", "witnesses")]
    steps = sum(s["steps"] for s in ss) / n
    print("{} {} | {:+.3f} / {:+.3f} / {:+.3f} | {:.3f} / {:.3f} / {:.3f} | {:.1f}".format(b, c, *bias, *exact, steps))
