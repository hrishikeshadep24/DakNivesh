# Phase 1: Policy Engine Research Notes & Theoretical Grounding

**Project:** Dak Nivesh  
**Milestone:** Phase 1 Step 2 — Initial Policy Knowledge Base & Temporal Policy Engine  
**Focus:** Grounded Policy Representation, Epistemic Uncertainty, and Safe Deterministic Advisory  

---

## 1. Research Problem Context

Automated financial advisory systems (robo-advisors) predominantly target market-linked equity and mutual fund products. Public-sector small savings, postal pensions, and statutory insurance schemes—such as those administered by the Department of Posts and Ministry of Finance in India—present distinct challenges that commercial recommendation systems are ill-equipped to handle:

1. **High Consequence of Error for Low-Income Demographics:** Small-scale rural savers, senior citizens, and daily-wage earners rely on sovereign guaranteed schemes for basic social security. Inaccurate advice (e.g., forfeiting interest due to premature closure or exceeding statutory deposit ceilings) directly impairs vulnerable households.
2. **Asynchronous Statutory Volatility:** Government small savings rates and operational guidelines do not change on an open continuous market; they change via discontinuous statutory orders, executive circulars, and quarterly notifications.
3. **Pervasive Generative Hallucination:** Standard generative AI models routinely hallucinate non-existent deposit interest rates or conflate legacy tax rules with recent Finance Act amendments when asked about Indian postal schemes.

---

## 2. Theoretical Framing of the Architecture

The architecture developed in Phase 1 Step 2 addresses these challenges through established computer science and knowledge engineering paradigms:

### 2.1 Bi-Temporal Epistemic Grounding
By adapting the classic Bitemporal Data Model (Snodgrass & Jensen, 1999) to public administrative policy, the knowledge layer separates:
- **Valid Time:** The real-world window during which an interest rate or rule was legally in force.
- **Transaction Time:** The system timestamp of when the knowledge base recorded the verified evidence.

*Research Implication:* This provides a deterministic basis for **counterfactual policy evaluation**—enabling researchers to assess how changes in small savings regulations (such as the SCSS ceiling expansion in Union Budget 2023) theoretically altered household portfolio suitability over historical horizons.

### 2.2 Kleene Three-Valued Logic for Responsible Incompleteness
Generic decision systems rely on the Closed World Assumption (CWA), treating unstated facts as false. In citizen eligibility screening, CWA causes premature rejections.

By formalizing eligibility condition evaluation under **Kleene Three-Valued Logic** ($\{\text{TRUE}, \text{FALSE}, \text{UNKNOWN}\}$):
- Unspecified citizen inputs do not fail eligibility; they yield `UNKNOWN`.
- The system isolates the precise set of `missing_attributes` responsible for the uncertainty.
- This creates the mathematical foundation for the conversational `ASK` state, enabling minimal, non-fatiguing clarification dialogues with rural citizens.

### 2.3 Epistemic vs. Aleatoric Uncertainty Disentanglement
A core contribution of the Dak Nivesh design is the structural disentanglement of three distinct uncertainty categories:
1. **Policy Uncertainty (Epistemic / Institutional):** The state of knowledge in the statutory base is incomplete, unverified, or in active conflict across official sources. The only safe behavior is to **abstain and escalate** to human postmasters.
2. **User-Information Uncertainty (Epistemic / Observational):** The citizen's situation is partially observed. The safe behavior is **targeted inquiry (`ASK`)**.
3. **Suitability Uncertainty (Preferential / Multi-Objective):** The citizen qualifies for multiple schemes, but liquidity and tenure trade-offs exist. The appropriate behavior is **transparent trade-off presentation**.

---

## 3. Methodological Limitations & Realistic Scope

To ensure academic and engineering rigor, the following limitations are explicitly recognized:

1. **Not Real-Time Machine Learning:** The policy retrieval and rule evaluation engine is purely deterministic and deductive. Machine learning is deliberately excluded from the verified policy knowledge store to guarantee mathematical auditability.
2. **Synthetic Validation in Prototype Phase:** In Phase 1 Step 2, the engine is validated against synthetic policy fixtures. Real government Gazette notifications and circulars will be integrated systematically during Phase 1 Step 3 and subsequent data collection milestones.
3. **Admin Verification vs. Field Production:** The current verification workflow is tailored for researcher/developer validation via local CLI scripts. Transitioning to production deployment will require field validation with postal staff (Gramin Dak Sevaks and Branch Postmasters).

---

## 4. References & Conceptual Foundations

- Snodgrass, R. T., & Jensen, C. S. (1999). *Developing Time-Oriented Database Applications in SQL*. Morgan Kaufmann.
- Kleene, S. C. (1952). *Introduction to Metamathematics*. North-Holland.
- Government Savings Promotion Act, 1873 (as amended by the Finance Act, 2018).
- Post Office Savings Bank Manual (Volume I & II), Department of Posts, Ministry of Communications, Government of India.
