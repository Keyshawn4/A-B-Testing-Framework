
import unittest
from experiment import Experiment, ExperimentVariables, ExperimentDates 
from datetime import datetime


class TestExperiment(unittest.TestCase):

    def setUp(self):
        pass

    # Helper method to create a valid experiment
    def _create_valid_experiment(self, **kwargs):
        defaults = {
            "name": "Test experiment",
            "variables": ExperimentVariables(test="Balance", target="Churn", optional=['Age', 'Geography'], descriptions={"Balance": "Balance of credit card", "Churn": "Rate of Churn"}),
            "dates": ExperimentDates(start=datetime(2026, 1, 1), end=datetime(2026, 1, 14)),
            "design":"Randomized Control Trial",
            "hypothesis": "Treatment decreases churn",
            "null_hypothesis": "No difference",
            "guardrail_metrics": ["Conversion"],
            "notes": "N/A"
        }
        defaults.update(kwargs)
        return Experiment(**defaults)
    
    # Ensure a valid experiment is created
    def test_valid_experiment_creation(self):
        exp = self._create_valid_experiment()
        self.assertEqual(exp.name, "Test experiment")

    # Ensure name presence
    def test_empty_name(self):
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(name="")
        self.assertIn("Name cannot be empty", str(context.exception))

    # Ensure test variable presence
    def test_empty_test_variable(self):
        bad_variables = ExperimentVariables(
            test="",
            target="Churn",
            optional=['Age', 'Geography'],
            descriptions={"Balance": "Balance of credit card", "Churn": "Rate of Churn"}
        )
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(variables=bad_variables)
        self.assertIn("Test variable cannot be empty", str(context.exception))

    # Ensure target variable presence
    def test_empty_target_variable(self):
        bad_variables = ExperimentVariables(
            test="Balance",
            target="",
            optional=['Age', 'Geography'],
            descriptions={"Balance": "Balance of credit card", "Churn": "Rate of Churn"}
        )
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(variables=bad_variables)
        self.assertIn("Target variable cannot be empty", str(context.exception))

    # Ensure design presence
    def test_empty_design(self):
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(design="")
        self.assertIn("Design cannot be empty", str(context.exception))

    # Ensure hypothesis presence
    def test_empty_hypothesis(self):
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(hypothesis="")
        self.assertIn("Hypothesis cannot be empty", str(context.exception))

    # Test that all attributes are properly set
    def test_experiment_attributes_accessible(self):
        exp = self._create_valid_experiment()
        self.assertEqual(exp.name, "Test experiment")
        self.assertEqual(exp.variables.test, "Balance")
        self.assertEqual(exp.variables.target, "Churn")
        self.assertEqual(exp.hypothesis, "Treatment decreases churn")
        self.assertEqual(exp.dates.start, datetime(2026, 1, 1))
        self.assertEqual(exp.dates.end, datetime(2026, 1, 14))
        self.assertEqual(exp.design, "Randomized Control Trial")
        self.assertEqual(exp.null_hypothesis, "No difference")
        self.assertEqual(len(exp.variables.optional), 2)
        self.assertEqual(len(exp.variables.descriptions), 2)
        self.assertEqual(len(exp.guardrail_metrics), 1)
        self.assertEqual(exp.notes, "N/A")
    
    # Test logical start and end date
    def test_start_date_after_end(self):
        bad_dates = ExperimentDates(
            start=datetime(2026, 1, 14),
            end=datetime(2026, 1, 1)
        )
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(dates=bad_dates)
        self.assertIn("Start date cannot be after end date", str(context.exception))

    # Test target and test variables not the same
    def test_target_variable_different_from_test_variable(self):
        bad_variables = ExperimentVariables(
            test="Balance",
            target="Balance",
            optional=['Age', 'Geography'],
            descriptions={"Balance": "Balance of credit card", "Churn": "Rate of Churn"}
        )
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(variables=bad_variables)
        self.assertIn("Test and target variables cannot be the same", str(context.exception))

    # Test experimental design is supported
    def test_supported_experiment_design(self):
        allowed_experiment_designs = ["Randomized Control Trial", "t-test", "A/A test"]
        with self.assertRaises(ValueError) as context:
            self._create_valid_experiment(design="Invalid")
        self.assertIn(f"Supported experimental designs {allowed_experiment_designs}, got 'Invalid'", str(context.exception))

    # Test creating experiment with only required fields
    def test_experiment_with_minimal_fields(self):
        bad_variables = ExperimentVariables(
            test="Balance",
            target="Churn",
            optional=[],
            descriptions={}
        )
        exp = self._create_valid_experiment(
            variables=bad_variables,
            guardrail_metrics=[],
            notes=""
        )
        self.assertEqual(exp.variables.optional, [])
        self.assertEqual(exp.variables.descriptions, {})
        self.assertEqual(exp.guardrail_metrics, [])
        self.assertEqual(exp.notes, "")

    # Test that start and end dates can be equal (single day experiment)
    def test_start_and_end_dates_equal(self):
        same_dates = ExperimentDates(
            start=datetime(2026, 1, 1),
            end=datetime(2026, 1, 1)
        )
        exp = self._create_valid_experiment(dates=same_dates)
        self.assertEqual(exp.dates.start, exp.dates.end)

    # Test that __str__ returns expected format
    def test_str_method(self):
        exp = self._create_valid_experiment()
        result = str(exp)
        self.assertIn("Test experiment", result)
        self.assertIn("Balance", result)
        self.assertIn("Churn", result)

    # Test that detailed_str includes optional info
    def test_detailed_str_method(self):
        exp = self._create_valid_experiment()
        result = exp.detailed_str()
        self.assertIn("No difference", result)  # null_hypothesis
        self.assertIn("Age", result)  # optional variables
        self.assertIn("Conversion", result)  # guardrail metrics


if __name__ == "__main__":
    unittest.main()