# Authoritative Source Ingestion Pipeline Architecture

**Component:** Source Ingestion, Hashing, Staging Quarantine & Admin Verification  
**Project:** Dak Nivesh (Phase 1, Step 3A)  
**Status:** IMPLEMENTED & TESTED  

---

## 1. End-to-End Pipeline Overview

The Dak Nivesh Source Ingestion Pipeline establishes a **strictly air-gapped, verifiable pathway** for incorporating government policy documents into the knowledge base without ever allowing automated scrapers or Large Language Models (LLMs) to modify operational policy truth directly.

```mermaid
flowchart TD
    subgraph S1 [1. Cold Source Ingestion]
        RawFile[Official PDF / Circular / Gazette Snapshot] --> DocMgr[DocumentManager]
        DocMgr --> Hasher[SHA-256 Checksum Engine]
        Hasher --> DupCheck{Duplicate Checksum?}
        DupCheck -- Yes --> LogDup[Record Ingestion Event / Avoid Duplicate File]
        DupCheck -- No --> StoreCold[Write to data/raw_sources/<authority_type>/]
        StoreCold --> RegDoc[Register SourceDocumentBase Metadata]
    end

    subgraph S2 [2. Extraction & Staging Quarantine]
        RegDoc --> Extractor[Parser / Candidate Extractor Worker]
        Extractor --> CandidateGen[Extract Policy Facts + Verbatim Text Snippet]
        CandidateGen --> StagingMgr[StagingManager]
        StagingMgr --> StageTable[(staged_policy_proposals Queue)]
        StageTable --> PreCheck{Pre-Validation: Valid Doc? Evidence Snippet? Dates?}
        PreCheck -- Fail --> QuarantineReject[Flagged REJECTED / Quarantined]
        PreCheck -- Pass --> PendingQueue[Status: PENDING_HUMAN_REVIEW]
    end

    subgraph S3 [3. Human Admin Verification]
        PendingQueue --> AdminCLI[Admin Verification Service]
        AdminCLI --> InspectEvidence[Review: Proposed Value, Verbatim Snippet, Citation, Tier]
        InspectEvidence --> TierCheck{Source Tier >= Tier 4?}
        TierCheck -- "No (Tier 5)" --> RejectTier5[REJECTED_LOWER_TIER]
        TierCheck -- Yes --> ConflictCheck{Overlapping Contradictory Records?}
        ConflictCheck -- "Yes (Conflict)" --> RaiseConflict[Status: CONFLICT_RAISED & Log policy_conflicts]
        ConflictCheck -- "No (Clean)" --> HumanChoice{Reviewer Action}
        HumanChoice -- Reject --> RejectProp[Status: REJECTED_HALLUCINATION]
        HumanChoice -- Approve --> PromoteRecord[Status: APPROVED_AND_PROMOTED]
    end

    subgraph S4 [4. Operational Knowledge Base & Audit]
        PromoteRecord --> InsertTemporal[(scheme_parameters_temporal / scheme_rules_temporal: VERIFIED)]
        PromoteRecord --> LogAudit[(policy_change_audit_log)]
        RejectProp --> LogAudit
        RaiseConflict --> LogAudit
    end
```

---

## 2. Core Architectural Guarantees

### 2.1 Why LLMs Cannot Directly Modify Policy Truth
Large Language Models are probabilistic text generators. Even state-of-the-art models exhibit subtle hallucination risks in public financial regulation:
- Conflating quarterly interest rates across adjacent financial years,
- Misinterpreting premature closure penalty clauses,
- Misreading deposit ceiling revisions announced in Union Budgets.

**Architectural Enforcement:**
* Automated parsers and LLMs interact **exclusively** with `staged_policy_proposals`.
* The database layer and application architecture provide no programmatic write interface from extraction workers to operational policy tables (`scheme_parameters_temporal`, `scheme_rules_temporal`, `schemes`).
* Only human verifiers using `AdminVerificationService` can promote a candidate proposal after visually verifying the verbatim text snippet against the raw source document.

