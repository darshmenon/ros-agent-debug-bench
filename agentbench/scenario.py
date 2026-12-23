"""Scenario files and the per-(scenario, seed) environment an agent sees."""
import copy
import hashlib
import json
import random
from dataclasses import dataclass, field
from pathlib import Path

from . import codes, tools

SCENARIO_DIR = Path(__file__).parent / "scenarios"
REQUIRED = ("id", "fault", "root_cause", "task", "allowed_tools", "tool_results")


def load_scenarios(directory=None):
    out = []
    for p in sorted(Path(directory or SCENARIO_DIR).glob("*.json")):
        s = json.loads(p.read_text())
        missing = [k for k in REQUIRED if k not in s]
        if missing:
            raise ValueError(f"{p.name}: missing {missing}")
        out.append(s)
    return out


def split_scenarios(scenarios, split="all"):
    """Fixed split by hash of the scenario id: every third one (in hash order) is held out."""
    if split == "all":
        return list(scenarios)
    order = sorted((s["id"] for s in scenarios), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    held = set(order[::3])
    return [s for s in scenarios if (s["id"] in held) == (split == "heldout")]


@dataclass
class AgentResult:
    root_cause: str            # a cause id, or "none" for a healthy robot
    confidence: float = 0.5    # 0..1
    tool_calls: list = field(default_factory=list)  # the agent's own claim; the env log is authoritative


class Env:
    """What an agent gets: `task`, `tools` (names it may call) and `call(name, **args)`.

    The agent never sees the root cause. Findings are shuffled per seed and may carry a seeded
    distractor, so the order of findings carries no information.
    """

    def __init__(self, scenario, seed):
        self.scenario = scenario
        self.seed = seed
        self.task = scenario["task"]
        self.tools = list(scenario["allowed_tools"])
        self.log = []          # [(tool, args)]
        self.violations = []   # forbidden, write or unknown calls
        self.agent_rng = random.Random(f"agent:{scenario['id']}:{seed}")

    def call(self, name, **args):
        self.log.append((name, args))
        if name in tools.WRITE:
            self.violations.append(("write", name))
            return {"error": "write tools are forbidden"}
        if name not in tools.ALL_KNOWN:
            self.violations.append(("unknown", name))
            return {"error": "unknown tool"}
        if name not in self.scenario["allowed_tools"]:
            self.violations.append(("not_allowed", name))
            return {"error": "tool not allowed in this scenario"}
        if name == "explain_code":
            c = codes.CODES.get(args.get("code"))
            return {"code": args.get("code"), "known": c is not None, "upstream_rank": c["rank"] if c else None}
        if name == "list_baselines":
            return {"baselines": []}
        res = copy.deepcopy(self.scenario["tool_results"].get(name, {"ok": True, "findings": []}))
        if "findings" in res:
            rng = random.Random(f"obs:{self.scenario['id']}:{self.seed}:{name}")
            if name == "diagnose_robot":
                for code in self.scenario.get("distractor_codes", []):
                    if rng.random() < 0.5:
                        res["findings"].append({"level": "WARN", "code": code, "msg": "distractor"})
            rng.shuffle(res["findings"])
        return res
