"""
Dak Nivesh: Raw Source Document Manager.
Handles local storage, SHA-256 integrity hashing, duplicate detection,
and metadata indexing for authoritative policy documents.
"""
import logging
import shutil
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union
from schemas.pydantic.source_models import SourceDocumentBase
from src.dak_nivesh.ingestion.hasher import DocumentHasher
from src.dak_nivesh.ingestion.sources_catalog import SourcesCatalog

logger = logging.getLogger("dak_nivesh.ingestion.document_manager")

# Subdirectory routing based on document category / authority
TYPE_STORAGE_MAP = {
    "GAZETTE_NOTIFICATION": "gazette_notifications",
    "OFFICE_MEMORANDUM": "minfin_notifications",
    "MINFIN_NOTIFICATION": "minfin_notifications",
    "CIRCULAR": "dop_circulars",
    "DOP_CIRCULAR": "dop_circulars",
    "POSB_MANUAL_CHAPTER": "nsi_documents",
    "NSI_DOCUMENT": "nsi_documents",
    "PLI_GUIDELINE": "pli_guidelines",
    "WEBPAGE_SNAPSHOT": "third_party_snapshots",
}


class DocumentManager:
    """
    Manages cold storage of raw authoritative PDF/HTML documents with cryptographic hashing.
    Enforces that identical checksums are recognized as duplicates and historical
    files are never overwritten.
    """

    def __init__(
        self,
        storage_base_dir: Path,
        sources_catalog: SourcesCatalog,
    ):
        self.storage_base_dir = Path(storage_base_dir)
        self.sources_catalog = sources_catalog
        # Index: document_id -> SourceDocumentBase
        self._documents_by_id: Dict[str, SourceDocumentBase] = {}
        # Index: sha256_checksum -> SourceDocumentBase
        self._documents_by_checksum: Dict[str, SourceDocumentBase] = {}
        # Duplicate audit history: checksum -> count
        self._duplicate_counts: Dict[str, int] = {}

    def _resolve_storage_subdir(self, doc_type: str) -> Path:
        sub = TYPE_STORAGE_MAP.get(doc_type.upper(), "dop_circulars")
        target_dir = self.storage_base_dir / sub
        target_dir.mkdir(parents=True, exist_ok=True)
        return target_dir

    def ingest_bytes(
        self,
        content: bytes,
        filename: str,
        source_id: str,
        document_title: str,
        document_type: str,
        source_url: str,
        publication_date: Optional[date] = None,
        notification_number: Optional[str] = None,
    ) -> Tuple[SourceDocumentBase, bool]:
        """
        Ingests a document from raw bytes.
        Returns: (SourceDocumentBase, is_new)
        """
        if not self.sources_catalog.is_valid_source(source_id):
            raise ValueError(f"Unknown or uncataloged source_id: '{source_id}'")

        checksum = DocumentHasher.hash_bytes(content)

        # 1. Check for existing identical document
        if checksum in self._documents_by_checksum:
            existing = self._documents_by_checksum[checksum]
            self._duplicate_counts[checksum] = self._duplicate_counts.get(checksum, 1) + 1
            logger.info(
                f"DUPLICATE DETECTED: Document '{document_title}' matches existing checksum '{checksum[:12]}...'. "
                f"Reusing existing document_id '{existing.document_id}'."
            )
            return existing, False

        # 2. Store new file
        target_dir = self._resolve_storage_subdir(document_type)
        safe_name = f"{checksum[:16]}_{Path(filename).name}"
        dest_path = target_dir / safe_name
        dest_path.write_bytes(content)

        # 3. Create document record
        doc_id = f"DOC_{checksum[:16].upper()}"
        doc = SourceDocumentBase(
            document_id=doc_id,
            source_id=source_id,
            document_title=document_title,
            document_type=document_type,
            notification_number=notification_number,
            publication_date=publication_date,
            source_url=source_url,
            storage_path=str(dest_path),
            sha256_checksum=checksum,
            fetched_at=datetime.now(timezone.utc)
        )

        self._documents_by_id[doc_id] = doc
        self._documents_by_checksum[checksum] = doc
        logger.info(f"Ingested new source document: {doc_id} ('{document_title}') -> {dest_path}")
        return doc, True

    def ingest_file(
        self,
        file_path: Union[str, Path],
        source_id: str,
        document_title: str,
        document_type: str,
        source_url: str,
        publication_date: Optional[date] = None,
        notification_number: Optional[str] = None,
    ) -> Tuple[SourceDocumentBase, bool]:
        """
        Ingests a document from an existing file path.
        """
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Source file not found: {file_path}")

        content = path.read_bytes()
        return self.ingest_bytes(
            content=content,
            filename=path.name,
            source_id=source_id,
            document_title=document_title,
            document_type=document_type,
            source_url=source_url,
            publication_date=publication_date,
            notification_number=notification_number
        )

    def get_document_by_id(self, document_id: str) -> Optional[SourceDocumentBase]:
        return self._documents_by_id.get(document_id)

    def get_document_by_checksum(self, checksum: str) -> Optional[SourceDocumentBase]:
        return self._documents_by_checksum.get(checksum)

    def get_duplicate_count(self, checksum: str) -> int:
        return self._duplicate_counts.get(checksum, 0)

    def list_documents(self) -> List[SourceDocumentBase]:
        return list(self._documents_by_id.values())
