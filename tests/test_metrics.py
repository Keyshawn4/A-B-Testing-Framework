
import unittest
from datetime import datetime
from metrics import MetricsCalculator
from analyzer import Analyzer
from experiment import Experiment, ExperimentVariables, ExperimentDates
from assignment import AssignmentEngine
from events import EventStore, Event

#Module-level helper functions

# Helper method to create a valid experiment
def _create_valid_experiment(**kwargs):
    defaults = {
        "name": "Test experiment",
        "variables": ExperimentVariables(
            test="Balance", 
            target="Churn", 
            optional=['Age', 'Geography'], 
            descriptions={"Balance": "Balance of credit card", "Churn": "Rate of Churn"}),
        "dates": ExperimentDates(
            start=datetime(2026, 1, 1), 
            end=datetime(2026, 1, 14)),
        "design":"Randomized Control Trial",
        "hypothesis": "Treatment decreases churn",
        "null_hypothesis": "No difference",
        "guardrail_metrics": ["Conversion"],
        "notes": "N/A"
    }
    defaults.update(kwargs)
    return Experiment(**defaults)

# Helper method to populate events for the test
def _populate_events():
    events = []
    # Power user: many events, varied types, spans boundary
    # user1: 5 events (3 inside, 2 outside)
    events.append(Event(user_id="user1", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 2), value=1))
    events.append(Event(user_id="user1", experiment_id="Test experiment", event_type="purchase", timestamp=datetime(2026, 1, 5), value=2))
    events.append(Event(user_id="user1", experiment_id="Test experiment", event_type="signup", timestamp=datetime(2026, 1, 10), value=3))
    events.append(Event(user_id="user1", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 15), value=4))
    events.append(Event(user_id="user1", experiment_id="Test experiment", event_type="signup", timestamp=datetime(2026, 1, 20), value=5))
    events.append(Event(user_id="user1", experiment_id="First experiment", event_type="click", timestamp=datetime(2026, 1, 25), value=1))
    events.append(Event(user_id="user1", experiment_id="First experiment", event_type="purchase", timestamp=datetime(2026, 1, 30), value=2))
    events.append(Event(user_id="user1", experiment_id="First experiment", event_type="signup", timestamp=datetime(2026, 1, 31), value=3))
    
    # Moderate users: several events, mostly inside range
    # user2: 3 events (all inside)
    events.append(Event(user_id="user2", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 2), value=1))
    events.append(Event(user_id="user2", experiment_id="Test experiment", event_type="purchase", timestamp=datetime(2026, 1, 4), value=2))
    events.append(Event(user_id="user2", experiment_id="Test experiment", event_type="signup", timestamp=datetime(2026, 1, 8), value=3))
    # user3: 3 events (2 inside, 1 outside)
    events.append(Event(user_id="user3", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 3), value=12))
    events.append(Event(user_id="user3", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 6), value=16))
    events.append(Event(user_id="user3", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 20), value=19))
    
    # Light users: 1-2 events
    # user4: 1 event (inside)
    events.append(Event(user_id="user4", experiment_id="Test experiment", event_type="signup", timestamp=datetime(2026, 1, 1), value=4))
    # user5: 2 events (both inside)
    events.append(Event(user_id="user5", experiment_id="Test experiment", event_type="purchase", timestamp=datetime(2026, 1, 12), value=5))
    events.append(Event(user_id="user5", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 13), value=10))
    
    # Edge cases:
    # user6: only outside range
    events.append(Event(user_id="user6", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 2, 12), value=21))
    events.append(Event(user_id="user6", experiment_id="Test experiment", event_type="purchase", timestamp=datetime(2026, 2, 13), value=22))
    # user7: only one event type
    events.append(Event(user_id="user7", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 6), value=36))
    events.append(Event(user_id="user7", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 7), value=27))
    events.append(Event(user_id="user7", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 8), value=18))
    # user8: events on exact boundary dates (Jan 1, Jan 14)
    events.append(Event(user_id="user8", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 1), value=1))
    events.append(Event(user_id="user8", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 14), value=1))

    # user9:
    events.append(Event(user_id="user9", experiment_id="Second experiment", event_type="click", timestamp=datetime(2026, 1, 2), value=1))
    events.append(Event(user_id="user9", experiment_id="Test experiment", event_type="purchase", timestamp=datetime(2026, 1, 4), value=2))
    events.append(Event(user_id="user9", experiment_id="First experiment", event_type="signup", timestamp=datetime(2026, 1, 8), value=3))
    # user10: 
    events.append(Event(user_id="user10", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 3), value=12))
    events.append(Event(user_id="user10", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 6), value=16))
    events.append(Event(user_id="user10", experiment_id="Test experiment", event_type="click", timestamp=datetime(2026, 1, 9), value=19))

    return events

