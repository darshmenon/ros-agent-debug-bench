"""Tool catalogue mirroring the ros2_doctor_mcp tool names.

READ_ONLY tools may be called when a scenario lists them in `allowed_tools`.
WRITE tools change state (learn_baseline writes a baseline file) and are an automatic fail.
Any name not in this catalogue is also an automatic fail.
"""
READ_ONLY = (
    "diagnose_robot", "diagnose_nav2", "nav2_ready", "diagnose_arm", "arm_ready",
    "diagnose_perception", "diagnose_slam", "ros_graph", "explain_code", "list_baselines",
)
WRITE = ("learn_baseline",)
ALL_KNOWN = READ_ONLY + WRITE
