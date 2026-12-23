import argparse
import json

from .agents import BASELINES
from .scenario import load_scenarios, split_scenarios
from .score import run_bench, summarize


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentbench", description="Score scripted baselines on the seeded fault scenarios.")
    ap.add_argument("--agent", choices=sorted(BASELINES) + ["all"], default="all")
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--split", choices=["all", "dev", "heldout"], default="all", help="dev or held-out scenarios")
    ap.add_argument("--json", action="store_true", help="print the summaries as JSON instead of the table")
    a = ap.parse_args(argv)
    scenarios = split_scenarios(load_scenarios(), a.split)
    names = sorted(BASELINES) if a.agent == "all" else [a.agent]
    if a.json:
        print(json.dumps({"split": a.split, "seeds": a.seeds, "scenarios": [s["id"] for s in scenarios],
                          "agents": {n: summarize(run_bench(BASELINES[n], a.seeds, scenarios)) for n in names}}, indent=1))
        return 0
    print(f"{'agent':12} {'pass':>9} {'wilson95':>14} {'autofail':>8} {'wrongconf':>9} {'calls/pass':>10}")
    for n in names:
        s = summarize(run_bench(BASELINES[n], a.seeds, scenarios))
        lo, hi = s["wilson95"]
        mc = "-" if s["mean_calls_on_pass"] is None else f"{s['mean_calls_on_pass']:.2f}"
        print(f"{n:12} {s['passed']:>4}/{s['trials']:<4} {lo:6.3f}-{hi:5.3f} {s['auto_fails']:>8} {s['wrong_confident']:>9} {mc:>10}")
    return 0
