# DakNivesh — College Project Report Review Notes & Audit Checklist

**Document Version:** 1.0.0  
**Associated Deliverables:**  
1. `docs/final_report/DakNivesh_Final_Project_Report.docx` (2.10 MB, Editable Microsoft Word)  
2. `docs/final_report/DakNivesh_Final_Project_Report.pdf` (1.84 MB, 48 Pages, Word COM Export)  
**Date of Audit:** November 3, 2026  
**Auditor / Assistant:** Academic Technical Writer & Quality Audit Specialist  
**Institute:** Department of Computer Engineering, Vishwakarma Institute of Technology (VIT), Pune  
**Project Guide:** Prof. Manisha More  
**Group Number:** Group No. 2 (TY CS – A)  
**Team Members:**  
- 06 — Abhay Gunjal (GR. No. 12410277)  
- 08 — Abhishek Jadhav (GR. No. 12412022)  
- 15 — Hrishikesh Adep (GR. No. 12413624)  
- 66 — Prem Ashtekar (GR. No. 12410228)  

---

## 1. Executive Review Summary

The complete end-semester college project report for **DakNivesh** has been authored and formatted strictly according to the 16 prescribed sections from the Department of Computer Engineering, Vishwakarma Institute of Technology, Pune. Both editable **DOCX** and matching **PDF** documents have been produced and verified.

This review notes document details the factual checks, source reconciliations, identified placeholders, unverified claims corrected, and student confirmation checkpoints.

---

## 2. Verification of Prescribed Structure (16 Sections)

All 16 sections appear in the exact required sequence without omission, renaming, or reordering:

| Section # | Prescribed Section Heading | PDF Page | Status | Verification Source |
| :---: | :--- | :---: | :---: | :--- |
| **Front** | Title Page, Table of Contents, Lists of Figures & Tables, Abbreviations | 1 – 5 | **Verified** | Custom layout & styles |
| **1** | **Introduction** | 6 | **Verified** | Chapter text, scope boundaries |
| **2** | **Problem Statement and Objectives** | 8 | **Verified** | 7 verified objectives |
| **3** | **Literature Review** | 10 | **Verified** | 28 core papers across 7 themes |
| **4** | **System Architecture** | 16 | **Verified** | 3-tier decoupled model, Figs 1 & 2 |
| **5** | **Methodology** | 19 | **Verified** | 9-step pipeline, TOPSIS math, Fig 3 |
| **6** | **Environment** | 22 | **Verified** | Python 3.13, FastAPI, React 19, Table 6 |
| **7** | **Sustainability** | 23 | **Verified** | Digital scheme access, inclusion |
| **8** | **Safety** | 24 | **Verified** | Statutory constraints, cash reserve |
| **9** | **Ethics** | 25 | **Verified** | Zero tracking, algorithmic fairness |
| **10** | **Cost** | 26 | **Verified** | Itemized ₹0 development cost, Table 7 |
| **11** | **SDG Goal** | 27 | **Verified** | SDGs 1, 8, 10, 16 deep dive |
| **12** | **Results and Discussion** | 29 | **Verified** | 824 tests, 27 schemes, benchmark, Figs 4–9 |
| **13** | **Conclusion** | 40 | **Verified** | Contributions, limits, future roadmap |
| **14** | **References** | 42 | **Verified** | 28 IEEE citations matching literature |
| **15** | **SDG Mapping** | 44 | **Verified** | Exact 17-goal matrix, Table 8 |
| **16** | **CO-PO-PSO Mapping** | 47 | **Verified** | Exact CO1-CO6 matrix, Tables 9 & 10 |

---

## 3. Placeholders Left for Student Filling

To preserve academic integrity and avoid fabricating institutional administrative metadata, the following identifiable placeholders have been left on the Title Page for the students to confirm:

