"""
Dak Nivesh: Authoritative Sources Catalog.
Loads and manages official source authorities, tiers, and trust weights from configuration.
"""
import logging
from pathlib import Path
from typing import Dict, Optional
import yaml
from schemas.pydantic.source_models import SourceBase
from schemas.pydantic.common import SourceTier

logger = logging.getLogger("dak_nivesh.ingestion.sources_catalog")


class SourcesCatalog:
    """
    Catalog of official government source authorities, tiers, and validation rules.
    Enforces that Tier 5 sources can never independently promote a policy fact to VERIFIED.
    """

    def __init__(self, config_path: Optional[Path] = None):
        self._sources: Dict[str, SourceBase] = {}
        if config_path and config_path.is_file():
            self.load_from_yaml(config_path)

    def load_from_yaml(self, config_path: Path) -> None:
        """Loads source authority definitions from YAML."""
        with open(config_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        sources_list = data.get("sources", [])
        for entry in sources_list:
            source = SourceBase(
                source_id=entry["source_id"],
                name=entry["name"],
                source_tier=SourceTier(entry["source_tier"]),
                authority_type=entry.get("authority_type", "Government Body"),
                base_url=entry.get("base_url"),
                trust_weight=float(entry.get("trust_weight", 1.0)),
                is_active=entry.get("is_active", True)
            )
            self.register_source(source)
        logger.info(f"Loaded {len(self._sources)} authoritative sources from {config_path}")

    def register_source(self, source: SourceBase) -> None:
        self._sources[source.source_id] = source

    def get_source(self, source_id: str) -> Optional[SourceBase]:
        return self._sources.get(source_id)

    def is_valid_source(self, source_id: str) -> bool:
        return source_id in self._sources

    def get_tier(self, source_id: str) -> Optional[SourceTier]:
        src = self.get_source(source_id)
        return src.source_tier if src else None

    def can_source_verify(self, source_id: str) -> bool:
        """
        Determines if a source possesses authority to verify official facts.
        Tier 1-4: Eligible for VERIFIED status.
        Tier 5 (Third-party aggregators): Discovery only; CANNOT create VERIFIED facts.
        """
        tier = self.get_tier(source_id)
        if not tier:
            return False
        return tier != SourceTier.TIER_5_THIRD_PARTY
