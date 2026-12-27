"""
Benchmark Dataset Generator for MCDM Research.
Deterministically generates 175+ diverse, reproducible citizen scenarios
spanning 11 distinct demographic, financial, and statutory cohorts.
"""
from dataclasses import dataclass, field, asdict
import json
import csv
from pathlib import Path
import random
from typing import Dict, List, Optional, Tuple, Any

from src.dak_nivesh.mcdm_benchmark.dataset.reference_protocol import (
    ScenarioReferenceGroundTruth,
    ReferenceProtocolEvaluator,
    ConsensusLevel,
)


@dataclass
class BenchmarkScenario:
    """A fully specified, reproducible citizen scenario for MCDM benchmarking."""
    scenario_id: str
    cohort: str
    name: str
    age: int
    gender: str
    is_rural: bool
    has_girl_child_under_10: bool
    girl_child_age: Optional[int]
    primary_goal: str
    target_horizon: str
    required_liquidity: str
    investment_amount: float
    regular_income_needed: bool
    tax_saving_needed: bool
    direct_weights: Dict[str, float]
    reference_ground_truth: ScenarioReferenceGroundTruth
    description: str = ""


COHORTS = [
    ("YOUNG_ACCUMULATOR", 16),
    ("MIDDLE_AGED_BALANCED", 16),
    ("PRE_RETIREE", 16),
    ("SENIOR_REGULAR_INCOME", 16),
    ("PARENT_GIRL_CHILD", 16),
    ("PARENT_GENERAL_CHILD", 16),
    ("RURAL_CITIZEN", 16),
    ("LIQUIDITY_EMERGENCY", 16),
    ("TAX_SAVER_80C", 16),
    ("CONFLICTING_PRIORITIES", 17),
    ("BOUNDARY_EDGE_CASES", 16),
]