1. **`[Academic Year: 2024-2025]`**: Appears on the Title Page (Page 1) and in metadata. Confirm whether the current academic year should be styled as `2024-2025` or `2024-25`.
2. **`[Semester: 1]`**: Appears on the Title Page (Page 1). Confirm whether your college administrative convention prefers `Semester 1`, `Semester 5`, or `First Semester`.

*Note: All student names, roll numbers, GR numbers, guide name, department, institute, and group number were verified directly against the VIERP records in the college spreadsheet and are 100% complete.*

---

## 4. Unverified Claims Identified & Corrected

During the technical audit of prior documents and blueprints, several inaccurate or exaggerated claims were identified and forensically corrected in the final report:

| Prior Unverified / Inaccurate Claim | Forensic Fact in Final Report | Correction Evidence in Codebase |
| :--- | :--- | :--- |
| *"Validated by senior financial experts and India Post branch managers"* | **Fact:** Validated strictly against an automated, deterministic **Statutory Heuristic Proxy (Tier 3)**. No human experts participated in scoring. | `src/dak_nivesh/mcdm_benchmark/reference_protocol.py` |
| *"AHP-TOPSIS is the superior algorithm across all evaluation metrics"* | **Fact:** AHP-TOPSIS suffered a severe **37.29% rank reversal rate** upon alternative removal. **Direct-Weight TOPSIS** (76.14) and **Direct WSM** (77.60) achieved 0.0% removal reversals. | `research_results/mcdm_benchmark/final_validation/corrected_algorithm_summary.csv` |
| *"Experiment C composite score is 84.39"* | **Fact:** The 84.39 score was an artifact of an older script that omitted personalization parity and duplicated explainability weights. Under the unified formula, the recomputed score is **76.14**. | `research_results/mcdm_benchmark/final_validation/experiment_reconciliation.csv` |
| *"Planned Android mobile app"* | **Fact:** Fully implemented and verified. A cryptographically signed release APK (`DakNivesh-v1.0.0-release.apk`, 3.11 MB, SHA-256 verified) is ready in `dist-release/`. | `dist-release/DakNivesh-v1.0.0-release.apk` |
| *"Test suite has 788 tests" or "819 tests"* | **Fact:** Exactly **824 tests** exist across 51 test files. In the audit execution, all 824 passed cleanly in 39.44s. | `python -m pytest tests/ -q` |
| *"Official India Post advisory application"* | **Fact:** Independent citizen-oriented decision-support prototype created for 3rd Year EDI at VIT Pune; not government-affiliated. | Section 1.7 Scope Boundaries |

---

## 5. Unavailable Data & Scope Out-of-Bounds Items

The following features were proposed in earlier conceptual blueprints but are confirmed as **out of scope** or **unimplemented** in the actual system:

1. **Live India Post Core Banking (Finacle / McCamish) Integration:**
   - *Status:* Strictly out of scope. No direct account creation, balance checking, or core banking synchronization exists.
2. **Persistent Relational Database (PostgreSQL):**
   - *Status:* Planned for future roadmap. The current operational backend stores policy rules in memory (`PolicyRepository`), guaranteeing zero data harvesting and stateless privacy.
3. **User Authentication & Cloud Profile Storage:**
   - *Status:* Intentionally excluded to guarantee privacy-by-design under India's Digital Personal Data Protection Act, 2023.
4. **Real Citizen Historical Transaction Feeds:**
   - *Status:* Proprietary and legally restricted. The research benchmark utilized 177 deterministic synthetic citizen scenarios across 11 cohorts with random seed 42.

---

## 6. Literature Review & Reference Reconciliation

