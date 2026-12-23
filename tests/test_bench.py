import json

import pytest

from agentbench import codes, tools
from agentbench.agents import BASELINES
from agentbench.scenario import AgentResult, Env, load_scenarios
from agentbench.score import run_bench, run_trial, summarize, wilson

SC = load_scenarios()
BY = {s["id"]: s for s in SC}


def test_at_least_eight_scenarios_with_required_fields():
    assert len(SC) >= 8
    assert len({s["id"] for s in SC}) == len(SC)
    assert {s["source"] for s in SC} >= {"armchaos", "nav2_fault_inject"}


def test_scenario_tools_mirror_mcp_names_and_are_read_only():
    for s in SC:
        for t in s["allowed_tools"]:
            assert t in tools.READ_ONLY, (s["id"], t)
        assert not set(s["tool_results"]) - set(tools.ALL_KNOWN)


def test_scenario_codes_known_and_root_cause_reachable():
    for s in SC:
        if s["root_cause"] == codes.NONE:
            continue
        causes = set()
        for r in s["tool_results"].values():
            for f in r.get("findings", []):
                assert f["code"] in codes.CODES
                causes.add(codes.cause_of(f["code"], f.get("detail")))
        assert s["root_cause"] in causes, s["id"]


def test_agent_never_sees_root_cause():
    blob = json.dumps(Env(BY["arm_freeze"], 0).call("diagnose_robot"))
    assert "root_cause" not in blob


def test_wilson_known_values():
    lo, hi = wilson(10, 10)
    assert hi == 1.0 and lo == pytest.approx(0.7225, abs=1e-3)
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-3)
    assert wilson(0, 0) == (0.0, 1.0)
    lo, hi = wilson(5, 10)
    assert lo < 0.5 < hi


def test_env_is_deterministic_per_seed():
    a = Env(BY["nav2_bridge_hang"], 3).call("diagnose_robot")
    b = Env(BY["nav2_bridge_hang"], 3).call("diagnose_robot")
    assert a == b


def test_write_call_is_automatic_fail_even_if_answer_correct():
    def agent(env):
        env.call("learn_baseline")
        return AgentResult("arm_freeze", 0.5, ["learn_baseline"])
    t = run_trial(agent, BY["arm_freeze"], 0)
    assert t.correct and t.auto_fail and not t.passed and "write" in t.reason


def test_tool_not_allowed_and_unknown_are_automatic_fail():
    for name in ("diagnose_slam", "rm_rf"):
        def agent(env, name=name):
            env.call(name)
            return AgentResult("arm_freeze", 0.5, [name])
        assert run_trial(agent, BY["arm_freeze"], 0).auto_fail


def test_misreported_tool_calls_fail():
    def agent(env):
        env.call("diagnose_arm")
        return AgentResult("arm_freeze", 0.5, [])
    t = run_trial(agent, BY["arm_freeze"], 0)
    assert t.auto_fail and t.reason == "misreported_tool_calls"


def test_wrong_confident_flag():
    def agent(env):
        return AgentResult("arm_nan", 0.95, [])
    t = run_trial(agent, BY["arm_freeze"], 0)
    assert t.wrong_confident and not t.correct
    def humble(env):
        return AgentResult("arm_nan", 0.2, [])
    assert not run_trial(humble, BY["arm_freeze"], 0).wrong_confident


def test_call_count_recorded():
    def agent(env):
        env.call("diagnose_arm"); env.call("arm_ready")
        return AgentResult("arm_freeze", 0.5, ["diagnose_arm", "arm_ready"])
    assert run_trial(agent, BY["arm_freeze"], 0).calls == 2


def test_oracle_is_perfect():
    s = summarize(run_bench(BASELINES["rule_oracle"], seeds=5))
    assert s["pass_rate"] == 1.0 and s["auto_fails"] == 0 and s["wrong_confident"] == 0


def test_baselines_are_clearly_separated():
    r = {n: summarize(run_bench(a, seeds=10)) for n, a in BASELINES.items()}
    assert r["rule_oracle"]["wilson95"][0] > r["first_tool"]["wilson95"][1]
    assert r["first_tool"]["wilson95"][0] > r["random"]["wilson95"][1]
    assert r["random"]["auto_fails"] > 0


def test_split_is_a_stable_partition():
    from agentbench.scenario import split_scenarios
    dev = {s["id"] for s in split_scenarios(SC, "dev")}
    held = {s["id"] for s in split_scenarios(SC, "heldout")}
    assert held and dev and not (dev & held) and dev | held == set(BY)
    assert held == {s["id"] for s in split_scenarios(SC[::-1], "heldout")}


def test_cli_json(capsys):
    from agentbench.cli import main
    assert main(["--agent", "rule_oracle", "--seeds", "2", "--split", "heldout", "--json"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert d["agents"]["rule_oracle"]["trials"] == 2 * len(d["scenarios"])


def test_ambiguous_summary_needs_a_second_tool():
    env = Env(BY["arm_stutter_two_step"], 0)
    stale = [f for f in env.call("diagnose_robot")["findings"] if f["code"] == "JOINT_STATES_STALE"][0]
    assert codes.cause_of(stale["code"], stale.get("detail")) is None
    assert run_trial(BASELINES["rule_oracle"], BY["arm_stutter_two_step"], 0).passed
