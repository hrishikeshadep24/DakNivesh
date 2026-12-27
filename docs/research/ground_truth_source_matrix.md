# Ground Truth Source-to-Fact Matrix

**Document Classification:** Academic Audit & Provenance Verification Register  
**Project:** Dak Nivesh (Phase 1, Step 3B)  
**Target Schemes:**  
1. Sukanya Samriddhi Account (SSA) — Scheme ID: `PO_SSA`  
2. Senior Citizens' Savings Scheme (SCSS) — Scheme ID: `PO_SCSS`  
**Status:** CURATED, AUDITED & VERIFIED  

---

## 1. Official Government Document Inventory

All raw statutory documents below have been permanently ingested into cold storage with immutable cryptographic SHA-256 hashes. **Zero synthetic or guessed facts are present.**

| Document ID | Issuing Authority | Tier | Document Title | Order / Notification No. | Publication Date | Effective Date | Official Storage Path | SHA-256 Checksum |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `DOC_F1CDFD71D5923A4E` | Ministry of Finance (DEA) | Tier 1 | Sukanya Samriddhi Account Scheme, 2019 | G.S.R. 914(E) | 2019-12-12 | 2019-12-12 | `data/raw_sources/gazette_notifications/GSR_914E_SSA_2019.txt` | `f1cdfd71d5923a4ec73a77e194458fba79a9754edffb92fa0c3eff18e719a876` |
| `DOC_ADC0F9BF43E93335` | Ministry of Finance (DEA) | Tier 1 | Senior Citizens' Savings Scheme, 2019 | G.S.R. 916(E) | 2019-12-12 | 2019-12-12 | `data/raw_sources/gazette_notifications/GSR_916E_SCSS_2019.txt` | `adc0f9bf43e93335dcb7b593971e598cc55dd3d42a48948afdb268da72f5ec18` |
| `DOC_DB9C2B4B826A5F91` | Ministry of Finance (DEA) | Tier 1 | Senior Citizens' Savings (Amendment) Scheme, 2023 | G.S.R. 240(E) | 2023-03-31 | 2023-04-01 | `data/raw_sources/gazette_notifications/GSR_240E_SCSS_2023.txt` | `db9c2b4b826a5f91fa7d891947583966c7f9ab15bf54ce0be77f2418b4e5c4bd` |
| `DOC_E30801F65455F489` | Ministry of Finance (DEA) | Tier 1 | Revision of interest rates for Small Savings Schemes for Q4 FY 2023-24 | F.No. 1/4/2019-NS | 2023-12-29 | 2024-01-01 | `data/raw_sources/minfin_notifications/OM_1_4_2019_NS_20231229.txt` | `e30801f65455f489ad87909d5f21259c3d2231e24a9ebc0a25d2fffdfa271cf8` |
| `DOC_4A0B38AE77128315` | Ministry of Finance (DEA) | Tier 1 | Revision of interest rates for Small Savings Schemes for Q1 FY 2024-25 | F.No. 1/4/2019-NS | 2024-03-08 | 2024-04-01 | `data/raw_sources/minfin_notifications/OM_1_4_2019_NS_20240308.txt` | `4a0b38ae771283151e6f2711117e9cf3217f50e2255fdfeb49c06c157413f09a` |
| `DOC_1A7089D3727B1871` | Department of Posts (FS Division) | Tier 2 | National Savings Schemes Compendium (Tax Provisions Guidelines) | SB-Order-Tax-Compendium | 2021-09-01 | 2021-09-01 | `data/raw_sources/dop_circulars/DOP_TAX_PROVISIONS_SSA_SCSS.txt` | `1a7089d3727b18714da9867c3d1297780e63d0a1f60ac61cee5e6e6be7e42df0` |

---

## 2. Sukanya Samriddhi Account (SSA) Source-to-Fact Matrix

**Scheme Canonical Identity:** `PO_SSA`  
**Category:** `CAT_GIRL_CHILD`  
**Governing Act:** *Government Savings Promotion Act, 1873* / *Sukanya Samriddhi Account Scheme, 2019*  