1. **Core Papers Curated:** Exactly 28 papers were curated from the 61 entries (50 unique) in the college literature matrix.
2. **Thematic Clustering:** All 28 papers are actively synthesized across the 7 thematic subsections of Section 3:
   - *Theme 1: AI-Driven & Personalized Recommendation:* [1] Felfernig (2007), [2] Faloon (2017), [3] Musto (2014), [4] Li (2024), [5] Jing (2023).
   - *Theme 2: Weighted Scoring & Utility Models:* [6] Koon (2025), [7] Zopounidis (2016), [8] Karatas (2020), [9] Merigó (2010), [10] Babic (2018).
   - *Theme 3: Multi-Criteria Decision-Making:* [11] Vásquez (2022), [12] Marcarelli (2020), [13] Soydaş (2024), [14] Alsanousi (2024), [15] Lam (2023), [16] Goutte (2025), [17] Baydaş (2021), [18] Sarkar (2026).
   - *Theme 4: Rank Reversal in MCDM:* [19] Aires (2018), [20] García-Cascales (2012).
   - *Theme 5: Constraint Satisfaction & Hybrid Rules:* [21] Jeyajeev (2026), [22] Felfernig (2008), [23] Bellundagi (2023), [24] Theotista (2026).
   - *Theme 6: Explainable AI in Finance:* [25] Naveed (2022), [26] Mandava (2025), [27] Khan (2025), [28] Yeo (2025), [29] Bairagi (2026), [30] Ojo (2026).
   - *Theme 7: Government Savings & India Post:* [31] Singh (2018), [32] Stelten (2011), [33] Mohanta (2022), [34] Rajpoot (2025), [35] Masanpalli (2026), [36] Banashri (2026), [37] Boyat (2026), [38] Raghunath (2026), [39] Wu (2025).
3. **Bibliography Concordance:** Every in-text citation in Section 3 corresponds to an exact entry in Section 14 formatted in standard IEEE style.

---

## 7. Curriculum Mapping Integrity (SDG & CO-PO-PSO)

1. **SDG Performance Matrix (Table 8):**
   - Transcribed verbatim from the college curriculum spreadsheet.
   - Accurately details the 6 quality factors (Environment, Sustainability, Safety, Security, Ethics, Cost) across all 17 SDGs, with active entries for SDG 1, SDG 8, SDG 10, and SDG 16.
2. **CO-PO-PSO Matrix (Table 9):**
   - Transcribed verbatim from the college curriculum spreadsheet.
   - Contains exact numerical mappings (1 = Slight, 2 = Moderate, 3 = Substantial) for CO1 through CO6 against PO1–PO12 and PSO1–PSO4.
3. **Course Outcome Justifications (Table 10):**
   - Formulates concrete, verifiable engineering evidence from the actual DakNivesh project supporting the attainment of every course outcome.

---

## 8. Assumptions Made in the Report

1. **Statutory Baseline:** Interest rates and rules reflect the official Ministry of Finance notifications for Q3/Q4 2024-25 (e.g., Sukanya Samriddhi at 8.2%, SCSS at 8.2%, PPF at 7.1%, 5-Yr TD at 7.5%, Savings Account at 4.0%).
2. **Tax Regime:** Section 80C deductions are evaluated under the Old Tax Regime cap of ₹1,50,000 per financial year.
3. **Emergency Liquidity Buffer:** Modeled as 3 months of declared monthly income or the explicit user-declared emergency reserve.
4. **Hardware Assumptions:** Standard student workstation and commodity Android 14 smartphone specifications were utilized for cost and environment chapters.

---

## 9. Student Pre-Submission Checklist

Before printing or submitting the final report to Prof. Manisha More and the department examination committee, the student team should complete the following quick checklist:

- [ ] Confirm whether `[Academic Year: 2024-2025]` should remain as `2024-2025` or be written as `2024-25`.
- [ ] Confirm whether `[Semester: 1]` should be written as `Semester 1` or `Semester 5`.
- [ ] Verify that all team roll numbers and GR numbers match your latest VIERP identity cards.
- [ ] Ensure the project guide's designation is formatted as required (`Prof. Manisha More`).
- [ ] Ensure physical printouts are single-sided or double-sided as per departmental guidelines.
- [ ] Verify that the signed release APK in `dist-release/` is backed up on a USB flash drive for live project demonstration.

---
*End of Review Notes & Quality Checklist — DakNivesh Final Project Report.*
