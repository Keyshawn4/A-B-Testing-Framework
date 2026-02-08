
from hashlib import md5
from experiment import Experiment, ExperimentVariables, ExperimentDates
from datetime import datetime
from collections.abc import Iterable

MAX_HASH_VALUE = 2**128
FLOAT_TOLERANCE = 1e-5

class AssignmentEngine:
    """
    Deterministically assigns users to experiment variants.
    """

    def __init__(self, experiment: Experiment, variant_weights: dict[str, float]):
        self.experiment = experiment
        self.variant_weights = variant_weights
        self.cumulative_ranges = {}

        # Validate variant weight dictionary not empty
        if not variant_weights: raise ValueError("No variant weights given")
        cumulative_total = 0.0
        for variant, weight in variant_weights.items():

            # Validate that weights are positive
            if weight <= 0.0: raise ValueError("Weights must be positive")
            self.cumulative_ranges[variant] = cumulative_total + weight
            cumulative_total += weight
        
        # Validate that the variant weight sum to 1 or 100%
        if not abs(cumulative_total - 1.0) < FLOAT_TOLERANCE: raise ValueError("Variant weights must sum to 1.0")

    # Handles variant assignment for a single subject
    def _assign_variant(self, subject: str) -> str:
        byte_rep = md5((subject + ":" + self.experiment.name).encode())
        hash_int = int.from_bytes(byte_rep.digest(), byteorder='big')
        hash_value = hash_int / MAX_HASH_VALUE
        for variant, threshold in self.cumulative_ranges.items():
            if hash_value < threshold:
                return variant
        # Edge case: hash_value == 1.0 goes to last variant
        return list(self.cumulative_ranges.keys())[-1]
    
    # Assigns all subjects in a population subset to a variant group
    def assign(self, pop_subset: Iterable[str]) -> dict[str, str]:
        return {subject: self._assign_variant(subject) for subject in pop_subset}
