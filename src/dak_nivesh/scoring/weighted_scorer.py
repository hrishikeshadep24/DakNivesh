"""
Dak Nivesh Transparent Weighted Scorer.
Calculates final scheme scores via linear additive utility:
FinalScore(j) = sum(w_i * S_ij)
Extracts explainable positive drivers and trade-off disclosures.
"""
from typing import Dict, List, Optional, Any
from schemas.pydantic.source_models import ProvenanceCitation
from src.dak_nivesh.citizen_domain.eligibility_filter import EligibilityStatus
from src.dak_nivesh.citizen_domain.suitability import SuitabilityStatus
from src.dak_nivesh.citizen_domain.preferences import PreferenceCriterion
from src.dak_nivesh.scoring.criteria_evaluators import EvaluatedCriterionScore
from src.dak_nivesh.scoring.weight_normalizer import NormalizedWeightProfile
from src.dak_nivesh.scoring.scoring_models import (
    CriterionContribution,
    ScoredSchemeRecommendation,
)


class WeightedScorer:
    """
    Computes transparent normalized weighted scores for candidate schemes.
    Guarantees full explainability down to criterion contributions.
    """

    @classmethod
    def score_candidate(
        cls,
        scheme_id: str,
        scheme_name: str,
        category_id: Optional[str],
        eligibility_status: EligibilityStatus,
        suitability_status: SuitabilityStatus,
        suitability_reasons: List[str],
        criteria_scores: Dict[PreferenceCriterion, EvaluatedCriterionScore],
        weight_profile: NormalizedWeightProfile,
        provenance: Optional[List[ProvenanceCitation]] = None
    ) -> ScoredSchemeRecommendation:
        provenance = provenance or []
        breakdown: Dict[PreferenceCriterion, CriterionContribution] = {}
        total_score = 0.0

        for crit, weight in weight_profile.normalized_weights.items():
            ev = criteria_scores.get(crit)
            score = ev.normalized_score if ev else 0.0
            w_score = round(weight * score, 4)
            total_score += w_score

            breakdown[crit] = CriterionContribution(
                criterion=crit,
                raw_metric_display=ev.raw_metric_display if ev else "N/A",
                normalized_score=score,
                weight=weight,
                weighted_score=round(w_score, 2),
                explanation=ev.rationale if ev else "No evaluation available"
            )

        final_score = round(total_score, 2)

        # Identify positive drivers (high score and active weight)
        positive_drivers: List[str] = []
        for crit, contrib in sorted(breakdown.items(), key=lambda x: x[1].weighted_score, reverse=True):
            if contrib.normalized_score >= 70.0 and contrib.weight > 0.0:
                positive_drivers.append(f"{crit.value}: {contrib.raw_metric_display} (Score: {contrib.normalized_score:.0f}/100, Weight: {contrib.weight:.1%})")

        # Identify trade-offs / low-scoring areas
        trade_offs: List[str] = []
        for crit, contrib in sorted(breakdown.items(), key=lambda x: x[1].normalized_score):
            if contrib.normalized_score <= 45.0 and contrib.weight > 0.0:
                trade_offs.append(f"Low {crit.value}: {contrib.raw_metric_display} (Score: {contrib.normalized_score:.0f}/100)")

        # Include suitability trade-offs if unsuitable
        if suitability_status == SuitabilityStatus.UNSUITABLE and suitability_reasons:
            for reason in suitability_reasons:
                if reason not in trade_offs:
                    trade_offs.append(f"Suitability Constraint: {reason}")

        return ScoredSchemeRecommendation(
            scheme_id=scheme_id,
            scheme_name=scheme_name,
            category_id=category_id,
            final_score=final_score,
            rank=1,  # Rank will be assigned when sorting candidates in recommendation engine
            eligibility_status=eligibility_status,
            suitability_status=suitability_status,
            criterion_breakdown=breakdown,
            positive_drivers=positive_drivers[:3],
            trade_offs=trade_offs[:3],
            suitability_reasons=suitability_reasons,
            provenance=provenance
        )
