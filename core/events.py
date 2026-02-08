
from datetime import datetime
from assignment import AssignmentEngine
from dataclasses import dataclass
from collections.abc import Iterable
from typing import Optional, Any
import json

@dataclass
class Event:
    user_id: str
    experiment_id: str
    event_type: str
    timestamp: datetime
    value: Optional[float] = None
    metadata: Optional[dict[str, Any]] = None

    # Convert an event to a dictionary for JSON storage
    def to_dict(self):
        return {
        "user_id": self.user_id, 
        "experiment_id": self.experiment_id, 
        "event_type": self.event_type, 
        "timestamp": self.timestamp.isoformat(), 
        "value": self.value, 
        "metadata": self.metadata
        }

    # Convert a dictionary from a JSON file to an event
    @classmethod
    def from_dict(cls, data: dict):
        return cls(
        data["user_id"], 
        data["experiment_id"], 
        data["event_type"], 
        datetime.fromisoformat(data["timestamp"]), 
        data["value"], 
        data["metadata"]
        )

# Stores and organizes raw experiment events.
class EventStore:
    def __init__(self):
        self.events = []

    def validate_event(self, event: Event):
        # Ensures required argument presence
        if not event.user_id:
            raise ValueError("User_id cannot be empty")
        if not event.experiment_id:
            raise ValueError("Experiment_id cannot be empty")
        if not event.event_type:
            raise ValueError("Event_type cannot be empty")
        if not event.timestamp:
            raise ValueError("Timestamp cannot be empty")

    # Adds a raw event to the store.
    def track_event(self, event: Event): 
        self.validate_event(event)
        self.events.append(event)

    # Returns all events for a given experiment.
    def get_events(self, experiment_ids: Iterable[str]):
        return [event for event in self.events if event.experiment_id in experiment_ids]
    
    # Save events to a JSON file
    def save_to_file(self, filename: str):
        with open(filename, "w") as json_file:
            events_as_dicts = [event.to_dict() for event in self.events]
            json.dump(events_as_dicts, json_file, indent=4)

    # Read in events from JSON file
    def load_from_file(self, filename: str, mode: str = 'replace'):
        self.validate_load_mode(mode)
        with open(filename, "r", encoding='utf-8') as json_file:
            data = json.load(json_file)
        loaded_events = []
        for dictionary in data:
            loaded_events.append(Event.from_dict(dictionary))
        if mode == 'replace':
            self.events = loaded_events
        elif mode == 'append':
            self.events += loaded_events

    # Validate the mode to update EventStore's list of events
    def validate_load_mode(self, mode: str):
        accepted_modes = ['replace', 'append']
        if mode not in accepted_modes:
            raise ValueError(f"Supported loading modes: {accepted_modes}, got '{mode}'")

    def __str__(self):
        return f"EventStore with {len(self.events)} events"
