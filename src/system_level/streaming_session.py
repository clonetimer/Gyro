from __future__ import annotations

from typing import Dict, Iterator, Optional

import numpy as np

from .random_streams import derive_component_seeds
from .discrete_control import DiscreteControlLoop
from .streaming_error_budget import MonteCarloErrorStream, RunningStatistics, iter_error_source_chunks
from .system_simulator import FaultInjectionStream, LaserGyroSystemSimulator
from .frequency_lock_plant import FrequencyLockClosedLoop
from .dither_control_stream import DitherControlStream
from .dual_loop_coordinator import DualLoopCoordinator


class StreamingGyroSession:
    """Composable incremental session for the currently implemented signal path.

    The session joins noisy Sagnac signal chunks, stateful fault injection,
    a causal discrete controller, and online output statistics. It is an
    integration prototype: it does not replace simulate(), does not model a
    calibrated physical actuator/plant. Deterministic step/sine/ramp inputs,
    white/pink/Brownian noise state, and random fault terms are generated per
    chunk; an explicitly supplied ndarray input remains caller-owned.
    """

    def __init__(
        self,
        simulator: LaserGyroSystemSimulator,
        rotation_profile: Optional[np.ndarray] = None,
        chunk_size: int = 50000,
        seed: Optional[int] = None,
        fault_config: Optional[Dict] = None,
        controller: Optional[DiscreteControlLoop] = None,
        adjusted_rss_error: Optional[float] = None,
        frequency_lock: Optional[FrequencyLockClosedLoop] = None,
        dither_control: Optional[DitherControlStream] = None,
        dual_loop: Optional[DualLoopCoordinator] = None,
        sample_count: Optional[int] = None,
    ):
        if chunk_size < 1:
            raise ValueError("chunk_size 必须大于 0")
        self.simulator = simulator
        if rotation_profile is None:
            inferred = int(simulator.params.duration * simulator.params.sample_rate)
            self.sample_count = int(sample_count if sample_count is not None else inferred)
            self.rotation_profile = None
        else:
            self.rotation_profile = np.asarray(rotation_profile, dtype=float)
            if self.rotation_profile.ndim != 1 or self.rotation_profile.size < 2:
                raise ValueError("rotation_profile 必须是一维且至少包含 2 个采样点")
            if not np.all(np.isfinite(self.rotation_profile)):
                raise ValueError("rotation_profile 必须全部为有限数值")
            self.sample_count = int(self.rotation_profile.size)
        if self.sample_count < 2:
            raise ValueError("sample_count 必须至少为 2")
        if rotation_profile is None and self.simulator.params.rotation_profile == "random":
            raise ValueError("random 旋转剖面暂不支持分块输入生成，请使用显式整段输入")
        self.chunk_size = int(chunk_size)
        self.seed = seed
        self.random_seeds = derive_component_seeds(seed)
        self.fault_config = fault_config or {"fault_type": "none"}
        self.controller = controller
        self.frequency_lock = frequency_lock
        self.dither_control = dither_control
        self.dual_loop = dual_loop
        if dual_loop is not None and (frequency_lock is not None or dither_control is not None):
            raise ValueError("dual_loop 与单独的 frequency_lock/dither_control 不能同时指定")
        if adjusted_rss_error is None:
            analyzer = getattr(simulator, "error_budget", None)
            if analyzer is None:
                raise ValueError("必须提供 adjusted_rss_error，或仿真器提供 error_budget")
            adjusted_rss_error = float(analyzer.rss_error())
        if not np.isfinite(adjusted_rss_error) or adjusted_rss_error < 0:
            raise ValueError("adjusted_rss_error 必须为有限非负数")
        self.adjusted_rss_error = float(adjusted_rss_error)
        self.error_statistics = MonteCarloErrorStream(
            seed=seed, reservoir_size=2048
        )
        self.monte_carlo_sample_count = 1000
        self.monte_carlo_statistics = None
        self.processed_samples = 0
        self._fault_stream = None

    def iter_chunks(self) -> Iterator[Dict[str, np.ndarray]]:
        noise_chunks = self.simulator.iter_noisy_signal_chunks(
            self.rotation_profile,
            chunk_size=self.chunk_size,
            seed=self.random_seeds["signal_noise"],
            sample_count=self.sample_count if self.rotation_profile is None else None,
        )
        self._fault_stream = None

        for chunk in noise_chunks:
            if self._fault_stream is None:
                fault_stream_kwargs = {
                    "time_axis": None,
                    "fault_config": self.fault_config,
                    "adjusted_rss_error": self.adjusted_rss_error,
                    "seed": self.random_seeds["fault_injection"],
                    "total_samples": self.sample_count,
                    "duration": self.simulator.params.duration,
                }
                sample_rate = getattr(self.simulator.params, "sample_rate", None)
                if sample_rate is not None:
                    fault_stream_kwargs["sample_period"] = 1.0 / float(sample_rate)
                self._fault_stream = FaultInjectionStream(**fault_stream_kwargs)

            # Treat the difference between noisy and ideal frequency shift as
            # the baseline error channel for the current fault stream.
            baseline_error = (
                chunk["noisy_frequency_shift"] - chunk["frequency_shift"]
            )
            faulted_error = self._fault_stream.apply_chunk(baseline_error)
            measured_signal = chunk["frequency_shift"] + faulted_error

            if self.controller is not None:
                control = self.controller.process_chunk(measured_signal)
            else:
                control = {
                    "error": np.zeros(measured_signal.size, dtype=float),
                    "control": np.zeros(measured_signal.size, dtype=float),
                    "filtered_control": np.zeros(measured_signal.size, dtype=float),
                }

            if self.dual_loop is not None:
                dual_result = self.dual_loop.process_chunk(faulted_error, measured_signal)
                lock_result = {
                    key.removeprefix("frequency_lock_"): value
                    for key, value in dual_result.items()
                    if key.startswith("frequency_lock_")
                }
                dither_result = {
                    key.removeprefix("dither_"): value
                    for key, value in dual_result.items()
                    if key.startswith("dither_")
                }
            else:
                lock_result = (
                    self.frequency_lock.process_chunk(faulted_error)
                    if self.frequency_lock is not None else {}
                )
                dither_result = (
                    self.dither_control.process_chunk(measured_signal)
                    if self.dither_control is not None else {}
                )

            self.error_statistics.update(faulted_error)
            self.processed_samples += measured_signal.size
            yield {
                **chunk,
                "fault_error": faulted_error,
                "measured_signal": measured_signal,
                "control_error": control["error"],
                "control_output": control["control"],
                "filtered_control_output": control["filtered_control"],
                **{f"frequency_lock_{key}": value for key, value in lock_result.items()},
                **{f"dither_{key}": value for key, value in dither_result.items()},
            }

    def create_runner(self):
        """Create a cooperative pause/resume/cancel runner for this session."""
        from .streaming_runtime import StreamingSessionRunner

        return StreamingSessionRunner(self)

    def _finalize_monte_carlo(self) -> Optional[Dict[str, object]]:
        analyzer = getattr(self.simulator, "error_budget", None)
        sources = getattr(analyzer, "error_sources", None)
        if not sources:
            return None
        stats = RunningStatistics()
        for chunk in iter_error_source_chunks(
            sources,
            n_samples=self.monte_carlo_sample_count,
            chunk_size=min(self.chunk_size, self.monte_carlo_sample_count),
            seed=self.random_seeds["monte_carlo"],
        ):
            stats.update(chunk)
        summary = stats.as_dict()
        summary["sample_count"] = self.monte_carlo_sample_count
        summary["seed"] = self.random_seeds["monte_carlo"]
        summary["quantiles"] = "not_computed_in_streaming_summary"
        self.monte_carlo_statistics = summary
        return summary

    def finalize(self) -> Dict[str, object]:
        if self.processed_samples == 0:
            raise ValueError("仿真会话尚未产生数据")
        return {
            "processed_samples": self.processed_samples,
            "error_statistics": self.error_statistics.finalize(),
            "monte_carlo_error_statistics": self._finalize_monte_carlo(),
            "controller_samples": (
                self.controller.state.sample_index if self.controller else 0
            ),
            "frequency_lock_samples": (
                self.dual_loop.frequency_lock.sample_index
                if self.dual_loop else (self.frequency_lock.sample_index if self.frequency_lock else 0)
            ),
            "dither_samples": (
                self.dual_loop.dither_control.demodulator.state.sample_index
                if self.dual_loop else (
                    self.dither_control.demodulator.state.sample_index if self.dither_control else 0
                )
            ),
            "fault_type": self.fault_config.get("fault_type", "none"),
            "execution_contract": "incremental_prototype_not_calibrated_closed_loop",
        }