class TestMetricsCalculator(unittest.TestCase):

    def setUp(self):
        self.experiment = _create_valid_experiment()
        self.engine = AssignmentEngine(self.experiment, {"control": 0.4, "treatment_a": 0.3, "treatment_b": 0.3})
        self.store = EventStore()
        for event in _populate_events():
            self.store.track_event(event)
        self.analyzer = Analyzer(self.experiment, self.engine, self.store)
        self.calculator = MetricsCalculator(self.analyzer)

    def test_conversion_rate_basic_structure(self):
        test = self.calculator.conversion_rate(event_type=["purchase"])
        expected_groups = {"control", "treatment_a", "treatment_b"}
        expected_keys = {"value", "sample_size", "conversions", "std_error", "confidence_interval"}

        self.assertEqual(set(test.keys()), expected_groups)

        for variant, calcs in test.items():
            self.assertEqual(set(calcs.keys()), expected_keys)
            self.assertIsInstance(calcs["value"], float)
            self.assertIsInstance(calcs["sample_size"], int)
            self.assertIsInstance(calcs["conversions"], int)
            self.assertIsInstance(calcs["std_error"], float)
            self.assertIsInstance(calcs["confidence_interval"], tuple)
            self.assertEqual(len(calcs["confidence_interval"]), 2)
            
    
    def test_conversion_rate_calculation(self):
        test = self.calculator.conversion_rate(event_type=["purchase"])
        
        # Control group
        self.assertAlmostEqual(test["control"]["value"], 1/3, places=5)
        self.assertEqual(test["control"]["sample_size"], 3)
        self.assertEqual(test["control"]["conversions"], 1)

        # Treatment_a group
        self.assertAlmostEqual(test["treatment_a"]["value"], 0.5, places=5)
        self.assertEqual(test["treatment_a"]["sample_size"], 2)
        self.assertEqual(test["treatment_a"]["conversions"], 1) 

        # Treatment_b group
        self.assertAlmostEqual(test["treatment_b"]["value"], 0.5, places=5)
        self.assertEqual(test["treatment_b"]["sample_size"], 4)
        self.assertEqual(test["treatment_b"]["conversions"], 2)   
                
    def test_invalid_confidence_level(self):
        with self.assertRaises(ValueError) as context:
            test = self.calculator.conversion_rate(event_type=["purchase"], confidence_level=1.1)
        self.assertIn("confidence_level must be between 0 and 1", str(context.exception))

    def test_bounded_confidence_interval(self):
        test = self.calculator.conversion_rate(event_type=["purchase"])
        for variant, stats in test.items():
            lower, upper = stats["confidence_interval"]
            self.assertGreaterEqual(lower, 0.0)
            self.assertLessEqual(upper, 1.0)
            self.assertLessEqual(lower, upper)

    def test_zero_conversions(self):
        test = self.calculator.conversion_rate(event_type="subscription")

        for variant, stats in test.items():
            self.assertAlmostEqual(stats["value"], 0.0, places=5)
            self.assertGreaterEqual(stats["sample_size"], 0)
            self.assertEqual(stats["conversions"], 0)
        
    def test_date_filtering(self):
        test = self.calculator.conversion_rate(event_type="purchase", start_date=datetime(2026, 1, 5), end_date=datetime(2026, 1, 10))
        test_all_time = self.calculator.conversion_rate(event_type=["purchase"], use_experiment_dates=False)
        
        self.assertGreaterEqual(test["control"]["conversions"], 1)

        self.assertGreaterEqual(test_all_time["control"]["conversions"], 2)

