# Usage Guide

This guide covers how to use the A/B Testing Framework for analyzing experiments.

## Table of Contents
- [Quick Start with Sample Scenarios](#quick-start-with-sample-scenarios)
- [Creating Custom Experiments](#creating-custom-experiments)
- [Understanding Dashboard Tabs](#understanding-dashboard-tabs)
- [Interpreting Results](#interpreting-results)
- [Troubleshooting](#troubleshooting)

## Quick Start with Sample Scenarios

The framework includes three pre-built scenarios demonstrating different experimental outcomes.

### Running the Dashboard

1. Navigate to the core directory:
```bash
cd core
```

2. Start the Streamlit dashboard:
```bash
python -m streamlit run dashboard.py
```

3. Open your browser to `http://localhost:8501`

### Loading a Scenario

1. Use the sidebar dropdown to select a scenario:
   - E-Commerce Checkout Button
   - Email Subject Line
   - Aggressive Pricing Discount

2. Click "Load Scenario"

3. The dashboard will display experiment details and populate all analysis tabs

## Creating Custom Experiments

### Step 1: Define Your Experiment

Create an experiment configuration:
```python
from experiment import Experiment, ExperimentVariables, ExperimentDates
from datetime import datetime

experiment = Experiment(
    name="My Custom Test",
    variables=ExperimentVariables(
        test="Independent variable being tested",
        target="Dependent variable being measured"
    ),
    dates=ExperimentDates(
        start=datetime(2026, 1, 1),
        end=datetime(2026, 1, 31)
    ),
    design="Randomized Control Trial",
    hypothesis="Expected outcome of the test",
    null_hypothesis="Statement of no effect"
)
```

### Step 2: Assign Users to Variants
```python
from assignment import AssignmentEngine

# Define variant weights (must sum to 1.0)
variant_weights = {
    "control": 0.5,
    "treatment": 0.5
}

# Create assignment engine
engine = AssignmentEngine(experiment, variant_weights)

# Assign users (deterministic based on user_id)
user_ids = ["user_001", "user_002", "user_003"]
assignments = engine.assign(user_ids)

# Result: {'user_001': 'control', 'user_002': 'treatment', ...}
```

### Step 3: Track Events
```python
from events import EventStore, Event
from datetime import datetime

# Initialize event store
store = EventStore()

# Track conversion events
store.track_event(Event(
    user_id="user_001",
    experiment_id="My Custom Test",
    event_type="conversion",
    timestamp=datetime.now(),
    value=None,  # Optional numeric value (e.g., revenue)
    metadata={"variant": "control"}  # Optional additional data
))

# Save events to file
store.save_to_file("my_experiment_events.json")
```

### Step 4: Analyze Results
```python
from analyzer import Analyzer
from metrics import MetricsCalculator

# Create analyzer
analyzer = Analyzer(experiment, engine, store)

# Calculate metrics
calculator = MetricsCalculator(analyzer)

# Get conversion rates by variant
conversion_rates = calculator.conversion_rate(event_type="conversion")

# Compare variants statistically
comparison = calculator.compare_conversion_rates(
    event_type="conversion",
    control_variant="control",
    treatment_variants=["treatment"]
)

# Print results
for variant, metrics in conversion_rates.items():
    print(f"{variant}: {metrics['value']:.2%} ({metrics['conversions']}/{metrics['sample_size']})")

print(f"P-value: {comparison['treatment_vs_control']['p_value']:.4f}")
print(f"Statistically significant: {comparison['treatment_vs_control']['statistically_significant']}")
```

## Understanding Dashboard Tabs

### Tab 1: Experiment Overview

Displays experiment metadata and configuration:

- **Experiment Details**: Hypothesis, design, dates, and variables
- **Variant Configuration**: Assigned weights for each variant
- **Sample Size Distribution**: Number of users in each variant group
- **Guardrail Metrics**: Secondary metrics being monitored (if applicable)

### Tab 2: Metrics & Analysis

Shows statistical analysis with AI-generated insights:

**AI-Generated Insights Section:**
- Executive summary of results
- Key findings with specific numbers
- Statistical confidence assessment
- Business recommendation
- Risks and considerations

**Conversion Rates Table:**
- Conversion rate for each variant
- Sample size and number of conversions
- 95% confidence interval

**Statistical Comparison Table:**
- Absolute lift (percentage point difference)
- Relative lift (percent change)
- P-value and statistical significance
- Validity checks (sample size requirements)

**Visualization:**
- Bar chart with error bars showing conversion rates and confidence intervals

**Guardrail Metrics** (if applicable):
- Revenue or other secondary metrics by variant
- Percentage change calculations

### Tab 3: Event Explorer

Interactive event data browser:

**Filters:**
- Variant selector (multi-select)
- Event type selector (multi-select)
- Date range (custom or experiment dates)

**Event Data Table:**
- Timestamp, User ID, Variant, Event Type, Value
- Sortable and searchable
- Paginated display

**Download:**
- Export filtered events as CSV

**Timeline Visualization:**
- Line chart showing event volume over time by variant

## Interpreting Results

### Statistical Significance

**P-value < 0.05**: Result is statistically significant
- Unlikely to be due to random chance
- Strong evidence for a real effect

**P-value ≥ 0.05**: Result is not statistically significant
- Could be due to random variation
- Insufficient evidence to conclude there's an effect

### Confidence Intervals

The 95% confidence interval shows the range where the true conversion rate likely falls:

- **Narrow intervals**: More precise estimate (larger sample size)
- **Wide intervals**: Less precise estimate (smaller sample size)
- **Overlapping intervals**: Variants may not be truly different
- **Non-overlapping intervals**: Strong evidence of difference

### Effect Size

**Absolute Lift**: Percentage point difference
- Example: 3% → 5% = +2 percentage points

**Relative Lift**: Percent change
- Example: 3% → 5% = +66.7% relative lift

Both metrics matter:
- Small absolute lift + large relative lift = Baseline was very low
- Large absolute lift + small relative lift = Baseline was high

### Multiple Comparisons

When testing multiple treatments, the framework applies Bonferroni correction:
- Adjusted alpha = 0.05 / number of comparisons
- More conservative threshold to avoid false positives

### Guardrail Metrics

Secondary metrics that shouldn't degrade:
- Revenue per user
- Engagement metrics
- Customer satisfaction

A treatment may increase conversions but hurt guardrails - this represents a trade-off requiring business judgment.

## Troubleshooting

### "No secrets found" Error

**Problem**: Streamlit can't find your API key

**Solution**: 
1. Ensure `.streamlit/secrets.toml` exists in the correct location
2. For dashboard in `core/`, secrets should be in project root OR `core/.streamlit/`
3. Verify file contains: `OPENAI_API_KEY = "sk-..."`

### "Module not found" Error

**Problem**: Required package not installed

**Solution**:
```bash
pip install streamlit pandas plotly openai scipy --break-system-packages
```

### "Valid test: False" in Statistical Comparison

**Problem**: Sample size too small for reliable statistical test

**Requirements**:
- At least 5 expected conversions in each group
- At least 5 expected non-conversions in each group

**Solution**: Run experiment longer to collect more data

### Conversion Rates Look Wrong

**Problem**: Denominator doesn't match expectations

**Check**:
1. Are you using the right event type for conversion?
2. Are all assigned users in the data? (Check for exposure events)
3. Is the date range correct?

**Debug**:
```python
# Check population size
print(f"Total population: {len(analyzer.population)}")

# Check event counts
event_counts = {}
for event in analyzer.enriched_events:
    event_counts[event.event.event_type] = event_counts.get(event.event.event_type, 0) + 1
print(event_counts)
```

### Dashboard Won't Load Data

**Problem**: Error when clicking "Load Scenario"

**Common causes**:
1. JSON file missing or corrupted
2. Scenario config references wrong file path
3. Event data format mismatch

**Solution**:
- Check browser console for specific error
- Verify JSON file exists in `core/` directory
- Regenerate data using `generate_scenario*.py` scripts

### AI Insights Not Generating

**Problem**: Error or blank section in Tab 2

**Check**:
1. API key is valid and has credits
2. Network connection is working
3. Check terminal for error messages

**Test API separately**:
```python
from openai import OpenAI
import streamlit as st

client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])
response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "Hello"}]
)
print(response.choices[0].message.content)
```

## Advanced Usage

### Custom Event Types

Track multiple event types in a single experiment:
```python
# Track both page views and conversions
store.track_event(Event(
    user_id="user_001",
    experiment_id="My Test",
    event_type="page_view",
    timestamp=datetime.now()
))

store.track_event(Event(
    user_id="user_001",
    experiment_id="My Test",
    event_type="conversion",
    timestamp=datetime.now()
))

# Calculate different metrics
page_view_rate = calculator.conversion_rate(event_type="page_view")
conversion_rate = calculator.conversion_rate(event_type="conversion")
```

### Revenue Analysis

Include revenue values for financial analysis:
```python
store.track_event(Event(
    user_id="user_001",
    experiment_id="My Test",
    event_type="purchase",
    timestamp=datetime.now(),
    value=99.99  # Revenue amount
))

# Calculate total revenue by variant
revenue_by_variant = {}
for enriched_event in analyzer.enriched_events:
    if enriched_event.event.event_type == "purchase" and enriched_event.event.value:
        variant = enriched_event.variant
        revenue_by_variant[variant] = revenue_by_variant.get(variant, 0) + enriched_event.event.value
```

### Multiple Treatment Groups

Test multiple variations simultaneously:
```python
# Three-way split
variant_weights = {
    "control": 0.4,
    "treatment_a": 0.3,
    "treatment_b": 0.3
}

engine = AssignmentEngine(experiment, variant_weights)

# Compare all treatments to control
comparison = calculator.compare_conversion_rates(
    event_type="conversion",
    control_variant="control",
    treatment_variants=["treatment_a", "treatment_b"]
)

# Bonferroni correction automatically applied (alpha = 0.05 / 2 = 0.025)
```

### Filtering Events

Analyze specific user segments or time periods:
```python
# Get events for specific users
user_subset = analyzer.get_events(user_id=["user_001", "user_002"])

# Get events for specific variant
control_events = analyzer.get_events(variant=["control"])

# Get events in date range
from datetime import datetime
january_events = analyzer.get_events(
    start_date=datetime(2026, 1, 1),
    end_date=datetime(2026, 1, 15),
    use_experiment_dates=False
)
```

## Best Practices

### Experiment Design

1. **Define clear hypotheses** before running experiments
2. **Choose appropriate sample sizes** (power analysis recommended)
3. **Set guardrail metrics** to catch unintended consequences
4. **Run for full business cycles** (e.g., full weeks to account for weekday/weekend differences)

### Data Quality

1. **Include exposure events** for all assigned users
2. **Track events in chronological order** per user
3. **Validate data** before analysis (check for duplicates, outliers)
4. **Document metadata** for reproducibility

### Statistical Rigor

1. **Don't peek** - wait for planned sample size before analyzing
2. **Use appropriate corrections** for multiple comparisons
3. **Consider practical significance** not just statistical significance
4. **Monitor guardrails** throughout the experiment

### Implementation

1. **Start small** - test framework with small sample before scaling
2. **Validate assignments** - verify determinism and distribution
3. **Monitor performance** - track API costs and response times
4. **Version control** - track experiment configurations and code changes