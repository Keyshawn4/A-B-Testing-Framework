
from dataclasses import dataclass
from experiment import Experiment, ExperimentDates, ExperimentVariables
from assignment import AssignmentEngine
from events import EventStore, Event
from datetime import datetime
from typing import Optional


@dataclass
class EnrichedEvent:
    event: Event
    variant: str

class Analyzer:

    def __init__(self, experiment: Experiment, assignment_engine: AssignmentEngine, event_store: EventStore):
        self.experiment = experiment
        event_subset = event_store.get_events([self.experiment.name])
        self.population = list({event.user_id for event in event_subset})
        self.assignments = assignment_engine.assign(self.population)
        self.enriched_events = [EnrichedEvent(event, self.assignments[event.user_id]) for event in event_subset]  
 
    def get_events(
        self,
        user_id: Optional[list[str]] = None,
        variant: Optional[list[str]] = None, 
        event_type: Optional[list[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        use_experiment_dates: bool = True
        ) -> list[EnrichedEvent]:
        if use_experiment_dates:
            if start_date is None:
                start_date = self.experiment.dates.start
            if end_date is None:
                end_date = self.experiment.dates.end

        results = self.enriched_events

        if user_id is not None:
            results = [enriched_event for enriched_event in results if enriched_event.event.user_id in user_id]
        if variant is not None:
            results = [enriched_event for enriched_event in results if enriched_event.variant in variant]
        if event_type is not None:
            results = [enriched_event for enriched_event in results if enriched_event.event.event_type in event_type]
        if start_date is not None:
            results = [enriched_event for enriched_event in results if enriched_event.event.timestamp >= start_date]
        if end_date is not None:
            results = [enriched_event for enriched_event in results if enriched_event.event.timestamp <= end_date]
        
        return results

        
