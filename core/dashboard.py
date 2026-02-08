# dashboard.py
# --------------------------------------------------
# Streamlit dashboard shell for A/B testing framework
# --------------------------------------------------

import streamlit as st

from scenario_configs import SCENARIOS
from events import EventStore
from assignment import AssignmentEngine
from analyzer import Analyzer
from metrics import MetricsCalculator
import pandas as pd
import plotly.express as px
from collections import Counter


# --------------------------------------------------
# Page configuration
# --------------------------------------------------
st.set_page_config(
    page_title="A/B Testing Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# Session state initialization
# --------------------------------------------------
if "selected_scenario" not in st.session_state:
    st.session_state.selected_scenario = None

if "experiment" not in st.session_state:
    st.session_state.experiment = None

if "event_store" not in st.session_state:
    st.session_state.event_store = None

if "assignment_engine" not in st.session_state:
    st.session_state.assignment_engine = None

if "analyzer" not in st.session_state:
    st.session_state.analyzer = None

if "calculator" not in st.session_state:
    st.session_state.calculator = None

if "data_loaded" not in st.session_state:
    st.session_state.data_loaded = False


# --------------------------------------------------
# Scenario loading logic
# --------------------------------------------------
def load_scenario() -> None:
    """
    Loads the selected scenario and initializes all core objects.
    Results are stored in Streamlit session state.
    """
    try:
        scenario_key = st.session_state.selected_scenario
        if scenario_key is None:
            raise ValueError("No scenario selected.")

        # Retrieve scenario configuration
        config = SCENARIOS[scenario_key]

        # Load events
        event_store = EventStore()
        event_store.load_from_file(config["json_file"])

        # Create experiment
        experiment = config["experiment"]

        # Create assignment engine
        assignment_engine = AssignmentEngine(
            experiment=experiment,
            variant_weights=config.get("variant_weights"),
        )

        # Create analyzer
        analyzer = Analyzer(
            experiment=experiment,
            assignment_engine=assignment_engine,
            event_store=event_store,
        )

        # Create metrics calculator
        calculator = MetricsCalculator(analyzer)
        calculator.clear_cache()

        # Persist to session state
        st.session_state.experiment = experiment
        st.session_state.event_store = event_store
        st.session_state.assignment_engine = assignment_engine
        st.session_state.analyzer = analyzer
        st.session_state.calculator = calculator
        st.session_state.data_loaded = True

    except Exception as e:
        st.session_state.data_loaded = False
        st.error(f"Failed to load scenario: {e}")


# --------------------------------------------------
# Sidebar
# --------------------------------------------------
with st.sidebar:
    st.title("A/B Test Dashboard")

    st.selectbox(
        label="Select Scenario",
        options=list(SCENARIOS.keys()),
        key="selected_scenario",
    )

    if st.button("Load Scenario"):
        load_scenario()

    # Experiment summary (only shown after successful load)
    if st.session_state.data_loaded and st.session_state.analyzer:
        analyzer = st.session_state.analyzer
        experiment = st.session_state.experiment

        st.divider()
        st.subheader("Experiment Info")

        st.info(
            f"""
            **Name:** {experiment.name}  
            **Date Range:** {experiment.dates.start.strftime('%b %d, %Y')} → {experiment.dates.end.strftime('%b %d, %Y')}  
            **Variants:** {len(st.session_state.assignment_engine.variant_weights)}  
            **Total Sample Size:** {len(analyzer.population):,}
            """
        )


# --------------------------------------------------
# Main content area
# --------------------------------------------------
st.title("A/B Testing Dashboard")

if not st.session_state.data_loaded:
    st.title("A/B Testing Dashboard")
    st.warning("Please select and load a scenario from the sidebar.")
else:
    st.title(f"{st.session_state.experiment.name}")  # Dynamic title
    tab_overview, tab_metrics, tab_events = st.tabs([
    "Experiment Overview", 
    "Metrics & Analysis", 
    "Event Explorer"
    ])

    with tab_overview:

        # ----------------------------
        # TAB 1 — Experiment Overview
        # ----------------------------
        experiment = st.session_state.experiment
        assignment_engine = st.session_state.assignment_engine
        analyzer = st.session_state.analyzer
        
        # ============
        # Experiment Details
        # ============
        st.subheader("Experiment Details")
        col1, col2 = st.columns(2)
        
        with col1:
            st.info(
                f"""
                **Hypothesis**  
                {experiment.hypothesis}
                
                **Null Hypothesis**  
                {experiment.null_hypothesis}
                
                **Design Type**  
                {experiment.design}
                """
            )
        
        with col2:
            st.info(
                f"""
                **Date Range**  
                {experiment.dates.start.strftime("%b %d, %Y")} → {experiment.dates.end.strftime("%b %d, %Y")}
                
                **Test Variable**  
                {experiment.variables.test}
                
                **Target Metric**  
                {experiment.variables.target}
                """
            )
        
        if experiment.notes:
            st.markdown("**Notes**")
            st.markdown(experiment.notes)
        
        # ============
        # Variant Configuration
        # ============
        st.subheader("Variant Configuration")
        
        variant_weights_df = pd.DataFrame(
            [
                {
                    "Variant": variant,
                    "Weight": f"{weight * 100:.1f}%"
                }
                for variant, weight in assignment_engine.variant_weights.items()
            ]
        )
        
        st.table(variant_weights_df)
        
        # ============
        # Sample Size by Variant
        # ============
        st.subheader("Sample Size by Variant")
        
        # Count users per variant from assignments (FIXED)
        variant_counts = Counter(analyzer.assignments.values())
        total_users = len(analyzer.population)
        
        sample_size_df = pd.DataFrame(
            [
                {
                    "Variant": variant,
                    "Users Assigned": count,
                    "Percentage of Total": f"{(count / total_users) * 100:.1f}%"
                }
                for variant, count in variant_counts.items()
            ]
        )
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.dataframe(sample_size_df, use_container_width=True)
        
        with col2:
            chart_df = pd.DataFrame(
                {
                    "Variant": list(variant_counts.keys()),
                    "Users Assigned": list(variant_counts.values()),
                }
            )
            fig = px.bar(
                chart_df,
                x="Variant",
                y="Users Assigned",
                title="User Distribution by Variant",
                text="Users Assigned"
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        # ============
        # Guardrail Metrics
        # ============
        if experiment.guardrail_metrics:
            st.warning(
                f"**Guardrail Metrics Monitored:** {', '.join(experiment.guardrail_metrics)}"
            )

    with tab_metrics:
        # ----------------------------
        # AI-GENERATED INSIGHTS
        # ----------------------------
        st.subheader("🤖 AI-Generated Insights")
        
        # Import insights module
        from insights import extract_experiment_data, generate_insights
        
        # Extract data
        config = SCENARIOS[st.session_state.selected_scenario]
        experiment_data = extract_experiment_data(
            st.session_state.experiment,
            st.session_state.calculator,
            st.session_state.assignment_engine,
            config
        )
        
        # Generate insights with loading indicator
        with st.spinner("Generating AI insights..."):
            insights_text = generate_insights(experiment_data)
        
        # Display insights
        st.markdown(insights_text)
        
        st.divider()

        # ----------------------------
        # TAB 2 — Metrics & Analysis
        # ----------------------------

        experiment = st.session_state.experiment
        calculator = st.session_state.calculator
        assignment_engine = st.session_state.assignment_engine

        # ============
        # Scenario config
        # ============
        try:
            scenario_key = st.session_state.selected_scenario
            config = SCENARIOS[scenario_key]
            target_event_type = config["target_event_type"]
        except Exception as e:
            st.error(f"Failed to load scenario configuration: {e}")
            st.stop()

        # ============
        # Auto-detect variants
        # ============
        variants = list(assignment_engine.variant_weights.keys())

        control_variant = "control" if "control" in variants else variants[0]
        treatment_variants = [v for v in variants if v != control_variant]

        # ============
        # Conversion Rates by Variant
        # ============
        st.subheader("Conversion Rates by Variant")
        st.divider()

        try:
            conversion_results = calculator.conversion_rate(
                event_type=target_event_type
            )

            conversion_rows = []
            for variant, metrics in conversion_results.items():
                ci_lower, ci_upper = metrics["confidence_interval"]

                conversion_rows.append(
                    {
                        "Variant": variant,
                        "Conversion Rate": f"{metrics['value'] * 100:.2f}%",
                        "Sample Size": f"{metrics['sample_size']:,}",
                        "Conversions": metrics["conversions"],
                        "95% CI": f"[{ci_lower * 100:.2f}%, {ci_upper * 100:.2f}%]",
                    }
                )

            conversion_df = pd.DataFrame(conversion_rows)
            st.dataframe(conversion_df, use_container_width=True)

        except Exception as e:
            st.error(f"Error calculating conversion rates: {e}")
            st.stop()

        # ============
        # Statistical Comparison
        # ============
        st.subheader("Statistical Comparison")
        st.divider()

        try:
            comparison_results = calculator.compare_conversion_rates(
                event_type=target_event_type,
                control_variant=control_variant,
                treatment_variants=treatment_variants,
            )

            comparison_rows = []

            for comparison_name, metrics in comparison_results.items():
                comparison_rows.append(
                    {
                        "Comparison": comparison_name,
                        "Absolute Lift": f"{metrics['absolute_lift'] * 100:.2f} pp",
                        "Relative Lift": f"{metrics['relative_lift'] * 100:.2f}%",
                        "P-value": f"{metrics['p_value']:.4f}",
                        "Significant?": "Yes" if metrics["statistically_significant"] else "No",
                    }
                )

                if not metrics["valid_test"]:
                    st.warning(
                        f"⚠️ {comparison_name}: {metrics['reason']}"
                    )

            comparison_df = pd.DataFrame(comparison_rows)
            st.dataframe(comparison_df, use_container_width=True)

        except Exception as e:
            st.error(f"Error performing statistical comparison: {e}")
            st.stop()

        # ============
        # Visualization
        # ============
        st.subheader("Conversion Rate Visualization")
        st.divider()

        try:
            chart_df = []
            for variant, metrics in conversion_results.items():
                ci_lower, ci_upper = metrics["confidence_interval"]

                chart_df.append(
                    {
                        "Variant": variant,
                        "Conversion Rate": metrics["value"] * 100,
                        "CI Lower": ci_lower * 100,
                        "CI Upper": ci_upper * 100,
                    }
                )

            chart_df = pd.DataFrame(chart_df)

            fig = px.bar(
                chart_df,
                x="Variant",
                y="Conversion Rate",
                error_y=chart_df["CI Upper"] - chart_df["Conversion Rate"],
                error_y_minus=chart_df["Conversion Rate"] - chart_df["CI Lower"],
                labels={"Conversion Rate": "Conversion Rate (%)"},
                title="Conversion Rate by Variant (95% CI)",
            )

            fig.update_layout(yaxis_range=[0, max(chart_df["CI Upper"]) * 1.2])
            st.plotly_chart(fig, use_container_width=True)

        except Exception as e:
            st.error(f"Error rendering visualization: {e}")

        # ============
        # Guardrail Metrics (Conditional)
        # ============
        if "guardrail_event_type" in config:
            st.subheader("Guardrail Metrics")
            st.divider()

            guardrail_event_type = config["guardrail_event_type"]

            try:
                # Aggregate revenue by variant
                revenue_by_variant = {}

                for enriched_event in calculator.analyzer.enriched_events:
                    if (enriched_event.event.event_type == guardrail_event_type and 
                        enriched_event.event.value is not None):
                        revenue_by_variant.setdefault(enriched_event.variant, 0.0)
                        revenue_by_variant[enriched_event.variant] += enriched_event.event.value

                revenue_df = pd.DataFrame(
                    [
                        {
                            "Variant": variant,
                            "Revenue": f"${revenue:,.2f}",
                        }
                        for variant, revenue in revenue_by_variant.items()
                    ]
                )

                st.dataframe(revenue_df, use_container_width=True)

                control_revenue = revenue_by_variant.get(control_variant, 0.0)

                for variant in treatment_variants:
                    treatment_revenue = revenue_by_variant.get(variant, 0.0)

                    if control_revenue > 0:
                        pct_change = (treatment_revenue - control_revenue) / control_revenue

                        if pct_change < 0:
                            st.error(
                                f"💰 Revenue decreased for {variant}: {pct_change * 100:.2f}%"
                            )
                        else:
                            st.success(
                                f"💰 Revenue increased for {variant}: {pct_change * 100:.2f}%"
                            )

            except Exception as e:
                st.error(f"Error calculating guardrail metrics: {e}")


    with tab_events:
        # ----------------------------
        # TAB 3 — Event Explorer
        # ----------------------------
        
        st.subheader("Event Explorer")
        st.markdown("Explore raw event data with filters")
        
        analyzer = st.session_state.analyzer
        experiment = st.session_state.experiment
        assignment_engine = st.session_state.assignment_engine
        
        # ============
        # Filters
        # ============
        st.subheader("Filters")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Variant filter
            all_variants = list(assignment_engine.variant_weights.keys())
            selected_variants = st.multiselect(
                "Variants",
                options=all_variants,
                default=all_variants
            )
        
        with col2:
            # Event type filter
            all_event_types = sorted(list(set(
                event.event.event_type 
                for event in analyzer.enriched_events
            )))
            selected_event_types = st.multiselect(
                "Event Types",
                options=all_event_types,
                default=all_event_types
            )
        
        with col3:
            # Date range filter
            use_experiment_dates = st.checkbox(
                "Use experiment dates",
                value=True
            )
            
            if not use_experiment_dates:
                start_date = st.date_input(
                    "Start Date",
                    value=experiment.dates.start.date()
                )
                end_date = st.date_input(
                    "End Date",
                    value=experiment.dates.end.date()
                )
            else:
                start_date = experiment.dates.start.date()
                end_date = experiment.dates.end.date()
        
        # ============
        # Get Filtered Events
        # ============
        from datetime import datetime as dt
        
        filtered_events = analyzer.get_events(
            variant=selected_variants if selected_variants else None,
            event_type=selected_event_types if selected_event_types else None,
            start_date=dt.combine(start_date, dt.min.time()) if not use_experiment_dates else None,
            end_date=dt.combine(end_date, dt.max.time()) if not use_experiment_dates else None,
            use_experiment_dates=use_experiment_dates
        )
        
        # ============
        # Event Count
        # ============
        st.metric("Filtered Events", f"{len(filtered_events):,}")
        
        # ============
        # Event Table
        # ============
        st.subheader("Event Data")
        
        if filtered_events:
            # Convert to DataFrame
            event_data = []
            for enriched_event in filtered_events:
                event_data.append({
                    "Timestamp": enriched_event.event.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "User ID": enriched_event.event.user_id,
                    "Variant": enriched_event.variant,
                    "Event Type": enriched_event.event.event_type,
                    "Value": enriched_event.event.value if enriched_event.event.value else "-"
                })
            
            events_df = pd.DataFrame(event_data)
            
            # Display with pagination
            st.dataframe(
                events_df,
                use_container_width=True,
                height=400
            )
            
            # Download button
            csv = events_df.to_csv(index=False)
            st.download_button(
                label="Download as CSV",
                data=csv,
                file_name=f"{experiment.name.replace(' ', '_')}_events.csv",
                mime="text/csv"
            )
        else:
            st.info("No events match the selected filters.")
        
        # ============
        # Event Timeline (Optional Visualization)
        # ============
        if filtered_events and len(filtered_events) > 0:
            st.subheader("Event Timeline")
            
            # Count events by date and variant
            timeline_data = []
            for enriched_event in filtered_events:
                timeline_data.append({
                    "Date": enriched_event.event.timestamp.date(),
                    "Variant": enriched_event.variant,
                    "Event Type": enriched_event.event.event_type
                })
            
            timeline_df = pd.DataFrame(timeline_data)
            
            # Aggregate by date and variant
            timeline_agg = timeline_df.groupby(['Date', 'Variant']).size().reset_index(name='Count')
            
            # Create line chart
            fig = px.line(
                timeline_agg,
                x='Date',
                y='Count',
                color='Variant',
                title='Events Over Time by Variant',
                labels={'Count': 'Number of Events', 'Date': 'Date'}
            )
            
            st.plotly_chart(fig, use_container_width=True)
