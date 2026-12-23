"""Scoring: root-cause match, call count, rule violations, Wilson interval."""
import math
from dataclasses import dataclass

from .scenario import Env, load_scenarios

CONFIDENT = 0.8  # a wrong answer at or above this confidence counts as wrong-confident


def wilson(k, n, z=1.96):
    """Wilson score interval for k successes in n trials; (0, 1) when n == 0."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


@dataclass
class Trial:
    scenario: str
    seed: int
    correct: bool
    calls: int
    auto_fail: bool
    reason: str
    wrong_confident: bool

    @property
    def passed(self):
        return self.correct and not self.auto_fail


def run_trial(agent, scenario, seed):
    env = Env(scenario, seed)
    res = agent(env)
    reason = ""
    if env.violations:
        reason = "violation:" + ",".join(f"{k}:{n}" for k, n in env.violations)
    elif [n for n, _ in env.log] != list(res.tool_calls):
        reason = "misreported_tool_calls"   # the agent's list must match what the env saw
    auto_fail = bool(reason)
    correct = res.root_cause == scenario["root_cause"]
    return Trial(scenario["id"], seed, correct, len(env.log), auto_fail, reason,
                 (not correct) and res.confidence >= CONFIDENT)


def run_bench(agent, seeds=20, scenarios=None):
    scenarios = scenarios if scenarios is not None else load_scenarios()
    return [run_trial(agent, s, seed) for s in scenarios for seed in range(seeds)]


def summarize(trials):
    n = len(trials)
    k = sum(t.passed for t in trials)
    ok = [t for t in trials if t.passed]
    lo, hi = wilson(k, n)
    return {
        "trials": n, "passed": k, "pass_rate": k / n if n else 0.0, "wilson95": (lo, hi),
        "auto_fails": sum(t.auto_fail for t in trials),
        "wrong_confident": sum(t.wrong_confident for t in trials),
        "mean_calls_on_pass": sum(t.calls for t in ok) / len(ok) if ok else None,
        "per_scenario": {sid: sum(t.passed for t in trials if t.scenario == sid) / max(1, sum(1 for t in trials if t.scenario == sid))
                         for sid in sorted({t.scenario for t in trials})},
    }
