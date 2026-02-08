
import unittest
from datetime import datetime
from analyzer import Analyzer, EnrichedEvent
from experiment import Experiment, ExperimentVariables, ExperimentDates
from assignment import AssignmentEngine
from events import EventStore, Event 

class TestAnalyzer(unittest.TestCase):
    # Helper method to create a valid experiment
    def _create_valid_experiment(self, **kwargs):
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

    def _populate_events(self):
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


    def setUp(self):
        self.experiment = self._create_valid_experiment()
        self.engine = AssignmentEngine(self.experiment, {"control": 0.4, "treatment_a": 0.3, "treatment_b": 0.3})
        self.store = EventStore()
        for event in self._populate_events():
            self.store.track_event(event)
        self.analyzer = Analyzer(self.experiment, self.engine, self.store)
        
    # Ensure that enriched events have the correct variant for the subject in the event
    def test_analyzer_receives_correct_variants(self):
        valid_variants = {"control", "treatment_a", "treatment_b"}
    
        # Check variant exists and is valid
        for enriched_event in self.analyzer.enriched_events:
            self.assertIsNotNone(enriched_event.variant)
            self.assertIn(enriched_event.variant, valid_variants)
        
        # Check consistency: same user always gets same variant
        user_variants = {}
        for enriched_event in self.analyzer.enriched_events:
            user_id = enriched_event.event.user_id
            variant = enriched_event.variant
            if user_id in user_variants:
                self.assertEqual(user_variants[user_id], variant, 
                            f"User {user_id} has inconsistent variants")
            else:
                user_variants[user_id] = variant

    # Ensure that enriched events can be retrieved with no filters (includes default date filter check)
    def test_get_events_with_no_filters(self):
        unfiltered_events = self.analyzer.get_events()
        for enriched_event in unfiltered_events:
            self.assertGreaterEqual(enriched_event.event.timestamp, self.experiment.dates.start)
            self.assertLessEqual(enriched_event.event.timestamp, self.experiment.dates.end)
            self.assertEqual(enriched_event.event.experiment_id, self.experiment.name)

    # Ensure that enriched events can be retrieved with the user_id filter
    def test_get_events_with_user_filter(self):
        users = ['user1', 'user2', 'user3']
        filtered_events = self.analyzer.get_events(user_id=users)
        for enriched_event in filtered_events:
            self.assertIn(enriched_event.event.user_id, users)

    # Ensure that enriched events can be retrieved with the variant filter
    def test_get_events_with_variant_filter(self):
        variants = ['treatment_a', 'treatment_b']
        filtered_events = self.analyzer.get_events(variant=variants)
        
        # Verify all returned events match the filter
        for event in filtered_events:
            self.assertIn(event.variant, variants)

        # Verify no events were excluded incorrectly (every event with matching variant should be in results)
        for enriched_event in self.analyzer.enriched_events:
            if enriched_event.variant in variants and \
                (self.experiment.dates.start <= enriched_event.event.timestamp <= self.experiment.dates.end):
                self.assertIn(enriched_event, filtered_events)

    # Ensure that enriched events can be retrieved with the event type filter
    def test_get_events_with_event_type_filter(self):
        event_types = ['click', 'purchase']
        filtered_events = self.analyzer.get_events(event_type=event_types)

        # Verify all returned events match the filter
        for enriched_event in filtered_events:
            self.assertIn(enriched_event.event.event_type, event_types)
        
        # Verify no events were excluded incorrectly (every event with matching variant should be in results)
        for enriched_event in self.analyzer.enriched_events:
            if enriched_event.event.event_type in event_types and \
                (self.experiment.dates.start <= enriched_event.event.timestamp <= self.experiment.dates.end):
                self.assertIn(enriched_event, filtered_events)

    # Ensure that enriched events can be retrieved with the date filter (get all dates)
    def test_get_events_with_all_dates_filter(self):
        filtered_events = self.analyzer.get_events(use_experiment_dates=False)
        for enriched_event in filtered_events:
            self.assertEqual(enriched_event.event.experiment_id, self.experiment.name)

        default_filtered = self.analyzer.get_events()  # Uses experiment dates
        self.assertGreater(len(filtered_events), len(default_filtered))

    # Ensure that enriched events can be retrieved with the date filter (get specific date range that are not the experiment's date ranges)
    def test_get_events_with_some_dates_filter(self):
        start = datetime(2026, 1, 5)
        end = datetime(2026, 1, 9)
        filtered_events = self.analyzer.get_events(start_date=start, end_date=end)
        for enriched_event in filtered_events:
            self.assertGreaterEqual(enriched_event.event.timestamp, start)
            self.assertLessEqual(enriched_event.event.timestamp, end)
            self.assertEqual(enriched_event.event.experiment_id, self.experiment.name)


if __name__ == "__main__":
    unittest.main()