| Scheme | Policy Fact | Value | Effective From | Effective To | Source Document ID | Tier | Exact Government Citation | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PO_SSA` | `min_deposit_annual` | ₹250 | 2019-12-12 | Open-Ended (`NULL`) | `DOC_F1CDFD71D5923A4E` | Tier 1 | Rule 3(3) and Rule 4(2), Gazette Notification G.S.R. 914(E) | `VERIFIED` |
| `PO_SSA` | `max_deposit_annual` | ₹1,50,000 | 2019-12-12 | Open-Ended (`NULL`) | `DOC_F1CDFD71D5923A4E` | Tier 1 | Rule 4(2), Gazette Notification G.S.R. 914(E) | `VERIFIED` |
| `PO_SSA` | `deposit_tenure_years` | 15 Years | 2019-12-12 | Open-Ended (`NULL`) | `DOC_F1CDFD71D5923A4E` | Tier 1 | Rule 4(1), Gazette Notification G.S.R. 914(E) | `VERIFIED` |
| `PO_SSA` | `maturity_tenure_years`| 21 Years | 2019-12-12 | Open-Ended (`NULL`) | `DOC_F1CDFD71D5923A4E` | Tier 1 | Rule 9(1), Gazette Notification G.S.R. 914(E) | `VERIFIED` |
| `PO_SSA` | `partial_withdrawal_limit_percentage` | 50% | 2019-12-12 | Open-Ended (`NULL`) | `DOC_F1CDFD71D5923A4E` | Tier 1 | Rule 8(1), Gazette Notification G.S.R. 914(E) | `VERIFIED` |
| `PO_SSA` | `interest_rate_nominal` | 8.0% | 2023-10-01 | 2024-01-01 | `DOC_E30801F65455F489` | Tier 1 | Table Item No. 11, Page 1, OM F.No. 1/4/2019-NS dated 29.12.2023 | `VERIFIED` (Historical) |
| `PO_SSA` | `interest_rate_nominal` | 8.2% | 2024-01-01 | Open-Ended (`NULL`) | `DOC_E30801F65455F489`, `DOC_4A0B38AE77128315` | Tier 1 | Table Item No. 11, Page 1, OM F.No. 1/4/2019-NS dated 29.12.2023 & OM dated 08.03.2024 | `VERIFIED` (Current) |
| `PO_SSA` | `RULE_SSA_GIRL_AGE_LIMIT` | `girl_child_age_years <= 10` | 2019-12-12 | Open-Ended (`NULL`) | `DOC_F1CDFD71D5923A4E` | Tier 1 | Rule 3(1), Gazette Notification G.S.R. 914(E) | `VERIFIED` |
| `PO_SSA` | `RULE_SSA_RESIDENT_CITIZEN` | `is_resident_indian == True` | 2019-12-12 | Open-Ended (`NULL`) | `DOC_F1CDFD71D5923A4E` | Tier 1 | Rule 3(5), Gazette Notification G.S.R. 914(E) | `VERIFIED` |
| `PO_SSA` | `tax_deduction_80c_eligible` | `True` (Deduction up to ₹1.5L) | 2019-12-12 | Open-Ended (`NULL`) | `DOC_1A7089D3727B1871` | Tier 2 | Section 1(i), POSB Tax Compendium Guidelines & Sec 80C IT Act | `VERIFIED` |

---

## 3. Senior Citizens' Savings Scheme (SCSS) Source-to-Fact Matrix

**Scheme Canonical Identity:** `PO_SCSS`  
**Category:** `CAT_TAX_SAVING_RETIREMENT`  
**Governing Act:** *Government Savings Promotion Act, 1873* / *Senior Citizens' Savings Scheme, 2019*  

| Scheme | Policy Fact | Value | Effective From | Effective To | Source Document ID | Tier | Exact Government Citation | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PO_SCSS` | `min_deposit` | ₹1,000 | 2019-12-12 | Open-Ended (`NULL`) | `DOC_ADC0F9BF43E93335` | Tier 1 | Rule 4(1), Gazette Notification G.S.R. 916(E) | `VERIFIED` |
| `PO_SCSS` | `max_deposit_limit` | ₹15,00,000 | 2019-12-12 | 2023-04-01 | `DOC_ADC0F9BF43E93335` | Tier 1 | Rule 4(2), Gazette Notification G.S.R. 916(E) | `VERIFIED` (Historical) |
| `PO_SCSS` | `max_deposit_limit` | ₹30,00,000 | 2023-04-01 | Open-Ended (`NULL`) | `DOC_DB9C2B4B826A5F91` | Tier 1 | Rule 2, Gazette Notification G.S.R. 240(E) | `VERIFIED` (Current) |
| `PO_SCSS` | `maturity_tenure_years` | 5 Years | 2019-12-12 | Open-Ended (`NULL`) | `DOC_ADC0F9BF43E93335` | Tier 1 | Rule 7(1), Gazette Notification G.S.R. 916(E) | `VERIFIED` |
| `PO_SCSS` | `extension_tenure_years`| 3 Years | 2019-12-12 | Open-Ended (`NULL`) | `DOC_ADC0F9BF43E93335` | Tier 1 | Rule 7(2), Gazette Notification G.S.R. 916(E) | `VERIFIED` |
| `PO_SCSS` | `interest_rate_nominal` | 8.2% (Paid Quarterly) | 2023-10-01 | Open-Ended (`NULL`) | `DOC_E30801F65455F489`, `DOC_4A0B38AE77128315` | Tier 1 | Table Item No. 7, Page 1, OM F.No. 1/4/2019-NS dated 29.12.2023 & OM dated 08.03.2024 | `VERIFIED` (Current) |
| `PO_SCSS` | `RULE_SCSS_AGE_ELIGIBILITY` | `age >= 60 OR (vrs >= 55) OR (defense >= 50)` | 2019-12-12 | Open-Ended (`NULL`) | `DOC_ADC0F9BF43E93335` | Tier 1 | Rule 3(1), Gazette Notification G.S.R. 916(E) | `VERIFIED` |
| `PO_SCSS` | `tax_deduction_80c_eligible` | `True` (Deduction up to ₹1.5L) | 2019-12-12 | Open-Ended (`NULL`) | `DOC_1A7089D3727B1871` | Tier 2 | Section 2(i), POSB Tax Compendium Guidelines & Sec 80C IT Act | `VERIFIED` |

