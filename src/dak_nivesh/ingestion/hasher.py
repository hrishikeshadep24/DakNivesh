"""
Dak Nivesh: Cryptographic Document Hasher.
Provides deterministic SHA-256 generation for raw source documents and files.
"""
import hashlib
from pathlib import Path
from typing import Union


class DocumentHasher:
    """
    Computes deterministic SHA-256 hashes for binary files, byte arrays, and text.
    Ensures cryptographic integrity and duplicate detection across raw source documents.
    """

    @staticmethod
    def hash_bytes(data: bytes) -> str:
        """Computes SHA-256 checksum of raw bytes."""
        hasher = hashlib.sha256()
        hasher.update(data)
        return hasher.hexdigest().lower()

    @staticmethod
    def hash_text(text: str, encoding: str = "utf-8") -> str:
        """Computes SHA-256 checksum of text content."""
        return DocumentHasher.hash_bytes(text.encode(encoding))

    @staticmethod
    def hash_file(file_path: Union[str, Path], chunk_size: int = 65536) -> str:
        """
        Computes SHA-256 checksum of a file on disk using buffered streaming
        to support large PDF notifications efficiently.
        """
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"File not found for hashing: {file_path}")

        hasher = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(chunk_size):
                hasher.update(chunk)
        return hasher.hexdigest().lower()
