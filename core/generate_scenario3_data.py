"""
Scenario 3: Aggressive Pricing Discount Experiment
--------------------------------------------------

Generates realistic A/B test event data for a subscription pricing experiment.

KEY CHANGE: Uses AssignmentEngine for variant assignment to ensure data matches
the framework's deterministic assignment logic.

CRITICAL VALUE FIELD RULE:
- successful_subscription ONLY:
    control   -> value = 100.0
    treatment -> value = 60.0
- all other events -> value = null
"""

import json
import random
from datetime import datetime, timedelta

# Import AssignmentEngine for deterministic variant assignment
from assignment import AssignmentEngine
from experiment import Experiment, ExperimentVariables, ExperimentDates

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

random.seed(42)

EXPERIMENT_ID = "Aggressive pricing discount"

START_DATE = datetime(2026, 1, 1)
END_DATE = datetime(2026, 1, 31, 23, 59, 59)

TOTAL_USERS = 15_000

VISITOR_RATE = 0.80
CLICK_RATE = 0.10

CONTROL_CONVERSION_RATE = 0.02   # 2%
TREATMENT_CONVERSION_RATE = 0.03 # 3%

CONTROL_PRICE = 100.0
TREATMENT_PRICE = 60.0

PAGE_VIEWS_PER_USER = (1, 5)

OUTPUT_FILE = "scenario3_pricing_discount.json"

# -------------------------------------------------------------------
# Create experiment and assignment engine
# -------------------------------------------------------------------

# Create experiment object (matches scenario_configs.py)
experiment = Experiment(
    name=EXPERIMENT_ID,
    variables=ExperimentVariables(
        test="Discount amount",
        target="Subscription conversion"
    ),
    dates=ExperimentDates(start=START_DATE, end=END_DATE),
    design="Randomized Control Trial",
    hypothesis="Offering a 40% discount will increase subscription conversion",
    null_hypothesis="Discount has no effect on subscription conversion"
)

# Generate all user IDs
all_users = [f"user_{i:05d}" for i in range(1, TOTAL_USERS + 1)]

# Use AssignmentEngine for deterministic variant assignment
engine = AssignmentEngine(experiment, {"control": 0.5, "treatment": 0.5})
user_variant = engine.assign(all_users)

# Split users by assigned variant
control_users = [u for u in all_users if user_variant[u] == "control"]
treatment_users = [u for u in all_users if user_variant[u] == "treatment"]

print(f"Assignment Engine Results:")
print(f"  Control users: {len(control_users)}")
print(f"  Treatment users: {len(treatment_users)}")

# -------------------------------------------------------------------
# Time helpers
# -------------------------------------------------------------------

def random_timestamp():
    """Generate random timestamp across full experiment range."""
    delta = END_DATE - START_DATE
    return START_DATE + timedelta(
        seconds=random.randint(0, int(delta.total_seconds()))
    )

def iso(ts: datetime) -> str:
    return ts.isoformat()

# -------------------------------------------------------------------
# Visitor selection (~80% of each variant)
# -------------------------------------------------------------------

control_visitors = set(
    random.sample(control_users, int(len(control_users) * VISITOR_RATE))
)

treatment_visitors = set(
    random.sample(treatment_users, int(len(treatment_users) * VISITOR_RATE))
)

visitors = control_visitors | treatment_visitors

# -------------------------------------------------------------------
# Click selection (~10% of visitors from each variant)
# -------------------------------------------------------------------

control_clickers = set(
    random.sample(list(control_visitors), int(len(control_visitors) * CLICK_RATE))
)

treatment_clickers = set(
    random.sample(list(treatment_visitors), int(len(treatment_visitors) * CLICK_RATE))
)

clickers = control_clickers | treatment_clickers

# -------------------------------------------------------------------
# Subscription selection (EXACT CONVERSION RATES per variant)
# -------------------------------------------------------------------

# Control: 2% of total control users
control_target_subs = int(len(control_users) * CONTROL_CONVERSION_RATE)
# Must be clickers
control_subscribers = set(
    random.sample(list(control_clickers), min(control_target_subs, len(control_clickers)))
)

# Treatment: 3% of total treatment users
treatment_target_subs = int(len(treatment_users) * TREATMENT_CONVERSION_RATE)
# Must be clickers
treatment_subscribers = set(
    random.sample(list(treatment_clickers), min(treatment_target_subs, len(treatment_clickers)))
)

