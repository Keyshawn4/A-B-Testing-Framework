"""
Scenario 2: Email Subject Line Experiment
----------------------------------------

Generates realistic A/B test event data for a one-time email subject line experiment.

KEY CHANGE:
- Uses AssignmentEngine for deterministic variant assignment
- Adds exposure events for all assigned users
- Matches framework logic used in Scenarios 1 and 3

EVENT TYPES:
- exposure (all users)
- email_open
- click_through
- unsubscribe

All users receive the email on Jan 1, 2026 at 9:00 AM (implicit context).
"""

import json
import random
from datetime import datetime, timedelta
from collections import defaultdict

# Framework imports
from assignment import AssignmentEngine
from experiment import Experiment, ExperimentVariables, ExperimentDates

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

random.seed(42)

EXPERIMENT_ID = "Email subject line"
OUTPUT_FILE = "scenario2_email_subject.json"

EMAIL_SEND_TIME = datetime(2026, 1, 1, 9, 0, 0)

START_DATE = datetime(2026, 1, 1)
OPEN_END_DATE = datetime(2026, 1, 7)
UNSUB_END_DATE = datetime(2026, 1, 31, 23, 59, 59)

TOTAL_USERS = 10_000

VARIANT_WEIGHTS = {
    "control": 0.40,
    "treatment_a": 0.30,
    "treatment_b": 0.30
}

OPEN_RATES = {
    "control": 0.30,
    "treatment_a": 0.29,
    "treatment_b": 0.31
}

CLICK_RATE_GIVEN_OPEN = 0.10
UNSUBSCRIBE_RATE = 0.005  # 0.5%

# -------------------------------------------------------------------
# Experiment & Assignment Engine
# -------------------------------------------------------------------

experiment = Experiment(
    name=EXPERIMENT_ID,
    variables=ExperimentVariables(
        test="Email subject line",
        target="Email engagement"
    ),
    dates=ExperimentDates(start=START_DATE, end=UNSUB_END_DATE),
    design="Randomized Control Trial",
    hypothesis="Improved subject lines increase open and click rates",
    null_hypothesis="Subject line has no effect on engagement"
)

all_users = [f"user_{i:05d}" for i in range(1, TOTAL_USERS + 1)]

engine = AssignmentEngine(experiment, VARIANT_WEIGHTS)
user_variant = engine.assign(all_users)

# Group users by variant
users_by_variant = defaultdict(list)
for user_id, variant in user_variant.items():
    users_by_variant[variant].append(user_id)

print("Assignment Engine Results:")
for v, users in users_by_variant.items():
    print(f"  {v}: {len(users)} users")

# -------------------------------------------------------------------
# Time helpers
# -------------------------------------------------------------------

def iso(ts: datetime) -> str:
    return ts.isoformat()


def random_datetime(start: datetime, end: datetime) -> datetime:
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))


def generate_open_time() -> datetime:
    """
    70% of opens within first 48 hours.
    Bias toward peak hours: 9–12, 18–21.
    """
    if random.random() < 0.7:
        base = EMAIL_SEND_TIME + timedelta(seconds=random.randint(0, 48 * 3600))
    else:
        base = random_datetime(EMAIL_SEND_TIME, OPEN_END_DATE)

    peak_hours = list(range(9, 12)) + list(range(18, 21))
    return base.replace(
        hour=random.choice(peak_hours),
        minute=random.randint(0, 59),
        second=random.randint(0, 59)
    )


def generate_click_time(open_time: datetime) -> datetime:
    return open_time + timedelta(
        seconds=random.randint(5 * 60, 2 * 60 * 60)
    )

# -------------------------------------------------------------------
# Event generation
# -------------------------------------------------------------------

events_by_user = defaultdict(list)

# -------------------------
# EXPOSURE EVENTS (ALL USERS)
# -------------------------

for user_id in all_users:
    variant = user_variant[user_id]
    
    # Exposure happens at email send time (with slight variation for realism)
    exposure_time = EMAIL_SEND_TIME + timedelta(
        seconds=random.randint(0, 300)  # Within 5 minutes of send
    )
    
    events_by_user[user_id].append({
        "user_id": user_id,
        "experiment_id": EXPERIMENT_ID,
        "event_type": "exposure",
        "timestamp": iso(exposure_time),
        "value": None,
        "metadata": {"variant": variant}
    })

# -------------------------
# EMAIL OPENS & CLICKS
# -------------------------

for variant, users in users_by_variant.items():
    open_target = int(len(users) * OPEN_RATES[variant])
    open_users = set(random.sample(users, open_target))

    click_target = int(open_target * CLICK_RATE_GIVEN_OPEN)
    click_users = set(random.sample(list(open_users), click_target))

    print(f"\n{variant} engagement:")
    print(f"  Opens: {len(open_users)}")
    print(f"  Clicks: {len(click_users)}")

    for user_id in open_users:
        open_time = generate_open_time()

        events_by_user[user_id].append({
            "user_id": user_id,
            "experiment_id": EXPERIMENT_ID,
            "event_type": "email_open",
            "timestamp": iso(open_time),
            "value": None,
            "metadata": {"variant": variant}
        })

        if user_id in click_users:
            click_time = generate_click_time(open_time)

            events_by_user[user_id].append({
                "user_id": user_id,
                "experiment_id": EXPERIMENT_ID,
                "event_type": "click_through",
                "timestamp": iso(click_time),
                "value": None,
                "metadata": {"variant": variant}
            })

# -------------------------
# UNSUBSCRIBES (independent)
# -------------------------

for variant, users in users_by_variant.items():
    unsub_target = int(len(users) * UNSUBSCRIBE_RATE)
    unsub_users = random.sample(users, unsub_target)

    for user_id in unsub_users:
        unsub_time = random_datetime(EMAIL_SEND_TIME, UNSUB_END_DATE)

        events_by_user[user_id].append({
            "user_id": user_id,
            "experiment_id": EXPERIMENT_ID,
            "event_type": "unsubscribe",
            "timestamp": iso(unsub_time),
            "value": None,
            "metadata": {"variant": variant}
        })

# -------------------------------------------------------------------
# Finalize output (chronological per user)
# -------------------------------------------------------------------

final_events = []

for user_id, user_events in events_by_user.items():
    user_events.sort(key=lambda e: e["timestamp"])
    final_events.extend(user_events)

with open(OUTPUT_FILE, "w") as f:
    json.dump(final_events, f, indent=2)

print(f"\nGenerated {len(final_events)} events → {OUTPUT_FILE}")
