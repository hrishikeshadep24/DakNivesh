"""
Dak Nivesh Customer Service Layer.
Provides high-level customer-facing service facades for postal recommendation sessions,
profile validation, scheme lookups, and policy versioning.
"""
from src.dak_nivesh.service.recommendation_service import CustomerRecommendationService

__all__ = [
    "CustomerRecommendationService",
]