def generate_benchmark_scenarios(seed: int = 42) -> List[BenchmarkScenario]:
    """
    Generates exactly 175 reproducible scenarios across 11 cohorts using a fixed pseudo-random seed.
    """
    rng = random.Random(seed)
    scenarios: List[BenchmarkScenario] = []
    scen_idx = 1

    for cohort, count in COHORTS:
        for i in range(count):
            sid = f"BM_SCEN_{scen_idx:03d}"
            scen_idx += 1

            if cohort == "YOUNG_ACCUMULATOR":
                age = rng.randint(21, 29)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = False
                has_gc = False
                gc_age = None
                goal = "WEALTH_GROWTH"
                horizon = "LONG_TERM"
                liq = "LOW"
                amt = float(rng.choice([50000, 100000, 150000, 200000]))
                reg_inc = False
                tax = rng.choice([True, False])
                weights = {"RETURN": 0.50, "SAFETY": 0.10, "TAX_BENEFIT": 0.20, "LIQUIDITY": 0.10, "FLEXIBILITY": 0.05, "DURATION": 0.05, "PAYOUT": 0.00}
                desc = f"Young earner aged {age} saving for long-term growth."

            elif cohort == "MIDDLE_AGED_BALANCED":
                age = rng.randint(32, 48)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = rng.choice([True, False])
                has_gc = False
                gc_age = None
                goal = rng.choice(["WEALTH_GROWTH", "LIFE_INSURANCE"])
                horizon = rng.choice(["MEDIUM_TERM", "LONG_TERM"])
                liq = "MEDIUM"
                amt = float(rng.choice([100000, 250000, 500000]))
                reg_inc = False
                tax = True
                weights = {"RETURN": 0.35, "SAFETY": 0.20, "TAX_BENEFIT": 0.25, "LIQUIDITY": 0.10, "FLEXIBILITY": 0.05, "DURATION": 0.05, "PAYOUT": 0.00}
                desc = f"Mid-career citizen aged {age} balancing tax deductions and family savings."

            elif cohort == "PRE_RETIREE":
                age = rng.randint(50, 59)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = False
                has_gc = False
                gc_age = None
                goal = "RETIREMENT"
                horizon = rng.choice(["MEDIUM_TERM", "LONG_TERM"])
                liq = "LOW"
                amt = float(rng.choice([300000, 500000, 1000000]))
                reg_inc = False
                tax = True
                weights = {"RETURN": 0.30, "SAFETY": 0.35, "TAX_BENEFIT": 0.20, "LIQUIDITY": 0.05, "FLEXIBILITY": 0.05, "DURATION": 0.05, "PAYOUT": 0.00}
                desc = f"Pre-retiree aged {age} prioritizing capital preservation ahead of superannuation."

            elif cohort == "SENIOR_REGULAR_INCOME":
                age = rng.randint(60, 78)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = rng.choice([True, False])
                has_gc = False
                gc_age = None
                goal = "REGULAR_INCOME"
                horizon = rng.choice(["SHORT_TERM", "MEDIUM_TERM"])
                liq = "MEDIUM"
                amt = float(rng.choice([500000, 1000000, 1500000, 3000000]))
                reg_inc = True
                tax = False
                weights = {"PAYOUT": 0.45, "SAFETY": 0.30, "RETURN": 0.15, "LIQUIDITY": 0.05, "TAX_BENEFIT": 0.05, "DURATION": 0.00, "FLEXIBILITY": 0.00}
                desc = f"Senior citizen aged {age} seeking predictable quarterly income."

            elif cohort == "PARENT_GIRL_CHILD":
                age = rng.randint(28, 42)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = rng.choice([True, False])
                has_gc = True
                gc_age = rng.randint(1, 9)
                goal = "CHILD_EDUCATION"
                horizon = "LONG_TERM"
                liq = "LOW"
                amt = float(rng.choice([25000, 50000, 100000, 150000]))
                reg_inc = False
                tax = True
                weights = {"RETURN": 0.40, "GOAL_ALIGNMENT": 0.30, "TAX_BENEFIT": 0.20, "SAFETY": 0.10, "LIQUIDITY": 0.00, "FLEXIBILITY": 0.00, "PAYOUT": 0.00}
                desc = f"Parent aged {age} with girl child aged {gc_age} saving for higher education."

            elif cohort == "PARENT_GENERAL_CHILD":
                age = rng.randint(30, 45)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = False
                has_gc = False
                gc_age = None
                goal = "CHILD_EDUCATION"
                horizon = "LONG_TERM"
                liq = "LOW"
                amt = float(rng.choice([50000, 100000, 200000]))
                reg_inc = False
                tax = True
                weights = {"RETURN": 0.45, "GOAL_ALIGNMENT": 0.25, "TAX_BENEFIT": 0.20, "SAFETY": 0.10, "LIQUIDITY": 0.00, "FLEXIBILITY": 0.00, "PAYOUT": 0.00}
                desc = f"Parent aged {age} saving for son's college education."

            elif cohort == "RURAL_CITIZEN":
                age = rng.randint(22, 52)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = True
                has_gc = False
                gc_age = None
                goal = rng.choice(["LIFE_INSURANCE", "WEALTH_GROWTH"])
                horizon = "LONG_TERM"
                liq = "LOW"
                amt = float(rng.choice([20000, 50000, 100000]))
                reg_inc = False
                tax = False
                weights = {"SAFETY": 0.40, "RETURN": 0.35, "FLEXIBILITY": 0.15, "LIQUIDITY": 0.10, "TAX_BENEFIT": 0.00, "DURATION": 0.00, "PAYOUT": 0.00}
                desc = f"Rural resident aged {age} seeking postal life insurance coverage."

            elif cohort == "LIQUIDITY_EMERGENCY":
                age = rng.randint(24, 55)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = False
                has_gc = False
                gc_age = None
                goal = "EMERGENCY_SAVINGS"
                horizon = "SHORT_TERM"
                liq = "HIGH"
                amt = float(rng.choice([30000, 50000, 100000]))
                reg_inc = False
                tax = False
                weights = {"LIQUIDITY": 0.60, "SAFETY": 0.25, "RETURN": 0.15, "TAX_BENEFIT": 0.00, "DURATION": 0.00, "FLEXIBILITY": 0.00, "PAYOUT": 0.00}
                desc = f"Citizen aged {age} requiring immediate emergency fund access."

            elif cohort == "TAX_SAVER_80C":
                age = rng.randint(26, 50)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = False
                has_gc = False
                gc_age = None
                goal = "TAX_SAVING"
                horizon = "LONG_TERM"
                liq = "LOW"
                amt = 150000.0  # Max 80C threshold
                reg_inc = False
                tax = True
                weights = {"TAX_BENEFIT": 0.55, "RETURN": 0.30, "SAFETY": 0.15, "LIQUIDITY": 0.00, "FLEXIBILITY": 0.00, "DURATION": 0.00, "PAYOUT": 0.00}
                desc = f"Salaried taxpayer aged {age} maximizing Section 80C deduction."

            elif cohort == "CONFLICTING_PRIORITIES":
                age = rng.randint(28, 55)
                gender = rng.choice(["MALE", "FEMALE"])
                rural = rng.choice([True, False])
                has_gc = False
                gc_age = None
                goal = "WEALTH_GROWTH"
                horizon = "SHORT_TERM"  # Conflicting with wealth growth
                liq = "HIGH"            # Conflicting with high returns
                amt = float(rng.choice([100000, 200000]))
                reg_inc = False
                tax = True
                # Conflicting priorities: high return AND high liquidity AND high tax benefit
                weights = {"RETURN": 0.40, "LIQUIDITY": 0.35, "TAX_BENEFIT": 0.25, "SAFETY": 0.00, "DURATION": 0.00, "FLEXIBILITY": 0.00, "PAYOUT": 0.00}
                desc = f"Citizen aged {age} requesting simultaneous high liquidity, high returns, and tax exemption."

            elif cohort == "BOUNDARY_EDGE_CASES":
                # Boundary conditions: age 18, 59, 60, girl child 9 vs 11, amount limits
                edge_type = i % 5
                if edge_type == 0:
                    age = 59  # Exactly 1 year below SCSS eligibility
                    goal = "REGULAR_INCOME"
                    reg_inc = True
                    has_gc = False
                    gc_age = None
                    desc = "Age 59 citizen seeking regular income (ineligible for SCSS by 1 year)."
                elif edge_type == 1:
                    age = 60  # Exactly at SCSS threshold
                    goal = "REGULAR_INCOME"
                    reg_inc = True
                    has_gc = False
                    gc_age = None
                    desc = "Age 60 citizen at the exact boundary of SCSS statutory eligibility."
                elif edge_type == 2:
                    age = 35
                    has_gc = True
                    gc_age = 10  # Exact boundary age for SSA
                    goal = "CHILD_EDUCATION"
                    reg_inc = False
                    desc = "Parent with girl child at exactly age 10 (statutory limit for SSA opening)."
                elif edge_type == 3:
                    age = 36
                    has_gc = True
                    gc_age = 11  # Exceeded SSA limit
                    goal = "CHILD_EDUCATION"
                    reg_inc = False
                    desc = "Parent with girl child aged 11 (exceeds SSA 10-year statutory boundary)."
                else:
                    age = 18  # Exactly major age
                    has_gc = False
                    gc_age = None
                    goal = "WEALTH_GROWTH"
                    reg_inc = False
                    desc = "Age 18 young adult entering sovereign financial markets."

                gender = "FEMALE" if i % 2 == 0 else "MALE"
                rural = False
                horizon = "LONG_TERM"
                liq = "LOW"
                amt = 150000.0
                tax = True
                weights = {"RETURN": 0.35, "SAFETY": 0.35, "TAX_BENEFIT": 0.30, "LIQUIDITY": 0.00, "FLEXIBILITY": 0.00, "DURATION": 0.00, "PAYOUT": 0.00}

            # Evaluate independent reference ground truth
            ref_truth = ReferenceProtocolEvaluator.evaluate_scenario_reference(
                scenario_id=sid,
                age=age,
                primary_goal=goal,
                target_horizon=horizon,
                required_liquidity=liq,
                is_rural=rural,
                has_girl_child_under_10=(has_gc and (gc_age is not None and gc_age <= 10)),
                investment_amount=amt,
                tax_saving_needed=tax,
                regular_income_needed=reg_inc,
            )

            # Normalize weights to sum exactly to 1.0
            tot_w = sum(weights.values())
            norm_w = {k: round(v / tot_w, 4) for k, v in weights.items() if v > 0.0}

            scenarios.append(
                BenchmarkScenario(
                    scenario_id=sid,
                    cohort=cohort,
                    name=f"{cohort} #{i+1} ({sid})",
                    age=age,
                    gender=gender,
                    is_rural=rural,
                    has_girl_child_under_10=(has_gc and (gc_age is not None and gc_age <= 10)),
                    girl_child_age=gc_age,
                    primary_goal=goal,
                    target_horizon=horizon,
                    required_liquidity=liq,
                    investment_amount=amt,
                    regular_income_needed=reg_inc,
                    tax_saving_needed=tax,
                    direct_weights=norm_w,
                    reference_ground_truth=ref_truth,
                    description=desc,
                )
            )

    return scenarios


