from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "gyro_stream_runtime_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "src" / "system_level")]
sys.modules[PACKAGE] = package
spec = importlib.util.spec_from_file_location(
    f"{PACKAGE}.streaming_runtime",
    ROOT / "src" / "system_level" / "streaming_runtime.py",
)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
StreamingSessionRunner = module.StreamingSessionRunner
SessionState = module.SessionState


class FakeSession:
    def __init__(self, fail_at=None):
        self.processed_samples = 0
        self.finalized = False
        self.closed = False
        self.fail_at = fail_at

    def iter_chunks(self):
        try:
            for index in range(5):
                if self.fail_at == index:
                    raise ValueError("synthetic failure")
                self.processed_samples += 10
                yield {"index": index, "samples": 10}
        finally:
            self.closed = True

    def finalize(self):
        self.finalized = True
        return {"processed_samples": self.processed_samples}


def test_runner_pause_resume_preserves_generator_state():
    session = FakeSession()
    runner = StreamingSessionRunner(session)

    first = runner.step()
    assert first["index"] == 0
    assert runner.pause() is True
    assert runner.state == SessionState.PAUSED
    assert runner.step() is None
    assert session.processed_samples == 10

    assert runner.resume() is True
    rest = []
    while runner.state == SessionState.RUNNING:
        chunk = runner.step()
        if chunk is not None:
            rest.append(chunk["index"])

    assert rest == [1, 2, 3, 4]
    assert runner.state == SessionState.COMPLETED
    assert runner.result == {"processed_samples": 50}
    assert session.finalized is True


def test_runner_cancel_closes_generator_without_finalizing():
    session = FakeSession()
    runner = StreamingSessionRunner(session)
    runner.step()
    assert runner.cancel() is True
    assert runner.state == SessionState.CANCELLED
    assert session.closed is True
    assert session.finalized is False
    assert runner.step() is None
    assert runner.cancel() is False


def test_runner_cancel_before_start():
    session = FakeSession()
    runner = StreamingSessionRunner(session)
    assert runner.cancel() is True
    assert runner.state == SessionState.CANCELLED
    assert session.processed_samples == 0


def test_runner_marks_failure_and_closes_generator():
    session = FakeSession(fail_at=1)
    runner = StreamingSessionRunner(session)
    runner.step()
    with pytest.raises(ValueError, match="synthetic failure"):
        runner.step()
    assert runner.state == SessionState.FAILED
    assert "synthetic failure" in runner.error
    assert session.closed is True
    assert session.finalized is False


def test_runner_rejects_restart_and_reports_non_durable_checkpoint():
    session = FakeSession()
    runner = StreamingSessionRunner(session)
    runner.start()
    snapshot = runner.snapshot()
    assert snapshot["checkpoint_kind"] == "in_process_generator_state"
    assert snapshot["durable_checkpoint"] is False
    with pytest.raises(RuntimeError, match="不能从 running"):
        runner.start()
