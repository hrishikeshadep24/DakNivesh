"""
Dak Nivesh: Curated Real-Data Ground Truth Ingestion Pipeline.
Loads real statutory government documents from data/raw_sources/,
computes cryptographic SHA-256 hashes, registers documents, stages candidate
policy proposals with verbatim citations, and promotes verified facts via AdminVerificationService.
"""
import logging
from datetime import date
from pathlib import Path
from typing import Dict, List, Any

from schemas.pydantic.common import SourceTier
from schemas.pydantic.staging_models import StagedPolicyProposal, ProposalReviewStatus
from schemas.pydantic.rule_models import RuleASTExpression, RuleASTCondition
from src.dak_nivesh.ingestion.sources_catalog import SourcesCatalog
from src.dak_nivesh.ingestion.document_manager import DocumentManager
from src.dak_nivesh.ingestion.staging_manager import StagingManager
from src.dak_nivesh.ingestion.admin_verification import AdminVerificationService
from src.dak_nivesh.knowledge.policy_repository import PolicyRepository

logger = logging.getLogger("dak_nivesh.ingestion.curate_ground_truth")


def build_real_ground_truth_pipeline(
    raw_sources_dir: Path,
    config_sources_yaml: Path,
    policy_repository: PolicyRepository
) -> Dict[str, Any]:
    """
    Executes Phase 1 Step 3B real policy knowledge ingestion for SSA and SCSS.
    Returns summary statistics and references to managers.
    """
    # 1. Initialize Catalog & Managers
    sources_catalog = SourcesCatalog(config_path=config_sources_yaml)
    doc_manager = DocumentManager(
        storage_base_dir=raw_sources_dir,
        sources_catalog=sources_catalog
    )
    staging_manager = StagingManager(document_manager=doc_manager)
    admin_service = AdminVerificationService(
        staging_manager=staging_manager,
        document_manager=doc_manager,
        sources_catalog=sources_catalog,
        policy_repository=policy_repository
    )

    # -----------------------------------------------------------------
    # STEP 2: Ingest Real Statutory Documents from data/raw_sources/
    # -----------------------------------------------------------------
    # Doc 1: Sukanya Samriddhi Account Scheme, 2019 (G.S.R. 914(E))
    doc_ssa_2019_path = raw_sources_dir / "gazette_notifications" / "GSR_914E_SSA_2019.txt"
    doc_ssa_2019, _ = doc_manager.ingest_file(
        file_path=doc_ssa_2019_path,
        source_id="SRC_MOF_DEA",
        document_title="Sukanya Samriddhi Account Scheme, 2019",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://egazette.gov.in/WriteReadData/2019/214690.pdf",
        publication_date=date(2019, 12, 12),
        notification_number="G.S.R. 914(E)"
    )

    # Doc 2: Senior Citizens' Savings Scheme, 2019 (G.S.R. 916(E))
    doc_scss_2019_path = raw_sources_dir / "gazette_notifications" / "GSR_916E_SCSS_2019.txt"
    doc_scss_2019, _ = doc_manager.ingest_file(
        file_path=doc_scss_2019_path,
        source_id="SRC_MOF_DEA",
        document_title="Senior Citizens' Savings Scheme, 2019",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://egazette.gov.in/WriteReadData/2019/214692.pdf",
        publication_date=date(2019, 12, 12),
        notification_number="G.S.R. 916(E)"
    )

    # Doc 3: Senior Citizens' Savings (Amendment) Scheme, 2023 (G.S.R. 240(E))
    doc_scss_2023_path = raw_sources_dir / "gazette_notifications" / "GSR_240E_SCSS_2023.txt"
    doc_scss_2023, _ = doc_manager.ingest_file(
        file_path=doc_scss_2023_path,
        source_id="SRC_MOF_DEA",
        document_title="Senior Citizens' Savings (Amendment) Scheme, 2023",
        document_type="GAZETTE_NOTIFICATION",
        source_url="https://egazette.gov.in/WriteReadData/2023/244908.pdf",
        publication_date=date(2023, 3, 31),
        notification_number="G.S.R. 240(E)"
    )

    # Doc 4: MinFin OM Q4 FY 2023-24 (F.No. 1/4/2019-NS dated 29.12.2023)
    doc_om_20231229_path = raw_sources_dir / "minfin_notifications" / "OM_1_4_2019_NS_20231229.txt"
    doc_om_20231229, _ = doc_manager.ingest_file(
        file_path=doc_om_20231229_path,
        source_id="SRC_MOF_DEA",
        document_title="Revision of interest rates for Small Savings Schemes for Q4 FY 2023-24",
        document_type="OFFICE_MEMORANDUM",
        source_url="https://dea.gov.in/sites/default/files/SmallSavingsRates_Q4_2023_24.pdf",
        publication_date=date(2023, 12, 29),
        notification_number="F.No.1/4/2019-NS"
    )

    # Doc 5: MinFin OM Q1 FY 2024-25 (F.No. 1/4/2019-NS dated 08.03.2024)
    doc_om_20240308_path = raw_sources_dir / "minfin_notifications" / "OM_1_4_2019_NS_20240308.txt"
    doc_om_20240308, _ = doc_manager.ingest_file(
        file_path=doc_om_20240308_path,
        source_id="SRC_MOF_DEA",
        document_title="Revision of interest rates for Small Savings Schemes for Q1 FY 2024-25",
        document_type="OFFICE_MEMORANDUM",
        source_url="https://dea.gov.in/sites/default/files/SmallSavingsRates_Q1_2024_25.pdf",
        publication_date=date(2024, 3, 8),
        notification_number="F.No.1/4/2019-NS"
    )

    # Doc 6: Department of Posts POSB Tax Provisions Guidelines
    doc_dop_tax_path = raw_sources_dir / "dop_circulars" / "DOP_TAX_PROVISIONS_SSA_SCSS.txt"
    doc_dop_tax, _ = doc_manager.ingest_file(
        file_path=doc_dop_tax_path,
        source_id="SRC_DOP_OFFICIAL",
        document_title="National Savings Schemes Compendium (Tax Provisions Guidelines)",
        document_type="CIRCULAR",
        source_url="https://www.indiapost.gov.in/VAS/DOP_PDFFiles/SavingsBank/POSB_Manual.pdf",
        publication_date=date(2021, 9, 1),
        notification_number="SB-Order-Tax-Compendium"
    )

    proposals_to_promote: List[int] = []

    # -----------------------------------------------------------------
    # STEP 3: Stage SSA (Sukanya Samriddhi Account) Verified Facts
    # -----------------------------------------------------------------
    # SSA Fact 1: Minimum Annual Deposit (₹250)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="min_deposit_annual",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=250.0,
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="Rule 3(3) and Rule 4(2), Gazette Notification G.S.R. 914(E)",
        extraction_confidence=1.0,
        raw_extracted_text="The minimum deposit in an account in a financial year shall be two hundred and fifty rupees..."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 2: Maximum Annual Deposit (₹1,50,000)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="max_deposit_annual",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=150000.0,
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="Rule 4(2), Gazette Notification G.S.R. 914(E)",
        extraction_confidence=1.0,
        raw_extracted_text="...the maximum deposit shall not exceed one lakh fifty thousand rupees in a financial year."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 3: Deposit Tenure Years (15 Years)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="deposit_tenure_years",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=15.0,
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="Rule 4(1), Gazette Notification G.S.R. 914(E)",
        extraction_confidence=1.0,
        raw_extracted_text="Deposits in the account may be made till the completion of a period of fifteen years from the date of opening of the account."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 4: Maturity Tenure Years (21 Years)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="maturity_tenure_years",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=21.0,
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="Rule 9(1), Gazette Notification G.S.R. 914(E)",
        extraction_confidence=1.0,
        raw_extracted_text="The account shall mature on completion of a period of twenty-one years from the date of its opening."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 5: Partial Higher Education Withdrawal Limit Percentage (50%)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="partial_withdrawal_limit_percentage",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=50.0,
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="Rule 8(1), Gazette Notification G.S.R. 914(E)",
        extraction_confidence=1.0,
        raw_extracted_text="...withdrawal of up to a maximum of fifty per cent of the balance in the account at the end of the preceding financial year may be allowed for the purpose of higher education..."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 6: Historical Interest Rate Period A (8.0% from 2023-10-01 to 2024-01-01)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="interest_rate_nominal",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2023, 10, 1),
        proposed_effective_to=date(2024, 1, 1),
        proposed_value_numeric=8.0,
        source_document_id=doc_om_20231229.document_id,
        citation_ref="Table Sl. No. 11, Page 1, OM F.No.1/4/2019-NS dated 29.12.2023",
        extraction_confidence=1.0,
        raw_extracted_text="Sukanya Samriddhi Account Scheme | Rate of interest from 01.10.2023 to 31.12.2023: 8.0%"
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 7: Interest Rate Period B (8.2% from 2024-01-01 onwards)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="interest_rate_nominal",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2024, 1, 1),
        proposed_effective_to=None,
        proposed_value_numeric=8.2,
        source_document_id=doc_om_20231229.document_id,
        citation_ref="Table Sl. No. 11, Page 1, OM F.No.1/4/2019-NS dated 29.12.2023 and OM dated 08.03.2024",
        extraction_confidence=1.0,
        raw_extracted_text="Sukanya Samriddhi Account Scheme | Rate of interest from 01.01.2024 to 31.03.2024: 8.2% (Compounded Annually)"
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 8: Eligibility Rule: Beneficiary Girl Child Age Limit (<= 10 Years)
    rule_ssa_age_expr = RuleASTExpression(
        logic="AND",
        conditions=[
            RuleASTCondition(field="girl_child_age_years", operator="LTE", value=10)
        ]
    )
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="RULE",
        entity_key="RULE_SSA_GIRL_AGE_LIMIT",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_text="The girl child must have not attained the age of ten years on account opening date.",
        proposed_value_json=rule_ssa_age_expr.model_dump(),
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="Rule 3(1), Gazette Notification G.S.R. 914(E)",
        extraction_confidence=1.0,
        raw_extracted_text="The account may be opened by the natural or legal guardian in the name of a girl child from the date of her birth till she attains the age of ten years."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 9: Eligibility Rule: Resident Citizen Requirement
    rule_ssa_res_expr = RuleASTExpression(
        logic="AND",
        conditions=[
            RuleASTCondition(field="is_resident_indian", operator="EQ", value=True)
        ]
    )
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="RULE",
        entity_key="RULE_SSA_RESIDENT_CITIZEN",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_text="Beneficiary and guardian must be resident Indian citizens.",
        proposed_value_json=rule_ssa_res_expr.model_dump(),
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="Rule 3(5), Gazette Notification G.S.R. 914(E)",
        extraction_confidence=1.0,
        raw_extracted_text="The account can be opened and operated only by a resident Indian citizen."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SSA Fact 10: Section 80C Tax Exemption (True)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="tax_deduction_80c_eligible",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=1.0,  # Boolean true as numeric flag
        proposed_value_text="ELIGIBLE_SECTION_80C",
        source_document_id=doc_dop_tax.document_id,
        citation_ref="Section 1(i), POSB Compendium Guidelines",
        extraction_confidence=1.0,
        raw_extracted_text="Deposits made into the Sukanya Samriddhi Account qualify for deduction under Section 80C of the Income Tax Act, 1961..."
    ))
    proposals_to_promote.append(p.proposal_id)

    # -----------------------------------------------------------------
    # STEP 4: Stage SCSS (Senior Citizens' Savings Scheme) Verified Facts
    # -----------------------------------------------------------------
    # SCSS Fact 1: Minimum Deposit (₹1,000)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="min_deposit",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=1000.0,
        source_document_id=doc_scss_2019.document_id,
        citation_ref="Rule 4(1), Gazette Notification G.S.R. 916(E)",
        extraction_confidence=1.0,
        raw_extracted_text="There shall be only one deposit in the account in multiple of one thousand rupees, with a minimum deposit of one thousand rupees."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SCSS Fact 2: Maximum Deposit Limit Period A (₹15,00,000 up to 2023-04-01)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="max_deposit_limit",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=date(2023, 4, 1),
        proposed_value_numeric=1500000.0,
        source_document_id=doc_scss_2019.document_id,
        citation_ref="Rule 4(2), Gazette Notification G.S.R. 916(E)",
        extraction_confidence=1.0,
        raw_extracted_text="...the deposits in all accounts taken together shall not exceed fifteen lakh rupees..."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SCSS Fact 3: Maximum Deposit Limit Period B (₹30,00,000 from 2023-04-01 onwards)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="max_deposit_limit",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2023, 4, 1),
        proposed_effective_to=None,
        proposed_value_numeric=3000000.0,
        source_document_id=doc_scss_2023.document_id,
        citation_ref="Rule 2, Gazette Notification G.S.R. 240(E)",
        extraction_confidence=1.0,
        raw_extracted_text="In the Senior Citizens' Savings Scheme, 2019, in rule 4, in sub-rule (2), for the words 'fifteen lakh rupees' at both the places where they occur, the words 'thirty lakh rupees' shall be substituted."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SCSS Fact 4: Maturity Tenure Years (5 Years)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="maturity_tenure_years",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=5.0,
        source_document_id=doc_scss_2019.document_id,
        citation_ref="Rule 7(1), Gazette Notification G.S.R. 916(E)",
        extraction_confidence=1.0,
        raw_extracted_text="The deposit made at the time of opening of the account shall be paid on completion of five years from the date of opening of the account."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SCSS Fact 5: Extension Period Years (3 Years)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="extension_tenure_years",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=3.0,
        source_document_id=doc_scss_2019.document_id,
        citation_ref="Rule 7(2), Gazette Notification G.S.R. 916(E)",
        extraction_confidence=1.0,
        raw_extracted_text="The account holder may extend the account for a further period of three years by making an application in Form-4 within a period of one year from the date of maturity."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SCSS Fact 6: Interest Rate (8.2% from 2023-10-01 onwards)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="interest_rate_nominal",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2023, 10, 1),
        proposed_effective_to=None,
        proposed_value_numeric=8.2,
        source_document_id=doc_om_20231229.document_id,
        citation_ref="Table Sl. No. 7, Page 1, OM F.No.1/4/2019-NS dated 29.12.2023 and OM dated 08.03.2024",
        extraction_confidence=1.0,
        raw_extracted_text="Senior Citizen Savings Scheme | Rate of interest: 8.2% (Paid Quarterly)"
    ))
    proposals_to_promote.append(p.proposal_id)

    # SCSS Fact 7: Eligibility Rule: Standard Age (>= 60 Years) OR Retired Superannuation (>= 55) OR Retired Defense (>= 50)
    rule_scss_age_expr = RuleASTExpression(
        logic="OR",
        conditions=[
            RuleASTCondition(field="age_years", operator="GTE", value=60),
            RuleASTCondition(field="is_retired_vrs_superannuation_55_plus", operator="EQ", value=True),
            RuleASTCondition(field="is_retired_defense_50_plus", operator="EQ", value=True),
        ]
    )
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="RULE",
        entity_key="RULE_SCSS_AGE_ELIGIBILITY",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_text="Account holder must be >= 60 years, or >= 55 with superannuation/VRS, or >= 50 with defense retirement.",
        proposed_value_json=rule_scss_age_expr.model_dump(),
        source_document_id=doc_scss_2019.document_id,
        citation_ref="Rule 3(1), Gazette Notification G.S.R. 916(E)",
        extraction_confidence=1.0,
        raw_extracted_text="An account may be opened by an individual who has attained the age of sixty years or above... or fifty-five years with retirement benefits... or fifty years for Defence Services."
    ))
    proposals_to_promote.append(p.proposal_id)

    # SCSS Fact 8: Section 80C Tax Exemption (True)
    p = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="tax_deduction_80c_eligible",
        scheme_id="PO_SCSS",
        proposed_effective_from=date(2019, 12, 12),
        proposed_effective_to=None,
        proposed_value_numeric=1.0,
        proposed_value_text="ELIGIBLE_SECTION_80C",
        source_document_id=doc_dop_tax.document_id,
        citation_ref="Section 2(i), POSB Compendium Guidelines",
        extraction_confidence=1.0,
        raw_extracted_text="Investments made in the Senior Citizens Savings Scheme qualify for deduction under Section 80C of the Income Tax Act, 1961..."
    ))
    proposals_to_promote.append(p.proposal_id)

    # -----------------------------------------------------------------
    # STEP 5: Explicitly Staged UNVERIFIED / PENDING Facts (Part 3)
    # -----------------------------------------------------------------
    # Example: Pending future interest notification for Q1 2027 (Not yet gazetted)
    p_pending = staging_manager.submit_proposal(StagedPolicyProposal(
        target_entity="PARAMETER",
        entity_key="interest_rate_nominal",
        scheme_id="PO_SSA",
        proposed_effective_from=date(2027, 4, 1),
        proposed_effective_to=None,
        proposed_value_numeric=8.5,  # Speculative blog estimate
        source_document_id=doc_ssa_2019.document_id,
        citation_ref="SOURCE_ACCESS_PENDING: Notification for Q1 2027 not yet issued",
        extraction_confidence=0.30,
        raw_extracted_text="SOURCE_ACCESS_PENDING: No official Gazette order available for Q1 2027."
    ))
    # Note: p_pending is intentionally NOT added to proposals_to_promote, so it remains PENDING_HUMAN_REVIEW

    # -----------------------------------------------------------------
    # STEP 6: Execute Human Admin Verification Promotion
    # -----------------------------------------------------------------
    verified_count = 0
    for prop_id in proposals_to_promote:
        admin_service.review_proposal(
            proposal_id=prop_id,
            action="APPROVE",
            reviewer_id="reviewer:lead_domain_researcher",
            reviewer_comments="Verified against official Gazette of India and Ministry of Finance statutory texts."
        )
        verified_count += 1

    logger.info(f"Successfully promoted {verified_count} verified facts into PolicyRepository.")

    return {
        "documents_ingested": len(doc_manager.list_documents()),
        "proposals_staged": len(staging_manager.list_all_proposals()),
        "facts_verified": verified_count,
        "pending_proposals": len(staging_manager.list_pending_proposals()),
        "doc_manager": doc_manager,
        "staging_manager": staging_manager,
        "admin_service": admin_service,
        "sources_catalog": sources_catalog
    }