def export_benchmark_scenarios(
    scenarios: List[BenchmarkScenario],
    output_dir: Path,
) -> Tuple[Path, Path]:
    """Exports scenarios to both JSON and CSV files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "benchmark_175_scenarios.json"
    csv_path = output_dir / "benchmark_175_scenarios.csv"

    # Export JSON
    data = []
    for s in scenarios:
        row = asdict(s)
        # Convert enum
        row["reference_ground_truth"]["consensus_level"] = s.reference_ground_truth.consensus_level.value
        data.append(row)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # Export CSV
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "scenario_id", "cohort", "name", "age", "gender", "is_rural",
            "has_girl_child_under_10", "girl_child_age", "primary_goal",
            "target_horizon", "required_liquidity", "investment_amount",
            "regular_income_needed", "tax_saving_needed", "primary_reference_top1",
            "acceptable_top1_alternatives", "reference_top3_set", "consensus_level", "confidence_score"
        ])
        for s in scenarios:
            writer.writerow([
                s.scenario_id,
                s.cohort,
                s.name,
                s.age,
                s.gender,
                s.is_rural,
                s.has_girl_child_under_10,
                s.girl_child_age or "",
                s.primary_goal,
                s.target_horizon,
                s.required_liquidity,
                s.investment_amount,
                s.regular_income_needed,
                s.tax_saving_needed,
                s.reference_ground_truth.primary_reference_top1,
                ";".join(s.reference_ground_truth.acceptable_top1_alternatives),
                ";".join(s.reference_ground_truth.reference_top3_set),
                s.reference_ground_truth.consensus_level.value,
                s.reference_ground_truth.confidence_score,
            ])

    return json_path, csv_path
