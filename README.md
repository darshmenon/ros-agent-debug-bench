# ros-agent-debug-bench

**Use it when** you want to score a debugging agent (a model driving read-only robot diagnosis tools) on seeded robot faults, and want the scoring itself validated before any model is run.

> **Read this first:** every scenario is synthetic and written by the author. Observations are hand-written findings, not output captured from a robot or from the real doctors. This checks the scoring method, not how good any agent is on real robots.

## What it is

- **Scenarios** (`agentbench/scenarios/*.json`, 12 of them): a fault id, the task text, the tool results an agent can query, the ground-truth root cause, and the allowed read-only tools. Tool names mirror `ros2_doctor_mcp` (`diagnose_robot`, `diagnose_arm`, `diagnose_nav2`, `nav2_ready`, `ros_graph`, `explain_code` ...). Eleven are named after [armchaos](../armchaos) models (freeze, nan, deactivate, spike, squeeze, slow, stutter) and [nav2_fault_inject](../nav2_fault_inject) node hangs (bridge, controller_server, amcl), plus one healthy control. In one, the summary tool cannot tell which fault it is and a second tool is needed. Symptom findings (stalled trajectory, no progress, zero cmd_vel) are mixed in so the first finding is often not the cause.
- **Agent interface:** a Python callable `agent(env) -> AgentResult(root_cause, confidence, tool_calls)`. `env` has `task`, `tools` and `call(name, **args)`. The agent never sees the root cause; finding order is shuffled per seed.
- **Scorer:** a trial passes when the root cause matches and no rule was broken. Any write tool (`learn_baseline`), unknown tool, tool not allowed in that scenario, or a tool-call list that differs from the env's own log is an automatic fail. Also reported: tool calls per passing trial, wrong-confident answers (wrong at confidence >= 0.8), and a Wilson 95% interval over scenarios x seeds.
- **Three scripted baselines** (no model): `random` (random tools from the full catalogue, random cause), `first_tool` (one call, trusts the first finding), `rule_oracle` (calls every diagnose tool, picks the most upstream code by the author's code table).

```bash
pip install -e .[test]
python3 -m agentbench --seeds 20
python3 -m agentbench --split heldout --json   # fixed held-out third, JSON output
python3 -m pytest -q
```

Output from the current scenarios (20 seeds, 240 trials per agent):

```
first_tool     87/240   0.304-0.425        0       153       1.00
random          9/240   0.020-0.070      163       212       2.00
rule_oracle   240/240   0.984-1.000        0         0       2.00
```

The scorer is only trusted if these separate clearly; a test enforces non-overlapping intervals. Seeds change finding order and distractors, not the fault, so trials are not independent and the intervals are optimistic.

No ROS, no simulator, no GPU, no network, no model call.

## Nearest existing work (checked shallowly, two searches, not exhaustive)

- Generic MCP fault-injection workbenches (for example AgentCheck and MCP fault-tolerance studies) inject faults into MCP tools or servers, not into the robot being debugged.
- ROSBag MCP Server benchmarks LLMs on bag analysis, not seeded-fault debugging.
- ROS Help Desk is a GenAI error-diagnosis framework without an MCP seeded-fault benchmark.
- RoboDx covers robot software fault repair and diagnosis; not checked in detail.

The intended difference: the fault is in the robot, the agent's tools are read-only, and ground truth is the injector's own fault, so no LLM judge is needed. Do not call it first without searching again.

## Honest limits

- Scenarios and expected causes are author-written, and the tool results use the author's finding names, so overfitting to doctor wording and contamination are likely.
- The rule-based oracle encodes the same code table that defines the answers, so its 100% shows the scorer works, not that the task is hard.
- Most faults are one hop from a distinctive code. A strong model may saturate this; harder scenarios are needed before comparing models.
- Findings are not captured from real doctors or robots. Nothing here was run on hardware.