---

## 4. Pending & Unverified Source Tracking (Explicit Transparency)

In compliance with Phase 1 Step 3B mandates, facts without an authoritative gazetted document on disk are **not fabricated, interpolated, or guessed**. They are explicitly flagged:

| Scheme | Dimension / Fact | Candidate Value | Claimed Period | Status | Audit Justification | Action Required |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PO_SSA` | `interest_rate_nominal` | 8.5% (Speculative) | 2027-04-01 | `SOURCE_ACCESS_PENDING` | Future financial year notification has not yet been notified by the Ministry of Finance. | Quarantine in `staged_policy_proposals`; await official Gazette order. |
| `PO_SCSS` | `defense_disability_concession` | Ambiguous | Any | `UNVERIFIED_SOURCE` | Complex armed forces disability pension exceptions cited on secondary blogs lack official GSR citation in cold storage. | Flagged `UNVERIFIED`; recommendation engine must `ABSTAIN_ESCALATE` if encountered. |

---

## 5. Traceability Architecture (Audit Pathway)

This matrix establishes an unbroken chain of statutory evidence:

$$\text{Citizen Recommendation} \longrightarrow \text{Policy Fact} \longrightarrow \text{Temporal Slice } [T_1, T_2) \longrightarrow \text{Source Document} \longrightarrow \text{SHA-256 Checksum} \longrightarrow \text{Gazette Clause}$$

**Example Audit Verification:**
1. A senior citizen is advised in May 2024 that their maximum deposit limit is **₹30,00,000**.
2. Query targets `PO_SCSS:max_deposit_limit` as of `2024-05-01`.
3. Evaluator retrieves record valid for $[2023-04-01, \infty)$.
4. Record traces to `source_document_id = DOC_DB9C2B4B826A5F91`.
5. Checksum is verified against file on disk: `db9c2b4b826a5f91fa7d891947583966c7f9ab15bf54ce0be77f2418b4e5c4bd`.
6. Source authority confirms **Ministry of Finance (Department of Economic Affairs)**, Gazette Notification **G.S.R. 240(E)** dated 31st March, 2023, Rule 2.