subscribers = control_subscribers | treatment_subscribers

print(f"\nSubscriber Selection:")
print(f"  Control: {len(control_subscribers)} subscribers (target: {control_target_subs})")
print(f"  Treatment: {len(treatment_subscribers)} subscribers (target: {treatment_target_subs})")

# -------------------------------------------------------------------
# Event generation
# -------------------------------------------------------------------

events = []

for user_id in all_users:
    variant = user_variant[user_id]
    user_events = []

    # -------------------------
    # EXPOSURE (ASSIGNMENT EVENT)
    # -------------------------
    # Every assigned user gets an exposure event
    exposure_time = START_DATE + timedelta(
        hours=random.randint(0, 2),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59)
    )
    
    user_events.append({
        "user_id": user_id,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "exposure",
        "timestamp": iso(exposure_time),
        "value": None,
        "metadata": {"variant": variant}
    })

    # -------------------------
    # PAGE VIEWS
    # -------------------------
    if user_id not in visitors:
        # User was assigned but never visited - only has exposure event
        events.extend(user_events)
        continue

    # User visited - generate page views
    page_view_count = random.randint(*PAGE_VIEWS_PER_USER)
    
    # First page view can happen any time during experiment
    first_page_view = random_timestamp()
    
    page_view_times = [first_page_view]
    for _ in range(page_view_count - 1):
        page_view_times.append(
            page_view_times[-1] + timedelta(minutes=random.randint(5, 120))
        )

    for ts in page_view_times:
        user_events.append({
            "user_id": user_id,
            "experiment_id": EXPERIMENT_ID,
            "event_type": "page_view",
            "timestamp": iso(ts),
            "value": None,
            "metadata": {"variant": variant}
        })

    last_page_view_time = page_view_times[-1]

    # -------------------------
    # CLICK SUBSCRIBE
    # -------------------------
    if user_id not in clickers:
        events.extend(user_events)
        continue

    click_time = last_page_view_time + timedelta(
        minutes=random.randint(5, 60)
    )

    # Safety: ensure click is still within experiment window
    if click_time > END_DATE:
        click_time = END_DATE - timedelta(minutes=1)

    user_events.append({
        "user_id": user_id,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "click_subscribe_button",
        "timestamp": iso(click_time),
        "value": None,
        "metadata": {"variant": variant}
    })

    # -------------------------
    # SUCCESSFUL SUBSCRIPTION
    # -------------------------
    if user_id in subscribers:
        subscription_time = click_time + timedelta(
            minutes=random.randint(2, 30)
        )

        # DATE-RANGE FIX: clamp to experiment window
        if subscription_time > END_DATE:
            subscription_time = min(
                END_DATE,
                click_time + timedelta(minutes=2)
            )

        price = CONTROL_PRICE if variant == "control" else TREATMENT_PRICE

        user_events.append({
            "user_id": user_id,
            "experiment_id": EXPERIMENT_ID,
            "event_type": "successful_subscription",
            "timestamp": iso(subscription_time),
            "value": price,
            "metadata": {"variant": variant}
        })

    # Ensure chronological order per user
    user_events.sort(key=lambda e: e["timestamp"])
    events.extend(user_events)

# -------------------------------------------------------------------
# Output
# -------------------------------------------------------------------

with open(OUTPUT_FILE, "w") as f:
    json.dump(events, f, indent=2)

print(f"\nGenerated {len(events)} events → {OUTPUT_FILE}")

# -------------------------------------------------------------------
# Revenue validation
# -------------------------------------------------------------------

control_revenue = sum(
    e["value"] for e in events
    if e["event_type"] == "successful_subscription"
    and e["metadata"]["variant"] == "control"
)

treatment_revenue = sum(
    e["value"] for e in events
    if e["event_type"] == "successful_subscription"
    and e["metadata"]["variant"] == "treatment"
)

print("\nRevenue validation:")
print(f"  Control:   ${control_revenue:,.0f} ({len(control_subscribers)} subs × ${CONTROL_PRICE})")
print(f"  Treatment: ${treatment_revenue:,.0f} ({len(treatment_subscribers)} subs × ${TREATMENT_PRICE})")
print(f"  Total:     ${control_revenue + treatment_revenue:,.0f}")
print(f"  Revenue change: {((treatment_revenue - control_revenue) / control_revenue * 100):.1f}%")