### 2.2 Mandatory Provenance Enforcement
Every fact in the system must be cryptographically and legally traceable:
1. **Cryptographic Checksum:** Each raw document receives an immutable SHA-256 hash. If two files have identical content, duplicates are detected and referenced back to the primary document. If a document is revised via corrigendum, a distinct hash is produced and both versions are permanently preserved.
2. **Citation Specificity:** A staged proposal must specify an exact clause, table, or page reference (`citation_ref`) alongside the verbatim extracted snippet (`raw_extracted_text`).
3. **Source Authority Hierarchy:** Sources must exist in the authoritative catalog (`config/sources_registry.yaml`).
   - **Tier 1 (Gazette of India, Ministry of Finance Notifications, Central Acts)**: Supreme statutory weight.
   - **Tier 2 (Department of Posts, India Post, National Savings Institute, PLI Directorate)**: Official operational authority.
   - **Tier 3 (PIB, National Portal)**: Government auxiliary information.
   - **Tier 4 (NSDL CRA, RBI Master Circulars)**: Statutory regulatory agencies.
   - **Tier 5 (Third-Party Financial Blogs & Aggregators)**: **Discovery only.** The `AdminVerificationService` strictly blocks approval of Tier 5 proposals as `VERIFIED`.

### 2.3 Temporal Intervals & Zero Overwriting
The ingestion pipeline enforces the half-open interval standard $[T_{\text{effective\_from}}, T_{\text{effective\_to}})$:
- Dates of effect are extracted directly from official notifications (e.g., "with effect from 1st April 2024").
- Promotion of an updated policy parameter **never overwrites** the previous record; it closes the preceding record's `effective_to` date and inserts the new temporal slice.
- Historical queries for dates in 2021, 2023, or 2025 remain 100% reproducible and deterministic.

### 2.4 Conflict Detection Pre-Check
Before promoting any proposal to `VERIFIED`, the system queries all existing active records for the same scheme and parameter/rule:
$$\text{Interval}(A) \cap \text{Interval}(B) \neq \emptyset \quad \land \quad \text{Value}(A) \neq \text{Value}(B)$$
If a collision is detected, promotion is immediately halted, the proposal is marked `CONFLICT_RAISED`, and an entry is added to `policy_conflicts`. The system never averages conflicting numbers or resolves government discrepancies silently.

---

## 3. Directory Layout & Document Organization

Raw sources are saved in `data/raw_sources/` categorized by issuing authority and type:

```text
data/raw_sources/
├── gazette_notifications/     <-- Central Acts, Extraordinary Gazette GSR issues
├── minfin_notifications/      <-- Ministry of Finance (DEA) quarterly small savings circulars
├── dop_circulars/             <-- Department of Posts DG Circulars, POSB orders
├── nsi_documents/             <-- National Savings Institute manuals & compendiums
├── pli_guidelines/            <-- Directorate of Postal Life Insurance bonus & premium tables
└── third_party_snapshots/     <-- Secondary snapshots used solely for candidate discovery
```

Files on disk are named using their cryptographic prefix: `{sha256[:16]}_{original_filename}`.

---

## 4. Auditability & Verification Lifecycle

| Review Status | Description | Production Table Impact |
| :--- | :--- | :--- |
| **`PENDING_HUMAN_REVIEW`** | Extracted candidate awaiting human inspection. | Quarantined; zero impact on production. |
| **`APPROVED_AND_PROMOTED`** | Verified against official document; promoted to operational temporal table. | Inserted into `scheme_parameters_temporal` with status `VERIFIED`. |
| **`REJECTED_HALLUCINATION`** | Rejected due to misread OCR, incorrect number, or model error. | Quarantined; audit log recorded. |
| **`REJECTED_LOWER_TIER`** | Rejected because the source is Tier 5 (Third-Party). | Quarantined; audit log recorded. |
| **`CONFLICT_RAISED`** | Blocked because contradictory verified records overlap on the same date window. | Flagged; logged to `policy_conflicts`. |

Original proposals are **never deleted**, ensuring complete provenance reconstruction for academic audits.
