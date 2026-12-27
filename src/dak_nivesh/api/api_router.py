"""
Dak Nivesh Customer API Router & Dispatcher.
Implements a transport-independent application layer that handles:
- GET /api/health
- GET /api/policy
- GET /api/schemes
- GET /api/schemes/{scheme_id}
- POST /api/validate-profile
- POST /api/recommend

Strictly adheres to:
1. Orchestration via CustomerRecommendationService.
2. Single-primary-recommendation invariant.
3. Boundary audit stripping/rejecting any internal research telemetry:
   (AHP, TOPSIS, Spearman, rho, Kendall, eigenvalues, rank matrices, etc.)
4. Sanitized error handling: Zero Python stack traces or filesystem paths exposed.
"""
from datetime import date, datetime
import json
import logging
from typing import Optional, Dict, Any, Tuple, List, Union
from urllib.parse import urlparse, parse_qs
from pydantic import ValidationError

from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.recommendation_contract.customer_models import (
    CustomerRecommendationView,
    CustomerRecommendationStatus,
)
from src.dak_nivesh.api.api_models import (
    RecommendationRequest,
    ProfileValidationRequest,
    ProfileValidationResponse,
    ApiErrorResponse,
    HealthResponse,
    SchemeSummary,
    PolicyMetadataResponse,
    EligibilityEvaluationRequest,
)

logger = logging.getLogger("dak_nivesh.api.router")

FORBIDDEN_RESEARCH_TERMS = [
    "AHP",
    "TOPSIS",
    "Spearman",
    "rho",
    "Kendall",
    "eigenvalue",
    "rank_matrix",
    "score_matrix",
    "rank_displacement",
    "closeness_coefficient",
    "closeness_coefficients",
    "positive_ideal",
    "negative_ideal",
    "ideal_distances",
    "research_comparison",
    "algorithm_results",
    "winner_by_algorithm",
]


