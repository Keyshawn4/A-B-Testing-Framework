
import unittest
import tempfile
import os
from events import EventStore, Event 
from datetime import datetime

class TestEventStore(unittest.TestCase):

    # Helper to create test events with customizable parameters
    def _create_test_event(self, user_id="user1", experiment_id="exp1", event_type="click", timestamp=None,  value=None):
        return Event(
            user_id = user_id,
            experiment_id = experiment_id,
            event_type = event_type,
            timestamp = datetime.now(),
            value = value
        )

    # Helper to populate store with test events
    def _populate_store_with_events(self, num_users=10, num_experiments=5):
        for i in range(num_users):
            for j in range(num_experiments):
                user_id = f'user{i}'
                experiment_id = f'{i}'
                event_type = 'click'
                value = i * j
                self.store.track_event(
                    self._create_test_event(user_id, experiment_id, event_type, None, value)
                )
    
    def setUp(self):
        self.store = EventStore()
    
    # Test tracking and retrieving a single event
    def test_track_single_event(self):
        event = self._create_test_event('user0', '0', "click", None, 0)
        self.store.track_event(event)
        test = self.store.get_events(['0'])
        self.assertEqual(len(test), 1)
        self.assertEqual(test[0].experiment_id, "0")
    
    # Test tracking and retrieving multiple events for one experiment
    def test_track_multiple_events_single_experiment(self):
        for i in range(10):
            user_id = f'user{i}'
            experiment_id = f'{0}'
            event_type = 'click'
            value = i * i
            self.store.track_event(self._create_test_event(user_id, experiment_id, event_type, None, value))
        
        test = self.store.get_events(['0'])
        self.assertEqual(len(test), 10)
        expected_users = [f"user{i}" for i in range(10)]
        for event in test:
            self.assertEqual(event.experiment_id, '0')
            self.assertIn(event.user_id, expected_users)        
    
    # Test tracking and retrieving events across multiple experiments
    def test_track_multiple_events_multiple_experiments(self):
        self._populate_store_with_events()
        test = self.store.get_events(['0', '1'])
        self.assertEqual(len(test), 10)
        for event in test:
            self.assertIn(event.experiment_id, ['0', '1'])
            self.assertIn(event.user_id, ['user0', 'user1'])
    
    # Test that empty iterable returns no events
    def test_get_events_empty_iterable(self):
        test = self.store.get_events([])
        self.assertEqual(len(test), 0)
    
    # Test retrieving events for experiment that doesn't exist
    def test_get_events_nonexistent_experiment(self):
        event = self._create_test_event('user0', '0', "click", None, 0)
        self.store.track_event(event)
        test = self.store.get_events(['1'])
        self.assertEqual(len(test), 0)
    
    # Test that empty user_id raises ValueError
    def test_validate_event_empty_user_id(self):
        no_user_id = self._create_test_event('', '0', "click", None, 0)
        with self.assertRaises(ValueError) as context:
            self.store.validate_event(no_user_id)
        self.assertIn("User_id cannot be empty", str(context.exception))
    
    def test_validate_event_empty_experiment_id(self):
        """Test that empty experiment_id raises ValueError"""
        no_experiment_id = self._create_test_event('0', '', "click", None, 0)
        with self.assertRaises(ValueError) as context:
            self.store.validate_event(no_experiment_id)
        self.assertIn("Experiment_id cannot be empty", str(context.exception))

    def test_validate_event_empty_event_type(self):
        """Test that empty experiment_id raises ValueError"""
        no_event_type = self._create_test_event('0', '0', "", None, 0)
        with self.assertRaises(ValueError) as context:
            self.store.validate_event(no_event_type)
        self.assertIn("Event_type cannot be empty", str(context.exception))
    
    # Test saving to file and loading with replace mode
    def test_save_and_load_file_replace_mode(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as tmp:
            tmp_filename = tmp.name

        self._populate_store_with_events()

        try:
            self.store.save_to_file(tmp_filename)
            new_store = EventStore()
            new_store.load_from_file(tmp_filename)
            self.assertEqual(len(new_store.events), 50)

        finally:
            if os.path.exists(tmp_filename):
                os.remove(tmp_filename)
    
    # Test loading file with append mode
    def test_load_file_append_mode(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as tmp:
            tmp_filename = tmp.name

        self._populate_store_with_events()

        try:
            self.store.save_to_file(tmp_filename)
            new_store = EventStore()
            new_store.load_from_file(tmp_filename)
            new_store.load_from_file(tmp_filename, 'append')
            self.assertEqual(len(new_store.events), 100)

        finally:
            if os.path.exists(tmp_filename):
                os.remove(tmp_filename)
    
    # Test that invalid load mode raises ValueError
    def test_load_invalid_mode(self):
        accepted_modes = ['replace', 'append']
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as tmp:
            tmp_filename = tmp.name

        self._populate_store_with_events()

        try:
            self.store.save_to_file(tmp_filename)
            new_store = EventStore()
            new_store.load_from_file(tmp_filename)
            with self.assertRaises(ValueError) as context:
                new_store.load_from_file(tmp_filename, 'Invalid')
        
        finally:
            if os.path.exists(tmp_filename):
                os.remove(tmp_filename)
        
        self.assertIn(f"Supported loading modes: {accepted_modes}, got 'Invalid'", str(context.exception))


if __name__ == "__main__":
    unittest.main()