#!/usr/bin/env python3
"""Gyro operator package with stdlib :mod:`operator` compatibility.

The directory name collides with Python's standard-library `operator` module.
Because the repository root is on `sys.path`, Python may import this package
while bootstrapping collections/functools/pip. Re-export the built-in
`_operator` API first and avoid importing the application stack eagerly.
"""

from _operator import *  # noqa: F401,F403

__version__ = "1.0.0"
__author__ = "Laser Gyro Simulation Team"
__description__ = "激光陀螺仿真平台，用于激光陀螺的仿真、监控和分析"


def __getattr__(name: str):
    """Load application exports lazily without breaking stdlib imports."""
    if name == "SimulationController":
        from .simulator.simulation_controller import SimulationController

        return SimulationController
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    name for name in globals() if not name.startswith("_")
] + ["SimulationController"]