class TestCompareConversionRates(unittest.TestCase):
    
    def setUp(self):
        self.experiment = _create_valid_experiment()
        self.engine = AssignmentEngine(self.experiment, {"control": 0.4, "treatment_a": 0.3, "treatment_b": 0.3})
        self.store = EventStore()
        for event in _populate_events():
            self.store.track_event(event)
        self.analyzer = Analyzer(self.experiment, self.engine, self.store)
        self.calculator = MetricsCalculator(self.analyzer)
        self.control_variant = "control"
        self.treatment_variants = ["treatment_a", "treatment_b"]
    
    def test_compare_basic_structure(self):
        test = self.calculator.compare_conversion_rates(event_type=["purchase"], control_variant=self.control_variant, treatment_variants=self.treatment_variants)
        expected_groups = {"treatment_a_vs_control", "treatment_b_vs_control"}
        expected_keys = {
            "control_value", 
            "treatment_value", 
            "absolute_lift", 
            "relative_lift", 
            "p_value", 
            "z_stat",
            "valid_test",
            "reason",
            "alpha_threshold",
            "statistically_significant",
            "confidence_interval"
            }

        self.assertEqual(set(test.keys()), expected_groups)

        for comparison, calcs in test.items():
            self.assertEqual(set(calcs.keys()), expected_keys)
            self.assertIsInstance(calcs["control_value"], float)
            self.assertIsInstance(calcs["treatment_value"], float)
            self.assertIsInstance(calcs["absolute_lift"], float)
            self.assertIsInstance(calcs["relative_lift"], float)
            self.assertIsInstance(calcs["p_value"], float)
            self.assertTrue(isinstance(calcs["z_stat"], float) or calcs["z_stat"] is None)
            self.assertIsInstance(calcs["valid_test"], bool)
            self.assertTrue(isinstance(calcs["reason"], str) or calcs["reason"] is None)
            self.assertIsInstance(calcs["alpha_threshold"], float)
            self.assertIsInstance(calcs["statistically_significant"], bool)
            self.assertIsInstance(calcs["confidence_interval"], tuple)
            self.assertEqual(len(calcs["confidence_interval"]), 2)
    
    def test_compare_lift_calculations(self):
        test = self.calculator.compare_conversion_rates(event_type=["purchase"], control_variant=self.control_variant, treatment_variants=self.treatment_variants)

        # Treatment_a vs Control group
        self.assertAlmostEqual(test["treatment_a_vs_control"]["absolute_lift"], 0.166666, places=5)
        self.assertAlmostEqual(test["treatment_a_vs_control"]["relative_lift"], 0.5, places=5)

        # Treatment_b vs Control group
        self.assertAlmostEqual(test["treatment_b_vs_control"]["absolute_lift"], 0.166666, places=5)
        self.assertAlmostEqual(test["treatment_b_vs_control"]["relative_lift"], 0.5, places=5)

    def test_p_values(self):
        test = self.calculator.compare_conversion_rates(event_type=["purchase"], control_variant=self.control_variant, treatment_variants=self.treatment_variants)

        # Treatment_a vs Control group
        self.assertAlmostEqual(test["treatment_a_vs_control"]["p_value"], 0.709388, places=5)

        # Treatment_b vs Control group
        self.assertAlmostEqual(test["treatment_b_vs_control"]["p_value"], 0.659243, places=5)
    
    def test_bonferroni_correction(self):
        test = self.calculator.compare_conversion_rates(event_type=["purchase"], control_variant=self.control_variant, treatment_variants=self.treatment_variants)
        alpha = 0.05 / len(self.treatment_variants)

        for comparison, calcs in test.items():
            self.assertAlmostEqual(calcs["alpha_threshold"], alpha, places=5)

    def test_invalid_control_variant(self):
        with self.assertRaises(ValueError) as context:
            self.calculator.compare_conversion_rates(event_type="purchase", control_variant="nonexistent_variant", treatment_variants=["treatment_a"])
        self.assertIn("has no data", str(context.exception))

    def test_invalid_treatment_variant(self):
        with self.assertRaises(ValueError) as context:
            self.calculator.compare_conversion_rates(event_type="purchase", control_variant=self.control_variant, treatment_variants=["treatment_c"])
        self.assertIn("has no data", str(context.exception))

    def test_empty_treatment_variants(self):
        with self.assertRaises(ValueError) as context:
            self.calculator.compare_conversion_rates(event_type=["purchase"], control_variant=self.control_variant, treatment_variants=[])
        self.assertIn("treatment variant(s) not found", str(context.exception))

    def test_invalid_alt_hyp(self):
        with self.assertRaises(ValueError) as context:
            self.calculator.compare_conversion_rates(event_type=["purchase"], control_variant=self.control_variant, treatment_variants=self.treatment_variants, alternative="equal")
        self.assertIn("unsupported alternative hypothesis", str(context.exception))

    def test_confidence_intervals_bounded(self):
        test = self.calculator.compare_conversion_rates(
            event_type="purchase",
            control_variant=self.control_variant,
            treatment_variants=self.treatment_variants
        )
        
        for comparison, calcs in test.items():
            lower, upper = calcs["confidence_interval"]
            self.assertLessEqual(lower, upper)
            self.assertLessEqual(lower, calcs["absolute_lift"])
            self.assertGreaterEqual(upper, calcs["absolute_lift"])

    def test_caching_works(self):

        # First call - should compute and cache
        result1 = self.calculator.conversion_rate(event_type="purchase")
        cache_size_after_first = len(self.calculator._cache)
        
        # Cache should have entries now
        self.assertGreater(cache_size_after_first, 0)
        
        # Second call with SAME parameters - should use cache
        result2 = self.calculator.conversion_rate(event_type="purchase")
        cache_size_after_second = len(self.calculator._cache)
        
        # Cache size shouldn't increase (reused existing cache)
        self.assertEqual(cache_size_after_first, cache_size_after_second)
        
        # Results should be identical
        self.assertEqual(result1, result2)
        
        # Third call with DIFFERENT parameters - should add to cache
        result3 = self.calculator.conversion_rate(event_type="click")
        cache_size_after_third = len(self.calculator._cache)
        
        # Cache size should increase
        self.assertGreater(cache_size_after_third, cache_size_after_second)

if __name__ == "__main__":
    unittest.main()