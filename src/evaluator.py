"""Load and safely call the official ESA trajectory evaluator."""

from contextlib import redirect_stdout
import importlib.util
from io import StringIO

import numpy as np


def load_evaluator(path):
    if not path.is_file():
        raise ValueError(f"Official evaluator missing: {path}. See the README setup instructions.")
    spec = importlib.util.spec_from_file_location("esa_trappist_tour", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Expected the official ESA evaluator as a Python file: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.udp


def evaluate(udp, candidate):
    values, order = candidate
    try:
        with redirect_stdout(StringIO()):
            fitness = udp.fitness(values.tolist() + order.tolist())
    except (RuntimeError, ValueError, ArithmeticError):
        return None
    return tuple(map(float, fitness)) if len(fitness) == 4 and np.isfinite(fitness).all() else None
