"""
Dak Nivesh: Authoritative Source Ingestion Infrastructure.
Provides raw document storage, deterministic SHA-256 hashing, duplicate detection,
candidate proposal staging, and human admin verification workflows.
"""

from src.dak_nivesh.ingestion.hasher import DocumentHasher
from src.dak_nivesh.ingestion.sources_catalog import SourcesCatalog
from src.dak_nivesh.ingestion.document_manager import DocumentManager
from src.dak_nivesh.ingestion.staging_manager import StagingManager
from src.dak_nivesh.ingestion.admin_verification import AdminVerificationService
from src.dak_nivesh.ingestion.status_tracker import IngestionStatusTracker

__all__ = [
    "DocumentHasher",
    "SourcesCatalog",
    "DocumentManager",
    "StagingManager",
    "AdminVerificationService",
    "IngestionStatusTracker",
]
