"""
AI-powered experiment insight generation using OpenAI API.
"""

import streamlit as st
from openai import OpenAI
import json


def extract_experiment_data(experiment, calculator, assignment_engine, config):
    """
    Extracts structured data from experiment for AI analysis.
    
    Args:
        experiment: Experiment object
        calculator: MetricsCalculator instance
        assignment_engine: AssignmentEngine instance
        config: Scenario config dict
        
    Returns:
        dict: Structured experiment data
    """
    # Get target event type
    target_event_type = config["target_event_type"]
    
    # Get conversion rates
    conversion_rates = calculator.conversion_rate(event_type=target_event_type)
    
    # Determine control and treatment variants
    variants = list(assignment_engine.variant_weights.keys())  # CHANGED THIS LINE
    control_variant = "control" if "control" in variants else variants[0]
    treatment_variants = [v for v in variants if v != control_variant]
    
    # Get statistical comparison
    comparison_results = calculator.compare_conversion_rates(
        event_type=target_event_type,
        control_variant=control_variant,
        treatment_variants=treatment_variants
    )
    
    # Check for guardrails
    guardrail_data = None
    if "guardrail_event_type" in config:
        guardrail_event_type = config["guardrail_event_type"]
        
        # Calculate revenue by variant
        revenue_by_variant = {}
        for enriched_event in calculator.analyzer.enriched_events:
            if (enriched_event.event.event_type == guardrail_event_type and 
                enriched_event.event.value is not None):
                revenue_by_variant.setdefault(enriched_event.variant, 0.0)
                revenue_by_variant[enriched_event.variant] += enriched_event.event.value
        
        # Calculate revenue change
        control_revenue = revenue_by_variant.get(control_variant, 0.0)
        revenue_changes = {}
        for variant in treatment_variants:
            treatment_revenue = revenue_by_variant.get(variant, 0.0)
            if control_revenue > 0:
                pct_change = (treatment_revenue - control_revenue) / control_revenue
                revenue_changes[variant] = {
                    "control_revenue": control_revenue,
                    "treatment_revenue": treatment_revenue,
                    "percent_change": pct_change
                }
        
        guardrail_data = {
            "metric": "revenue",
            "revenue_by_variant": revenue_by_variant,
            "revenue_changes": revenue_changes
        }
    
    # Structure the data
    data = {
        "experiment_name": experiment.name,
        "hypothesis": experiment.hypothesis,
        "design": experiment.design,
        "target_metric": target_event_type,
        "variants": {
            "control": control_variant,
            "treatments": treatment_variants
        },
        "conversion_rates": {
            variant: {
                "rate": metrics["value"],
                "conversions": metrics["conversions"],
                "sample_size": metrics["sample_size"],
                "confidence_interval": metrics["confidence_interval"]
            }
            for variant, metrics in conversion_rates.items()
        },
        "statistical_tests": {
            comparison_name: {
                "absolute_lift": metrics["absolute_lift"],
                "relative_lift": metrics["relative_lift"],
                "p_value": metrics["p_value"],
                "statistically_significant": metrics["statistically_significant"],
                "valid_test": metrics["valid_test"],
                "reason": metrics.get("reason")
            }
            for comparison_name, metrics in comparison_results.items()
        },
        "guardrails": guardrail_data
    }
    
    return data


def generate_insights(experiment_data):
    """
    Generates AI-powered insights from experiment data using OpenAI API.
    
    Args:
        experiment_data: Dict containing structured experiment data
        
    Returns:
        str: AI-generated insights in markdown format
    """
    # Create OpenAI client
    client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])
    
    # Build the prompt
    prompt = f"""You are an expert A/B testing analyst. Analyze this experiment and provide concise, actionable insights.

EXPERIMENT DATA:
{json.dumps(experiment_data, indent=2)}

Provide a professional analysis with these sections:

1. **Executive Summary** (2-3 sentences): What happened and what's the bottom line?

2. **Key Findings** (bullet points): Most important results from the data

3. **Statistical Confidence** (1-2 sentences): How confident should we be in these results?

4. **Recommendation** (1-2 sentences): What action should be taken based on these results?

5. **Risks & Considerations** (if any): Important caveats, concerns, or things to monitor

Be concise, data-driven, and focus on business impact. Use specific numbers from the data.
Format your response in clean markdown."""

    # Call OpenAI API
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert A/B testing analyst who provides clear, actionable insights."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        insights = response.choices[0].message.content
        return insights
        
    except Exception as e:
        return f"Error generating insights: {str(e)}"