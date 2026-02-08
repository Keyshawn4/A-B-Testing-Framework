
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

@dataclass
class ExperimentDates:
    start: datetime
    end: datetime

@dataclass
class ExperimentVariables:
    test: str
    target: str
    optional: list[str] = field(default_factory=list)
    descriptions: dict[str, str] = field(default_factory=dict)

class Experiment:
   
    """
    Represents an A/B experiment definition with validation.

    Attributes:
        name (str): Name of the experiment
        test_variable (str): The independent variable being tested
        target_variable (str): The dependent variable being measured
        start_date (datetime): When the experiment starts
        end_date (datetime): When the experiment ends
        design (str): The design type (e.g., "Randomized Control Trial, t-test, A/A test, etc.")
        hypothesis (str): Expected outcome
        null_hypothesis (str): Opposite of expected outcome
        optional_variables (list, optional): Additional variables to track
        variable_descriptions (dict, optional): Description of variables
        guardrail_metrics (list, optional): Metrics to monitor for side-effects
        notes (str, optional): Additional notes
    """

    ALLOWED_EXPERIMENT_DESIGNS = ["Randomized Control Trial", "t-test", "A/A test"]

     # Constructor
    def __init__(
        self,
        name: str,
        variables: ExperimentVariables,
        dates: ExperimentDates,
        design: str,
        hypothesis: str,
        null_hypothesis: str,
        *,
        guardrail_metrics: Optional[list] = None,
        notes: str = ''
    ):
        
        # Required attributes
        self.name = name
        self.variables = variables
        self.dates = dates
        self.design = design
        self.hypothesis = hypothesis
        self.null_hypothesis = null_hypothesis

        # Optional attributes
        self.guardrail_metrics = guardrail_metrics or []
        self.notes = notes

        # Validate the new experiment
        self.validate_experiment() # Comment this out if you would like to run the tests in main

    def validate_experiment(self):

        # Ensure argument presence
        if not self.name:
            raise ValueError("Name cannot be empty")
        if not self.variables.test:
            raise ValueError("Test variable cannot be empty")
        if not self.variables.target:
            raise ValueError("Target variable cannot be empty")
        if not self.design:
            raise ValueError("Design cannot be empty")
        if not self.hypothesis:
            raise ValueError("Hypothesis cannot be empty")

        # Ensure logical start and end date
        if self.dates.start > self.dates.end:
            raise ValueError("Start date cannot be after end date")
        
        # Ensure test and target variables not the  same
        if self.variables.test == self.variables.target:
            raise ValueError("Test and target variables cannot be the same")

        # Ensure submitted experiment design is supported
        if self.design not in self.ALLOWED_EXPERIMENT_DESIGNS:
            raise ValueError(f"Supported experimental designs {self.ALLOWED_EXPERIMENT_DESIGNS}, got '{self.design}'")

    # Provides the detailed string representation with all non-empty attributes
    def detailed_str(self):
        string = str(self)
        if self.null_hypothesis:
            string += f"Null hypothesis: {self.null_hypothesis}\n"

        if self.variables.optional:
            string += "Optional variables: \n"
            for variable in self.variables.optional:
                string += f"- {variable}\n"

        if self.variables.descriptions:
            string += "Variable descriptions: \n"
            for variable, description in self.variables.descriptions.items():
                string += f"- {variable}: {description}\n"
        
        if self.guardrail_metrics:
            string += "Guardrail variables: \n"
            for metric in self.guardrail_metrics:
                string += f"- {metric}\n"

        if self.notes:
            string += f"Notes: {self.notes}\n"
        
        return string

    def __str__(self):
        string = f"Experiment: {self.name}\n"
        string += f"Testing: {self.variables.test} → {self.variables.target}\n"
        string += f"Period: {self.dates.start.strftime('%b %d, %Y')} - {self.dates.end.strftime('%b %d, %Y')}\n"
        string += f"Design: {self.design}\n"
        string += f"Hypothesis: {self.hypothesis}\n"
        return string