class DakNiveshAPI:
    """
    Transport-independent API router and application handler.
    Can be called directly, or wrapped by standard library HTTP server or WSGI/ASGI adapters.
    """

    def __init__(self, service: Any):
        if hasattr(service, "evaluate_session"):
            self.service = CustomerRecommendationService(recommendation_engine=service)
        else:
            self.service = service

    def handle_request(
        self,
        method: str,
        path: str,
        body_bytes: bytes = b"",
        query_params: Optional[Dict[str, List[str]]] = None
    ) -> Tuple[int, Dict[str, str], str]:
        """
        Processes an incoming HTTP request and returns (status_code, headers, json_body_str).
        """
        method = method.upper()
        parsed_url = urlparse(path)
        clean_path = parsed_url.path.rstrip("/")
        if not clean_path:
            clean_path = "/"

        params = query_params or parse_qs(parsed_url.query)

        # Default response headers
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
            "X-Content-Type-Options": "nosniff",
        }

        if method == "OPTIONS":
            return 204, headers, ""

        MAX_PAYLOAD_SIZE = 1_000_000  # 1 MB
        raw_bytes = body_bytes or b""
        if len(raw_bytes) > MAX_PAYLOAD_SIZE:
            return self._error_response(
                status_code=413,
                error_code="PAYLOAD_TOO_LARGE",
                message="Request body exceeds the maximum permitted size of 1 MB.",
                headers=headers
            )

        try:
            # Route matching
            if clean_path == "/api/health":
                if method != "GET":
                    return self._method_not_allowed(["GET"], headers)
                return self._handle_health(headers)

            elif clean_path == "/api/policy":
                if method != "GET":
                    return self._method_not_allowed(["GET"], headers)
                return self._handle_policy(params, headers)

            elif clean_path == "/api/schemes":
                if method != "GET":
                    return self._method_not_allowed(["GET"], headers)
                return self._handle_list_schemes(params, headers)

            elif clean_path.startswith("/api/schemes/"):
                if method != "GET":
                    return self._method_not_allowed(["GET"], headers)
                scheme_id = clean_path[len("/api/schemes/"):]
                return self._handle_get_scheme(scheme_id, params, headers)

            elif clean_path == "/api/validate-profile":
                if method != "POST":
                    return self._method_not_allowed(["POST"], headers)
                return self._handle_validate_profile(body_bytes, headers)

            elif clean_path == "/api/recommend":
                if method != "POST":
                    return self._method_not_allowed(["POST"], headers)
                return self._handle_recommend(body_bytes, headers)

            elif clean_path == "/api/eligibility":
                if method != "POST":
                    return self._method_not_allowed(["POST"], headers)
                return self._handle_eligibility(body_bytes, headers)

            else:
                return self._error_response(
                    status_code=404,
                    error_code="ENDPOINT_NOT_FOUND",
                    message=f"Endpoint '{method} {clean_path}' not found.",
                    headers=headers
                )

        except ValidationError as ve:
            details = [f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}" for err in ve.errors()]
            return self._error_response(
                status_code=400,
                error_code="INVALID_REQUEST",
                message="Request payload validation failed.",
                details=details,
                headers=headers
            )
        except json.JSONDecodeError:
            return self._error_response(
                status_code=400,
                error_code="MALFORMED_JSON",
                message="Request body contains invalid JSON.",
                headers=headers
            )
        except ValueError as val_err:
            return self._error_response(
                status_code=400,
                error_code="INVALID_PARAMETER",
                message=str(val_err),
                headers=headers
            )
        except Exception as e:
            logger.exception("Internal error handling API request: %s", e)
            return self._error_response(
                status_code=500,
                error_code="INTERNAL_SERVER_ERROR",
                message="An internal error occurred while processing the recommendation request.",
                headers=headers
            )

    # -------------------------------------------------------------------------
    # Route Handlers
    # -------------------------------------------------------------------------

    def _handle_health(self, headers: Dict[str, str]) -> Tuple[int, Dict[str, str], str]:
        resp = HealthResponse()
        return 200, headers, resp.model_dump_json()

    def _handle_policy(
        self,
        params: Dict[str, List[str]],
        headers: Dict[str, str]
    ) -> Tuple[int, Dict[str, str], str]:
        as_of = self._parse_date_param(params.get("as_of_date", [None])[0])
        meta = self.service.get_policy_catalog_metadata(as_of_date=as_of)
        resp = PolicyMetadataResponse(**meta)
        return 200, headers, resp.model_dump_json()

    def _handle_list_schemes(
        self,
        params: Dict[str, List[str]],
        headers: Dict[str, str]
    ) -> Tuple[int, Dict[str, str], str]:
        as_of = self._parse_date_param(params.get("as_of_date", [None])[0])
        schemes = self.service.list_all_schemes(as_of_date=as_of)
        summaries = [SchemeSummary(**s) for s in schemes]
        json_output = json.dumps([s.model_dump() for s in summaries], indent=2)
        return 200, headers, self._audit_and_sanitize(json_output)

    def _handle_get_scheme(
        self,
        scheme_id: str,
        params: Dict[str, List[str]],
        headers: Dict[str, str]
    ) -> Tuple[int, Dict[str, str], str]:
        as_of = self._parse_date_param(params.get("as_of_date", [None])[0])
        details = self.service.get_scheme_details(scheme_id, as_of_date=as_of)
        if details is None:
            return self._error_response(
                status_code=404,
                error_code="UNKNOWN_SCHEME",
                message=f"Postal savings scheme '{scheme_id}' was not found in the verified policy repository.",
                headers=headers
            )
        summary = SchemeSummary(**details)
        return 200, headers, self._audit_and_sanitize(summary.model_dump_json())

    def _handle_validate_profile(
        self,
        body_bytes: bytes,
        headers: Dict[str, str]
    ) -> Tuple[int, Dict[str, str], str]:
        if not body_bytes:
            return self._error_response(
                status_code=400,
                error_code="EMPTY_BODY",
                message="Request body cannot be empty.",
                headers=headers
            )
        data = json.loads(body_bytes.decode("utf-8"))
        req = ProfileValidationRequest(**data)

        # Domain validation
        profile = req.get_domain_profile()
        valid, notes = self.service.validate_citizen_profile(profile)

        missing_critical: List[str] = []
        if profile.age_years is None:
            missing_critical.append("age_years")

        resp = ProfileValidationResponse(
            is_valid=valid,
            validation_notes=notes,
            missing_critical_attributes=missing_critical
        )
        return 200, headers, resp.model_dump_json()

    def _handle_recommend(
        self,
        body_bytes: bytes,
        headers: Dict[str, str]
    ) -> Tuple[int, Dict[str, str], str]:
        if not body_bytes:
            return self._error_response(
                status_code=400,
                error_code="EMPTY_BODY",
                message="Request body cannot be empty.",
                headers=headers
            )
        data = json.loads(body_bytes.decode("utf-8"))
        req = RecommendationRequest(**data)

        domain_profile = req.get_domain_profile()
        domain_goal = req.get_domain_goal()
        domain_prefs = req.get_domain_preferences()

        # Determine financial profile and capacity mode policy:
        target_distribution = req.target_distribution
        fin_profile = req.get_financial_profile()

        # Check if caller explicitly requested capacity mode
        req_cap_mode = getattr(req, "is_capacity_mode", None)
        has_explicit_capital = fin_profile is not None and fin_profile.available_lump_sum_inr is not None

        if req_cap_mode is not None:
            is_cap_mode = req_cap_mode
        elif not has_explicit_capital:
            # No deployable capital provided -> Capacity evaluation mode
            is_cap_mode = True
        else:
            # Explicit deployable capital provided -> Automatic Portfolio Decision Mode
            is_cap_mode = False

        # Execute recommendation pipeline via CustomerRecommendationService
        view: CustomerRecommendationView = self.service.evaluate_customer_session(
            citizen=domain_profile,
            goal=domain_goal,
            preferences=domain_prefs,
            as_of_date=req.as_of_date,
            session_id=req.session_id,
            financial_profile=fin_profile,
            target_distribution=target_distribution,
            is_capacity_mode=is_cap_mode,
        )

        # Serialize and audit boundary
        view_json = view.model_dump_json()
        sanitized_json = self._audit_and_sanitize(view_json)
        return 200, headers, sanitized_json

    def _handle_eligibility(
        self,
        body_bytes: bytes,
        headers: Dict[str, str]
    ) -> Tuple[int, Dict[str, str], str]:
        if not body_bytes:
            return self._error_response(
                status_code=400,
                error_code="EMPTY_BODY",
                message="Request body cannot be empty.",
                headers=headers
            )
        data = json.loads(body_bytes.decode("utf-8"))
        req = EligibilityEvaluationRequest(**data)

        domain_profile = req.get_domain_profile()
        result = self.service.evaluate_citizen_eligibility(
            citizen=domain_profile,
            as_of_date=req.as_of_date,
            investment_amount=req.investment_amount,
        )

        result_json = result.model_dump_json()
        sanitized_json = self._audit_and_sanitize(result_json)
        return 200, headers, sanitized_json

    # -------------------------------------------------------------------------
    # Utilities & Boundary Audit
    # -------------------------------------------------------------------------

    def _parse_date_param(self, date_str: Optional[str]) -> Optional[date]:
        """Parses YYYY-MM-DD date string with strict validation."""
        if not date_str:
            return None
        try:
            return date.fromisoformat(date_str.strip())
        except ValueError:
            raise ValueError(f"Invalid as_of_date '{date_str}'. Expected format is YYYY-MM-DD.")

    def _error_response(
        self,
        status_code: int,
        error_code: str,
        message: str,
        details: Optional[List[str]] = None,
        headers: Optional[Dict[str, str]] = None
    ) -> Tuple[int, Dict[str, str], str]:
        """Generates a clean, customer-safe error JSON payload."""
        h = headers or {"Content-Type": "application/json; charset=utf-8"}
        err = ApiErrorResponse(
            error_code=error_code,
            message=message,
            details=details or []
        )
        return status_code, h, err.model_dump_json()

    def _method_not_allowed(
        self,
        allowed_methods: List[str],
        headers: Dict[str, str]
    ) -> Tuple[int, Dict[str, str], str]:
        """Returns a 405 Method Not Allowed error with Allow header."""
        h = dict(headers)
        h["Allow"] = ", ".join(allowed_methods)
        return self._error_response(
            status_code=405,
            error_code="METHOD_NOT_ALLOWED",
            message=f"HTTP method not allowed. Permitted methods: {', '.join(allowed_methods)}.",
            headers=h
        )

    def _audit_and_sanitize(self, json_payload: str) -> str:
        """
        Recursively audits the outgoing customer payload.
        Ensures absolutely zero leakage of internal research telemetry.
        """
        for term in FORBIDDEN_RESEARCH_TERMS:
            if term in json_payload:
                logger.error("SECURITY ALERT: Research telemetry '%s' detected in outgoing customer payload!", term)
                raise RuntimeError(f"Internal security violation: Research telemetry '{term}' intercepted at customer API boundary.")
        return json_payload
