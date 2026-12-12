"""Named `run` steps return their output (contract minor 3): stdout and stderr, the last 64 KiB, in
`runOutput.outputs`; `value` still reads stdout only. Runs real bash on the host (no Incus)."""

import os

from conftest import cli


def run_steps(topo, tmp_path, *steps):
    run = cli.ScenarioRun(topo, tmp_path, dict(os.environ))
    run.log = lambda phase, text: None
    for step in steps:
        run.step("action", step)
    return run


def test_a_named_run_step_records_stdout_and_stderr(topo, tmp_path):
    run = run_steps(topo, tmp_path, {"run": {"cmd": "echo out; echo err >&2; echo 7"}, "name": "x"},
                    {"run": {"cmd": "echo hidden"}})
    assert set(run.outputs) == {"x"}, "only named steps keep their output"
    lines = run.outputs["x"].splitlines()
    assert sorted(lines) == ["7", "err", "out"]
    assert lines.index("out") < lines.index("7"), "stdout keeps its order"
    assert run.metrics["x.value"] == 7.0, "value reads stdout only"
    assert run.metrics["x.exit"] == 0


def test_a_failing_command_keeps_its_error(topo, tmp_path):
    run = run_steps(topo, tmp_path, {"run": {"cmd": "echo 'error: unknown field' >&2; exit 1"}, "name": "apply"})
    assert run.outputs["apply"] == "error: unknown field\n"
    assert run.metrics["apply.exit"] == 1
    assert "apply.value" not in run.metrics


def test_a_run_step_output_keeps_the_last_64_kib(topo, tmp_path):
    run = run_steps(topo, tmp_path, {"run": {"cmd": "head -c 70000 /dev/zero | tr '\\0' a; echo; echo end"},
                                     "name": "big"})
    out = run.outputs["big"]
    assert len(out) == 65536 and out.endswith("a\nend\n")
