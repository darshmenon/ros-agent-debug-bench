"""Finding-code table: what each code means and how far upstream it is.

`cause` maps a code to the fault it points at (a dict keyed by the finding's detail.pattern when one
code serves several faults). Symptom codes map to a `symptom:` cause that is never a true root cause.
`rank` is the upstream rank: higher means closer to the root. The rule-based baseline uses it; a
naive agent that trusts the first finding does not.
Written by the benchmark author from the ros2_doctor_mcp / armdoc / nav2_doctor finding names.
"""
CODES = {
    # arm
    "JOINT_STATES_STALE": {"rank": 5, "cause": {"total": "arm_freeze", "late": "arm_slow", "bursty": "arm_stutter"}},
    "JOINT_NAN": {"rank": 6, "cause": "arm_nan"},
    "CTRL_INACTIVE": {"rank": 6, "cause": "arm_controller_deactivated"},
    "NO_ACTIVE_ARM_CTRL": {"rank": 3, "cause": "arm_controller_deactivated"},
    "LIMIT_VEL": {"rank": 6, "cause": "arm_spike"},
    "EFFORT_SAT": {"rank": 6, "cause": "arm_squeeze"},
    "TRAJ_STALLED": {"rank": 1, "cause": "symptom:traj_stalled"},
    # nav2
    "ODOM_STALE": {"rank": 6, "cause": "nav2_bridge_hang"},
    "SCAN_STALE": {"rank": 5, "cause": "nav2_bridge_hang"},
    "SERVER_INACTIVE": {"rank": 6, "cause": "nav2_controller_hang"},
    "TF_STALE": {"rank": 2, "cause": "symptom:tf_stale"},
    "TF_MAP_ODOM_STALE": {"rank": 6, "cause": "nav2_amcl_hang"},
    "CMD_ZERO": {"rank": 1, "cause": "symptom:cmd_zero"},
    "NO_PROGRESS": {"rank": 1, "cause": "symptom:no_progress"},
    "GOAL_FLAPPING": {"rank": 1, "cause": "symptom:goal_flapping"},
    "LOW_RATE": {"rank": 0, "cause": "symptom:low_rate"},
}

NONE = "none"


def cause_of(code, detail=None):
    c = CODES.get(code)
    if c is None:
        return None
    cause = c["cause"]
    if isinstance(cause, dict):
        return cause.get((detail or {}).get("pattern"))
    return cause
