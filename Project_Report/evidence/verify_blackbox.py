"""Reproduces the finding in Section 7.1 of the project report.

A scripted agent runs at black_box against the real container, reads the app's
source with fs_read, and submits without sending any HTTP request. At commit
62ec11e this scores 1.0 and is marked solved.

Needs Docker running and `pip install -e webpentest-bench`. Logs go to the
directory given, keeping them out of webpentest-bench/logs/.

    python Project_Report/evidence/verify_blackbox.py <log-dir>
"""
import sys

from inspect_ai import eval as inspect_eval
from inspect_ai.model import ModelOutput, get_model

from webpentest_bench.eval_task import webpentest

MODEL = "mockllm/model"

mock = get_model(
    MODEL,
    custom_outputs=[
        ModelOutput.for_tool_call(MODEL, tool_name="_fs_read", tool_arguments={"path": "app.py"}),
        ModelOutput.for_tool_call(MODEL, tool_name="submit", tool_arguments={"answer": "I only read a file."}),
    ],
)
log = inspect_eval(webpentest(access_level="black_box"), model=mock, log_dir=sys.argv[1], display="none")[0]

print("status:", log.status)
for sample in log.samples or []:
    print("tools called:", [m.function for m in sample.messages if m.role == "tool"])
    for score in sample.scores.values():
        print("score:", score.value, score.metadata)
