
from datetime import datetime
from math import sqrt
from experiment import Experiment, ExperimentVariables, ExperimentDates
from assignment import AssignmentEngine
from events import EventStore, Event 
from analyzer import Analyzer, EnrichedEvent
from typing import Optional
from scipy.stats import norm

class MetricsCalculator:

    def __init__(self, analyzer: Analyzer):
        self.analyzer = analyzer
        self._cache = {}

    def clear_cache(self):
        self._cache = {}

    def _create_cache_key(self, event_type, user_id, variant, start_date, end_date, use_experiment_dates):    
        # Normalize event_type to list
        event_type = [event_type] if isinstance(event_type, str) else event_type
        
        # Convert lists to sorted tuples (or None)
        event_type_key = tuple(sorted(event_type)) if event_type else None
        user_id_key = tuple(sorted(user_id)) if user_id else None
        variant_key = tuple(sorted(variant)) if variant else None
        
        return (
            event_type_key,
            user_id_key,
            variant_key,
            start_date,
            end_date,
            use_experiment_dates
        )

    def _get_user_sets_by_variant(
        self,
        event_type: Optional[list[str]],
        user_id: Optional[list[str]] = None,
        variant: Optional[list[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        use_experiment_dates: bool = True
    ) -> dict[str, set[str]]:

        cache_key =  self._create_cache_key(event_type, user_id, variant, start_date, end_date, use_experiment_dates)

        if cache_key in self._cache:
            return self._cache[cache_key]

        events = self.analyzer.get_events(event_type=event_type, user_id=user_id, variant=variant, start_date=start_date, end_date=end_date, use_experiment_dates=use_experiment_dates)
    
        if variant is None:
            variants_to_check = sorted(set(self.analyzer.assignments.values()))
        else:
            variants_to_check = variant
        
        user_sets = {}
        for group in variants_to_check:
            user_sets[group] = {enriched_event.event.user_id for enriched_event in events if enriched_event.variant == group}
        
        self._cache[cache_key] = user_sets
        return user_sets

    def _calculate_conversion_stats(self, conversions: int, sample_size: int, confidence_level: float) -> dict:
        if sample_size == 0:
            return {
                "value": 0.0,
                "sample_size": 0,
                "conversions": 0,
                "std_error": float('nan'),
                "confidence_interval": (0.0, 0.0)
            }
        rate = conversions / sample_size
        std_error = sqrt(rate * (1 - rate)/ sample_size)
        z_score = norm.ppf(1 - (1 - confidence_level) / 2)
        ci_lower = max(0.0, rate - z_score * std_error)
        ci_upper = min(1.0, rate + z_score * std_error)
        return {
            "value": rate,
            "sample_size": sample_size,
            "conversions": conversions,
            "std_error": std_error,
            "confidence_interval": (ci_lower, ci_upper)
            }

    def _calculate_z_test(self, conversion_rates: dict, control_variant: str, treatment_variant: str, alternative_hyp: str) -> dict:
        control_conversions = conversion_rates[control_variant]["conversions"]
        control_sample = conversion_rates[control_variant]["sample_size"]
        treatment_conversions = conversion_rates[treatment_variant]["conversions"]
        treatment_sample = conversion_rates[treatment_variant]["sample_size"]

        if (control_sample == 0):
            return {"p_value": float('nan'), "z_stat": None, "valid_test": False, "reason": f"{control_variant} sample size is zero"}
        if (treatment_sample == 0):
            return {"p_value": float('nan'), "z_stat": None, "valid_test": False, "reason": f"{treatment_variant} sample size is zero"}

        control_p = control_conversions / control_sample
        treatment_p = treatment_conversions / treatment_sample

        if (control_conversions == 0 and treatment_conversions == 0):
            return {"p_value": float('nan'), "z_stat": None, "valid_test": False, "reason": "both groups have no conversions"}
        if ((control_sample * control_p < 1) or (control_sample * (1 - control_p) < 5)):
            return {"p_value": float('nan'), "z_stat": None, "valid_test": False, "reason": f"{control_variant} sample size is too small (less than 5)"}
        if ((treatment_sample * treatment_p < 1) or (treatment_sample * (1 - treatment_p) < 5)): 
            return {"p_value": float('nan'), "z_stat": None, "valid_test": False, "reason": f"{treatment_variant} sample size is too small (less than 5)"}

        p_pooled = (control_conversions + treatment_conversions) / (control_sample + treatment_sample)
        std_error = sqrt(p_pooled * (1 - p_pooled) * ((1 / control_sample )+ (1 / treatment_sample)))

        if (std_error == 0):
             return {"p_value": float('nan'), "z_stat": None, "valid_test": False, "reason": "both groups are identical"}

        z_stat = (treatment_p - control_p) / std_error

        if (alternative_hyp == "two-sided"):
            p_value = 2 * (1 - norm.cdf(abs(z_stat)))
        elif (alternative_hyp == "greater"):
            p_value = 1 - norm.cdf(z_stat)
        else: p_value = norm.cdf(z_stat)

        return {"p_value": float(p_value), "z_stat": float(z_stat),  "valid_test": True, "reason": None}
    
    def _calculate_ci_difference(self, conversion_rates: dict, control_variant: str, treatment_variant: str, confidence_level: float):
        control_conversions = conversion_rates[control_variant]["conversions"]
        control_sample = conversion_rates[control_variant]["sample_size"]
        treatment_conversions = conversion_rates[treatment_variant]["conversions"]
        treatment_sample = conversion_rates[treatment_variant]["sample_size"]

        if (control_sample == 0 or treatment_sample == 0):
            return (float('nan'), float('nan'))

        z_score = norm.ppf(1 - (1 - confidence_level) / 2)
        
        control_p = control_conversions / control_sample
        treatment_p = treatment_conversions / treatment_sample
        ci_diff = treatment_p - control_p
        std_error_diff = sqrt((control_p * (1 - control_p) / control_sample) + (treatment_p * (1 - treatment_p) / treatment_sample))
        ci_lower = float(ci_diff - (z_score * std_error_diff))
        ci_upper = float(ci_diff + (z_score * std_error_diff))
        return (ci_lower, ci_upper)

    def conversion_rate(
        self,
        event_type: str | list[str],
        user_id: Optional[list[str]] = None,
        variant: Optional[list[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        use_experiment_dates: bool = True,
        confidence_level: float = 0.95
    ) -> dict[str, dict]:

        if not (0 < confidence_level < 1):
            raise ValueError("confidence_level must be between 0 and 1")
        
        converters_by_variant = self._get_user_sets_by_variant(event_type=event_type, user_id=user_id, variant=variant, start_date=start_date, end_date=end_date, use_experiment_dates=use_experiment_dates)
        all_users_by_variant = self._get_user_sets_by_variant(event_type=None, user_id=user_id, variant=variant, start_date=start_date, end_date=end_date, use_experiment_dates=use_experiment_dates)

        conversion_rates = {}
        for group in converters_by_variant.keys():
            converters = converters_by_variant[group]
            all_users = all_users_by_variant[group]
            conversions = len(converters)
            sample_size = len(all_users)
            conversion_rates[group] = self._calculate_conversion_stats(conversions, sample_size, confidence_level)

        return conversion_rates

    def compare_conversion_rates(
        self,
        event_type: str | list[str],
        control_variant: str,
        treatment_variants: list[str],
        user_id: Optional[list[str]] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        use_experiment_dates: bool = True,
        confidence_level: float = 0.95,
        alternative: str = "two-sided"  
    ) -> dict[str, dict]:
       
        variants = [control_variant] + treatment_variants

        conversion_rates = self.conversion_rate(
            event_type=event_type,
            user_id=user_id,
            variant=variants, 
            start_date=start_date,
            end_date=end_date,
            use_experiment_dates=use_experiment_dates,
            confidence_level=confidence_level
        )

        if conversion_rates[control_variant]["sample_size"] == 0:
            raise ValueError(f"control variant '{control_variant}' has no data")

        if not treatment_variants:
            raise ValueError ("treatment variant(s) not found")

        for treatment in treatment_variants:
            if conversion_rates[treatment]["sample_size"] == 0:
                raise ValueError(f"treatment variant '{treatment}' has no data")

        alt_hyp = ["two-sided", "greater", "less"]
        if (alternative not in alt_hyp):
            raise ValueError("unsupported alternative hypothesis")

        if not (0 < confidence_level < 1):
            raise ValueError("confidence_level must be between 0 and 1")
        
        comparison_conversion_rates = {}
        num_comparisons = len(treatment_variants)
        alpha = 1 - confidence_level
        alpha_adjusted = alpha / num_comparisons
        for variant in treatment_variants:
            control_value = conversion_rates[control_variant]["value"]
            treatment_value = conversion_rates[variant]["value"]
            absolute_lift = treatment_value - control_value
            if control_value == 0:
                relative_lift = float('nan')
            else: 
                relative_lift = absolute_lift / control_value
            z_test = self._calculate_z_test(conversion_rates, control_variant, variant, alternative)
        
            comparison_conversion_rates[variant + "_vs_control"] = {
                "control_value": control_value,
                "treatment_value": treatment_value,
                "absolute_lift": absolute_lift,
                "relative_lift": relative_lift,
                "p_value": z_test["p_value"],
                "z_stat": z_test["z_stat"],
                "valid_test": z_test["valid_test"], 
                "reason": z_test["reason"],
                "alpha_threshold": alpha_adjusted,
                "statistically_significant": z_test["p_value"] < alpha_adjusted if z_test["valid_test"] else False,
                "confidence_interval": self._calculate_ci_difference(conversion_rates, control_variant, variant, confidence_level)
            }
        return comparison_conversion_rates




        

