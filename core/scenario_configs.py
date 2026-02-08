"""
Configuration for sample experiment scenarios.
Each scenario defines:
- Experiment metadata
- JSON data file path
- Variant weights for assignment
- Key metrics to analyze
"""

from datetime import datetime
from experiment import Experiment, ExperimentVariables, ExperimentDates

SCENARIOS = {
    "E-Commerce Checkout Button": {
        "json_file": "scenario1_ecommerce_checkout.json",
        "experiment": Experiment(
            name="E-Commerce checkout button",
            variables=ExperimentVariables(
                test="Button color",
                target="Purchase conversion",
                optional=["page_view", "add_to_cart", "checkout_click"],
                descriptions={
                    "Button color": "Blue (control) vs Green (treatment)",
                    "Purchase conversion": "Percentage of users who complete purchase"
                }
            ),
            dates=ExperimentDates(
                start=datetime(2026, 1, 1),
                end=datetime(2026, 1, 31)
            ),
            design="Randomized Control Trial",
            hypothesis="Green checkout button will increase purchase conversion",
            null_hypothesis="Button color has no effect on purchase conversion",
            guardrail_metrics=[],
            notes="Testing whether button color affects final conversion in checkout flow"
        ),
        "variant_weights": {"control": 0.5, "treatment": 0.5},
        "target_event_type": "purchase",
        "description": "Clear winner scenario - treatment shows significant lift"
    },
    
    "Email Subject Line": {
        "json_file": "scenario2_email_subject.json",
        "experiment": Experiment(
            name="Email subject line",
            variables=ExperimentVariables(
                test="Subject line",
                target="Click-throughs",
                optional=["email_open", "unsubscribe"],
                descriptions={
                    "Subject line": "Testing three different subject line variations",
                    "Click-throughs": "Percentage of users who click through to website"
                }
            ),
            dates=ExperimentDates(
                start=datetime(2026, 1, 1),
                end=datetime(2026, 1, 31)
            ),
            design="Randomized Control Trial",
            hypothesis="Changing the subject line will increase click-through rate",
            null_hypothesis="Subject line has no effect on click-through rate",
            guardrail_metrics=["unsubscribe"],
            notes="One-time email campaign testing subject line effectiveness"
        ),
        "variant_weights": {"control": 0.4, "treatment_a": 0.3, "treatment_b": 0.3},
        "target_event_type": "click_through",
        "description": "Inconclusive scenario - small differences, not statistically significant"
    },

    "Aggressive Pricing Discount": {
    "json_file": "scenario3_pricing_discount.json",
    "experiment": Experiment(
        name="Aggressive pricing discount",
        variables=ExperimentVariables(
            test="Discount amount",
            target="Subscription conversion",
            optional=["page_view", "click_subscribe_button"],
            descriptions={
                "Discount amount": "Standard pricing (control) vs 40% discount (treatment)",
                "Subscription conversion": "Percentage of users who subscribe"
            }
        ),
        dates=ExperimentDates(
            start=datetime(2026, 1, 1),
            end=datetime(2026, 1, 31)
        ),
        design="Randomized Control Trial",
        hypothesis="Offering a 40% discount will increase subscription conversion",
        null_hypothesis="Discount has no effect on subscription conversion",
        guardrail_metrics=["revenue"],
        notes="Testing trade-off between conversion rate and revenue per subscription"
    ),
    "variant_weights": {"control": 0.5, "treatment": 0.5},
    "target_event_type": "successful_subscription",
    "guardrail_event_type": "successful_subscription",
    "description": "Guardrail violation scenario - conversion increases but revenue decreases"
}
}