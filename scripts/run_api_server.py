"""
CLI Runner for Dak Nivesh Customer API Server.
Starts a local HTTP server binding to 127.0.0.1 on the specified port.

Usage:
    python scripts/run_api_server.py --port 8000
"""
import argparse
import logging
from pathlib import Path
import sys

# Ensure root directory is on sys.path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from src.dak_nivesh.ingestion.curate_all_27_schemes import build_all_27_schemes_pipeline
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository
from src.dak_nivesh.knowledge.temporal_engine import TemporalPolicyEngine
from src.dak_nivesh.recommendation_contract import RecommendationEngine
from src.dak_nivesh.service import CustomerRecommendationService
from src.dak_nivesh.api import DakNiveshAPI, DakNiveshServer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("dak_nivesh.api_runner")


def main():
    parser = argparse.ArgumentParser(description="Run Dak Nivesh Customer API Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host IP to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    args = parser.parse_args()

    print("=" * 70)
    print("  DAK NIVESH: CUSTOMER RECOMMENDATION API SERVER")
    print("=" * 70)
    print("Initializing Verified Policy Knowledge Base...")

    repo = PolicyRepository()
    build_all_27_schemes_pipeline(
        raw_sources_dir=Path("data/raw_sources"),
        config_sources_yaml=Path("config/sources_registry.yaml"),
        policy_repository=repo
    )
    engine = TemporalPolicyEngine(repo)
    rec_engine = RecommendationEngine(engine=engine)
    service = CustomerRecommendationService(recommendation_engine=rec_engine)

    api = DakNiveshAPI(service=service)
    server = DakNiveshServer(api=api, host=args.host, port=args.port)

    print("\nAPI Routes Active:")
    print("  GET  /api/health")
    print("  GET  /api/policy")
    print("  GET  /api/schemes")
    print("  GET  /api/schemes/{scheme_id}")
    print("  POST /api/validate-profile")
    print("  POST /api/recommend")
    print("=" * 70)

    server.serve_forever()


if __name__ == "__main__":
    main()
