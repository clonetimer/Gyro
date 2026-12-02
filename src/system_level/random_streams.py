from __future__ import annotations

from typing import Dict, Optional

import numpy as np


STREAM_NAMES = ("signal_noise", "phase_error", "fault_injection", "monte_carlo")


def derive_component_seeds(seed: Optional[int]) -> Dict[str, Optional[int]]:
    """Derive stable, independent RNG seeds for named simulation subsystems.

    A fixed stream-name order is part of the reproducibility contract. Adding
    a new stream must append a name rather than reorder existing names.
    """
    if seed is None:
        return {name: None for name in STREAM_NAMES}
    children = np.random.SeedSequence(int(seed)).spawn(len(STREAM_NAMES))
    return {
        name: int(child.generate_state(1, dtype=np.uint64)[0])
        for name, child in zip(STREAM_NAMES, children)
    }


def component_generators(seed: Optional[int]) -> Dict[str, object]:
    """Return independent NumPy random sources; None preserves legacy global RNG."""
    seeds = derive_component_seeds(seed)
    if seed is None:
        return {name: np.random for name in STREAM_NAMES}
    return {
        name: np.random.default_rng(component_seed)
        for name, component_seed in seeds.items()
    }
