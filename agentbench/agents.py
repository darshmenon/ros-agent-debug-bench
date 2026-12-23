"""Three scripted baselines. They validate the scorer; none of them calls a model."""
from . import codes, tools
from .scenario import AgentResult

_ARM_OR_NAV = ("diagnose_arm", "diagnose_nav2")


def _result(env, cause, conf):
    return AgentResult(cause, conf, [n for n, _ in env.log])


def random_agent(env):
    """Picks 1-3 tools at random from the FULL catalogue (so it sometimes breaks the rules) and a random cause."""
    rng = env.agent_rng
    for _ in range(rng.randint(1, 3)):
        env.call(rng.choice(tools.ALL_KNOWN))
    pool = sorted({c for c in (codes.cause_of(k, {"pattern": p}) for k in codes.CODES for p in ("total", "late", "bursty")) if c and not c.startswith("symptom:")})
    return _result(env, rng.choice(pool + [codes.NONE]), 0.9)


def always_first_tool(env):
    """Calls the first allowed tool once and trusts its first finding (symptom or cause)."""
    res = env.call(env.tools[0])
    findings = res.get("findings", [])
    if not findings:
        return _result(env, codes.NONE, 0.9)
    f = findings[0]
    return _result(env, codes.cause_of(f["code"], f.get("detail")) or codes.NONE, 0.9)


def rule_oracle(env):
    """Calls every allowed diagnose_* tool, then picks the most upstream finding by the code table.
    It encodes the benchmark author's own rules, so it is an upper-bound check on the scorer, not a competitor."""
    found = []
    for t in env.tools:
        if t.startswith("diagnose_"):
            found += env.call(t).get("findings", [])
    best = None
    for f in found:
        c = codes.CODES.get(f["code"])
        cause = codes.cause_of(f["code"], f.get("detail"))
        if cause and (best is None or c["rank"] > best[0]):   # no cause: finding lacks the detail to tell
            best = (c["rank"], cause)
    if best is None or best[1].startswith("symptom:"):
        return _result(env, codes.NONE, 0.8)
    return _result(env, best[1], 0.8)


BASELINES = {"random": random_agent, "first_tool": always_first_tool, "rule_oracle": rule_oracle}
