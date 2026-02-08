"""
Scenario 1: E-Commerce Checkout Button Experiment
-------------------------------------------------

Generates realistic A/B test event data for a checkout button color experiment.

KEY CHANGE:
- Uses AssignmentEngine for deterministic variant assignment
- Adds exposure events for all assigned users
- Purchase conversion calculated PER VARIANT from add_to_cart EVENTS

Funnel:
exposure → page_view → add_to_cart → (optional checkout_click) → purchase
"""

import json
import random
from datetime import datetime, timedelta
from collections import defaultdict

# Assignment framework imports
from assignment import AssignmentEngine
from experiment import Experiment, ExperimentVariables, ExperimentDates

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

random.seed(42)

EXPERIMENT_ID = "E-Commerce checkout button"
OUTPUT_FILE = "scenario1_ecommerce_checkout.json"

START_DATE = datetime(2026, 1, 1)
END_DATE = datetime(2026, 1, 31, 23, 59, 59)

TOTAL_USERS = 5_000

TARGET_PAGE_VIEWS = 40_000
TARGET_ADD_TO_CART_EVENTS = 15_000
TARGET_CHECKOUT_CLICKS = 8_000

VISITOR_RATE = 0.85  # 85% of assigned users visit the site

CONTROL_CONVERSION_RATE = 0.03
TREATMENT_CONVERSION_RATE = 0.045

# -------------------------------------------------------------------
# Experiment + Assignment Engine
# -------------------------------------------------------------------

experiment = Experiment(
    name=EXPERIMENT_ID,
    variables=ExperimentVariables(
        test="Checkout button color",
        target="Purchase conversion"
    ),
    dates=ExperimentDates(start=START_DATE, end=END_DATE),
    design="Randomized Control Trial",
    hypothesis="Changing checkout button color to green increases purchases",
    null_hypothesis="Checkout button color has no effect on purchases"
)

all_users = [f"user_{i:04d}" for i in range(1, TOTAL_USERS + 1)]

engine = AssignmentEngine(experiment, {"control": 0.5, "treatment": 0.5})
user_variant = engine.assign(all_users)

control_users = [u for u in all_users if user_variant[u] == "control"]
treatment_users = [u for u in all_users if user_variant[u] == "treatment"]

print("Assignment Engine Results:")
print(f"  Control users:   {len(control_users)}")
print(f"  Treatment users: {len(treatment_users)}")

# -------------------------------------------------------------------
# Visitor selection
# -------------------------------------------------------------------

control_visitors = set(
    random.sample(control_users, int(len(control_users) * VISITOR_RATE))
)

treatment_visitors = set(
    random.sample(treatment_users, int(len(treatment_users) * VISITOR_RATE))
)

active_users = control_visitors | treatment_visitors

print(f"\nVisitor Selection:")
print(f"  Active users: {len(active_users)} ({len(active_users)/TOTAL_USERS*100:.1f}%)")

# -------------------------------------------------------------------
# Timestamp helpers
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
# Event containers
# -------------------------------------------------------------------

user_events = defaultdict(list)
add_to_cart_events = []

# -------------------------------------------------------------------
# 0. Exposure Events (ALL USERS)
# -------------------------------------------------------------------

for user_id in all_users:
    exposure_time = START_DATE + timedelta(
        hours=random.randint(0, 2),
        minutes=random.randint(0, 59),
        seconds=random.randint(0, 59)
    )
    
    user_events[user_id].append({
        "user_id": user_id,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "exposure",
        "timestamp": iso(exposure_time),
        "value": None,
        "metadata": {"variant": user_variant[user_id]}
    })

# -------------------------------------------------------------------
# 1. Page Views (~40k)
# -------------------------------------------------------------------

for _ in range(TARGET_PAGE_VIEWS):
    user = random.choice(list(active_users))
    
    # Page views can happen any time during the experiment
    ts = random_timestamp()

    user_events[user].append({
        "user_id": user,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "page_view",
        "timestamp": iso(ts),
        "value": None,
        "metadata": {"variant": user_variant[user]}
    })

# -------------------------------------------------------------------
# 2. Add to Cart (~15k EVENTS)
# -------------------------------------------------------------------

eligible_users = [
    u for u in user_events
    if any(e["event_type"] == "page_view" for e in user_events[u])
]

for _ in range(TARGET_ADD_TO_CART_EVENTS):
    user = random.choice(eligible_users)

    last_page_view_time = max(
        datetime.fromisoformat(e["timestamp"])
        for e in user_events[user]
        if e["event_type"] == "page_view"
    )

    ts = last_page_view_time + timedelta(minutes=random.randint(1, 30))

    event = {
        "user_id": user,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "add_to_cart",
        "timestamp": iso(ts),
        "value": None,
        "metadata": {"variant": user_variant[user]}
    }

    user_events[user].append(event)
    add_to_cart_events.append(event)

# -------------------------------------------------------------------
# 3. Checkout Clicks (~8k, optional)
# -------------------------------------------------------------------

checkout_samples = random.sample(
    add_to_cart_events,
    min(TARGET_CHECKOUT_CLICKS, len(add_to_cart_events))
)

for cart_event in checkout_samples:
    user = cart_event["user_id"]
    cart_time = datetime.fromisoformat(cart_event["timestamp"])

    ts = cart_time + timedelta(minutes=random.randint(1, 10))

    user_events[user].append({
        "user_id": user,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "checkout_click",
        "timestamp": iso(ts),
        "value": None,
        "metadata": {"variant": user_variant[user]}
    })

# -------------------------------------------------------------------
# 4. Purchases (PER-VARIANT conversion)
# -------------------------------------------------------------------

control_cart_events = [
    e for e in add_to_cart_events if user_variant[e["user_id"]] == "control"
]

treatment_cart_events = [
    e for e in add_to_cart_events if user_variant[e["user_id"]] == "treatment"
]

control_target = int(len(control_cart_events) * CONTROL_CONVERSION_RATE)
treatment_target = int(len(treatment_cart_events) * TREATMENT_CONVERSION_RATE)

control_purchases = random.sample(control_cart_events, control_target)
treatment_purchases = random.sample(treatment_cart_events, treatment_target)

print(f"\nPurchase Selection:")
print(f"  Control:   {control_target} purchases")
print(f"  Treatment: {treatment_target} purchases")

for cart_event in control_purchases + treatment_purchases:
    user = cart_event["user_id"]
    cart_time = datetime.fromisoformat(cart_event["timestamp"])

    ts = cart_time + timedelta(minutes=random.randint(5, 90))

    user_events[user].append({
        "user_id": user,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "purchase",
        "timestamp": iso(ts),
        "value": None,
        "metadata": {"variant": user_variant[user]}
    })

# -------------------------------------------------------------------
# Final assembly (chronological per user)
# -------------------------------------------------------------------

events = []

for user, evts in user_events.items():
    evts.sort(key=lambda e: e["timestamp"])
    events.extend(evts)

# -------------------------------------------------------------------
# Output
# -------------------------------------------------------------------

with open(OUTPUT_FILE, "w") as f:
    json.dump(events, f, indent=2)

print(f"\nGenerated {len(events)} events → {OUTPUT_FILE}")