# A/B Testing Framework with AI-Powered Insights

A production-ready A/B testing framework built in Python with automated experiment analysis powered by large language models. Demonstrates practical integration of AI into product analytics workflows.

## Project Overview

This framework provides end-to-end A/B testing capabilities, from experiment design and user assignment to statistical analysis and AI-generated insights. The system handles deterministic user assignment, event tracking, statistical testing, and generates natural language insights about experiment results.

## Key Features

### Core Framework
- **Deterministic User Assignment**: Hash-based assignment ensures consistent user experiences across sessions
- **Statistical Analysis**: Automated calculation of conversion rates, confidence intervals, p-values, and effect sizes
- **Guardrail Metrics**: Monitor secondary metrics (e.g., revenue) to detect unintended consequences
- **Multiple Variant Support**: Compare control against multiple treatment groups with proper correction for multiple comparisons

### AI Integration
- **Automated Insight Generation**: Integration with OpenAI API to generate professional analysis of experiment results
- **Actionable Recommendations**: System provides specific business recommendations based on statistical significance and practical impact
- **Risk Assessment**: Automatically identifies concerns including guardrail violations, sample size issues, and statistical validity problems

### Interactive Dashboard
- **Streamlit-based UI**: Web interface for experiment configuration and analysis
- **Real-time Filtering**: Explore events by variant, event type, and date range
- **Visualization**: Interactive charts showing conversion rates with confidence intervals and event timelines
- **Data Export**: Download filtered event data in CSV format for external analysis

## Quick Start

### Prerequisites
- Python 3.11 or higher
- pip package manager
- OpenAI API key

### Installation

1. Clone the repository
```bash
git clone <repository-url>
cd AB_Testing_Framework
```

2. Install dependencies
```bash
pip install streamlit pandas plotly openai scipy --break-system-packages
```

3. Configure API credentials

Create `.streamlit/secrets.toml`:
```toml
OPENAI_API_KEY = "your-api-key-here"
```

4. Run the dashboard
```bash
cd core
python -m streamlit run dashboard.py
```

5. Navigate to `http://localhost:8501` in your browser

## Sample Scenarios

The framework includes three realistic test scenarios demonstrating different experimental outcomes:

**Scenario 1: E-Commerce Checkout Button**
- Test hypothesis: Changing button color from blue to green increases purchase conversion
- Result: Treatment shows statistically significant lift (9% to 13.5% conversion)
- Demonstrates: Clear winner identification and statistical significance testing

**Scenario 2: Email Subject Line Variations**
- Test hypothesis: Alternative subject lines improve email engagement
- Result: Small differences observed but not statistically significant
- Demonstrates: Proper handling of inconclusive results and multiple comparison correction

**Scenario 3: Aggressive Pricing Discount**
- Test hypothesis: 40% discount increases subscription conversion
- Result: Conversion increases (2% to 3%) but revenue decreases by 10%
- Demonstrates: Trade-off analysis and guardrail metric monitoring

## Architecture

### System Design

The framework follows a modular architecture with clear separation of concerns:
```
Streamlit Dashboard Layer
    ├── Experiment Overview Tab
    ├── Metrics & Analysis Tab (with AI insights)
    └── Event Explorer Tab

Business Logic Layer
    ├── Analyzer (event filtering and enrichment)
    ├── MetricsCalculator (statistical computations)
    └── InsightsGenerator (AI integration)

Core Framework Layer
    ├── AssignmentEngine (deterministic hashing)
    ├── EventStore (event persistence)
    └── Experiment (configuration and validation)

External Services
    └── OpenAI API (insight generation)
```

### Core Components

**experiment.py**: Defines experiment configuration including hypothesis, variables, dates, and validation rules

**assignment.py**: Implements deterministic hash-based user assignment with configurable variant weights

**events.py**: Handles event tracking, storage, and retrieval with support for JSON serialization

**analyzer.py**: Enriches events with variant assignments and provides filtering capabilities

**metrics.py**: Calculates conversion rates, confidence intervals, and performs statistical hypothesis tests

**insights.py**: Extracts structured experiment data and generates natural language insights via OpenAI API

**dashboard.py**: Streamlit web application providing interactive experiment analysis interface

## AI Integration Implementation

The insight generation system follows this workflow:

1. **Data Extraction**: Structures experiment results into a standardized format including conversion rates, statistical test results, and guardrail metrics

2. **Prompt Construction**: Builds a detailed prompt containing experiment context and numerical results

3. **API Request**: Calls OpenAI API (GPT-4o-mini model) with temperature=0.7 for balanced creativity and accuracy

4. **Response Parsing**: Extracts and formats the generated insights for display

Example generated insight:

> "The experiment evaluating a 40% discount yielded a statistically significant increase in conversion rates (2.0% to 3.0%, p<0.001). However, this increase resulted in a 10% revenue decline. Recommendation: Consider a smaller discount (15-20%) to optimize both conversion and revenue metrics."

