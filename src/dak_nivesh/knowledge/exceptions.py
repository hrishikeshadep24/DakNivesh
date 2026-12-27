"""
Dak Nivesh: Policy Knowledge Domain Exceptions.
"""


class PolicyKnowledgeError(Exception):
    """Base exception for all errors within the policy knowledge domain."""
    pass


class PolicyConflictError(PolicyKnowledgeError):
    """Raised when two or more contradictory VERIFIED policy facts overlap on the same date."""
    def __init__(self, message: str, scheme_id: str, key: str, conflicting_records: list = None):
        super().__init__(message)
        self.scheme_id = scheme_id
        self.key = key
        self.conflicting_records = conflicting_records or []


class PolicyNotFoundError(PolicyKnowledgeError):
    """Raised when an explicit policy fact is required but absent."""
    pass


class InvalidRuleExpressionError(PolicyKnowledgeError):
    """Raised when a declarative rule AST expression is malformed or invalid."""
    pass


class ProvenanceVerificationError(PolicyKnowledgeError):
    """Raised when a policy fact lacks mandatory provenance metadata required for VERIFIED status."""
    pass


class TemporalIntervalError(PolicyKnowledgeError):
    """Raised when temporal bounds are invalid (e.g. effective_to <= effective_from)."""
    pass
