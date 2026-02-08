
import unittest
from assignment import AssignmentEngine
from experiment import Experiment, ExperimentDates, ExperimentVariables
from datetime import datetime



class TestAssignment(unittest.TestCase):

    def setUp(self):
        variables = ExperimentVariables(test="Balance", target="Churn")
        dates = ExperimentDates(start=datetime(2026, 1, 1), end=datetime(2026, 1, 14))
        self.experiment = Experiment(
            name="Test experiment",
            variables=variables,
            dates=dates,
            design="Randomized Control Trial",
            hypothesis="Treatment decreases churn",
            null_hypothesis="No difference",
            guardrail_metrics=["Conversion"],
            notes="N/A"
        )
        self.engine = AssignmentEngine(self.experiment, {"control": 0.4, "treatment_a": 0.3, "treatment_b": 0.3})
        self.assignments = self.engine.assign([f"User{i}" for i in range(1000)])

    # Ensure a valid AssignmentEngine is created
    def test_valid_assignment_engine(self):
        self.assertEqual(self.engine.experiment.name, "Test experiment")
        self.assertEqual(len(self.engine.variant_weights), 3)

    # Validate variant weight dictionary not empty
    def test_empty_variant_weights(self):
        with self.assertRaises(ValueError) as context:
            AssignmentEngine(self.experiment, {})
        self.assertIn("No variant weights given", str(context.exception))

    # Validate variant weights are positive
    def test_negative_variant_weights(self):
        with self.assertRaises(ValueError) as context:
            AssignmentEngine(self.experiment, {"control": -0.4, "treatment_a": 0.3, "treatment_b": 0.3})
        self.assertIn("Weights must be positive", str(context.exception))

    # Validate that variant weights sum to 1
    def test_weight_sum_below_one(self):
        with self.assertRaises(ValueError) as context:
            AssignmentEngine(self.experiment, {"control": 0.4, "treatment_a": 0.3, "treatment_b": 0.7})
        self.assertIn("Variant weights must sum to 1.0", str(context.exception))

    # Ensure determinism of assignments
    def test_assignment_determinism(self):
        assignments_repeat = self.engine.assign([f"User{i}" for i in range(1000)])
        self.assertEqual(self.assignments, assignments_repeat)

    # Ensure distribution of assignments
    def test_assignment_distribution(self):
        variant_counts = {variant: 0 for variant in self.engine.variant_weights.keys()}
        hash_tolerance = 0.05

        for variant in self.assignments.values():
            variant_counts[variant] += 1

        for variant, count in variant_counts.items():
            variant_percent = count / len(self.assignments)
            variant_threshold = self.engine.variant_weights[variant] 
            difference = abs(variant_percent - variant_threshold)
            self.assertLessEqual(difference, hash_tolerance)
    
    


    
if __name__ == "__main__":
    unittest.main()