## Technical Design Decisions

### Hash-Based Assignment

The framework uses MD5 hashing of user_id + experiment_name for variant assignment. This approach provides:

- **Determinism**: Same user always receives same variant
- **No state requirements**: No database needed to track assignments
- **Reproducibility**: Can recreate historical assignments from user IDs
- **Industry alignment**: Mirrors production systems (Optimizely, Google Optimize)

### Exposure Event Tracking

All assigned users receive an exposure event regardless of engagement. Benefits:

- Enables intent-to-treat analysis (standard in clinical trials and rigorous A/B testing)
- Accurately measures conversion rates among all assigned users, not just engaged users
- Mirrors production experimentation platform behavior

### Statistical Methodology

- Uses two-proportion z-test for conversion rate comparisons
- Applies Bonferroni correction for multiple treatment comparisons
- Calculates Wilson score intervals for confidence bounds
- Validates sample size requirements before performing tests

## Usage Example
```python
from datetime import datetime
from experiment import Experiment, ExperimentVariables, ExperimentDates
from assignment import AssignmentEngine
from events import EventStore, Event
from analyzer import Analyzer
from metrics import MetricsCalculator

# Define experiment
experiment = Experiment(
    name="Button Color Test",
    variables=ExperimentVariables(test="Button Color", target="Purchases"),
    dates=ExperimentDates(start=datetime(2026,1,1), end=datetime(2026,1,31)),
    design="Randomized Control Trial",
    hypothesis="Green button increases purchases",
    null_hypothesis="No difference in purchase rates"
)

# Initialize assignment engine
engine = AssignmentEngine(experiment, {"control": 0.5, "treatment": 0.5})

# Assign users deterministically
user_ids = ["user_001", "user_002", "user_003"]
assignments = engine.assign(user_ids)

# Track events
store = EventStore()
store.track_event(Event(
    user_id="user_001",
    experiment_id="Button Color Test",
    event_type="purchase",
    timestamp=datetime.now()
))

# Analyze results
analyzer = Analyzer(experiment, engine, store)
calculator = MetricsCalculator(analyzer)

# Calculate conversion rates
conversion_rates = calculator.conversion_rate(event_type="purchase")

# Compare variants
comparison = calculator.compare_conversion_rates(
    event_type="purchase",
    control_variant="control",
    treatment_variants=["treatment"]
)

print(f"Control conversion: {conversion_rates['control']['value']:.2%}")
print(f"Treatment conversion: {conversion_rates['treatment']['value']:.2%}")
print(f"P-value: {comparison['treatment_vs_control']['p_value']:.4f}")
```

## Testing

Run the test suite:
```bash
python -m unittest discover tests/
```

Or run individual test files:
```bash
python -m unittest tests.test_experiment
python -m unittest tests.test_assignment
python -m unittest tests.test_events
python -m unittest tests.test_analyzer
python -m unittest tests.test_metrics
```

Test coverage includes:
- Experiment validation and configuration
- Assignment determinism and distribution accuracy
- Event storage, retrieval, and serialization
- Metrics calculation correctness
- Statistical test implementation
- Edge cases and error handling

## Project Structure
```
AB_Testing_Framework/
├── .streamlit/
│   └── secrets.toml           # API credentials (gitignored)
├── core/
│   ├── experiment.py          # Experiment configuration
│   ├── assignment.py          # User assignment logic
│   ├── events.py              # Event tracking
│   ├── analyzer.py            # Event analysis
│   ├── metrics.py             # Statistical calculations
│   ├── insights.py            # AI insight generation
│   ├── dashboard.py           # Streamlit interface
│   ├── scenario_configs.py    # Sample scenarios
│   ├── generate_scenario*.py  # Data generation
│   └── scenario*.json         # Sample datasets
├── tests/
│   ├── test_analyzer.py
│   ├── test_assignment.py
│   ├── test_events.py
│   ├── test_experiment.py
│   └── test_metrics.py
├── .gitignore
└── README.md
```

## Future Enhancements

- Bayesian A/B testing methodology
- Multi-armed bandit allocation strategies
- Sequential testing with early stopping rules
- Sample size and power calculation tools
- Database integration for production deployment
- REST API endpoints via FastAPI
- Real-time experiment monitoring dashboard

## Author

Keyshawn Felton

## Acknowledgments

This project was built using the following tools and technologies:

**Development Tools:**
- Claude (Anthropic) - AI-assisted development, code review, and debugging support
- ChatGPT (OpenAI) - Data generation script development

**Core Technologies:**
- Streamlit - Interactive web dashboard framework
- OpenAI API - Powers AI-generated experiment insights
- Plotly - Data visualization and charting
- SciPy - Statistical hypothesis testing

**Additional Libraries:**
- Pandas - Data manipulation and analysis
- Python standard library (hashlib, datetime, json)

## License

MIT License