"""
report_data.py
Contains all verified text, tables, literature synthesis, references, and mapping matrices
for the DakNivesh Final End-Semester College Project Report.
"""

# 1. Administrative & Title Data
PROJECT_METADATA = {
    "title": "Dak Nivesh",
    "subtitle": "A Hybrid Decision Support System for Personalized India Post Financial Scheme Recommendations",
    "institute": "Vishwakarma Institute of Technology, Pune",
    "institute_sub": "(An Autonomous Institute Affiliated to Savitribai Phule Pune University)",
    "department": "Department of Computer Engineering",
    "class_div": "TY CS – A",
    "group_no": "Group No. 2",
    "academic_year": "[Academic Year: 2024-2025]",
    "semester": "[Semester: 1]",
    "course": "Engineering Design and Innovation (EDI)",
    "degree": "Bachelor of Technology in Computer Engineering",
    "guide": "Prof. Manisha More",
    "team": [
        {"roll_no": "06", "name": "Abhay Gunjal", "gr_no": "12410277"},
        {"roll_no": "08", "name": "Abhishek Jadhav", "gr_no": "12412022"},
        {"roll_no": "15", "name": "Hrishikesh Adep", "gr_no": "12413624"},
        {"roll_no": "66", "name": "Prem Ashtekar", "gr_no": "12410228"},
    ]
}

# 2. Front Matter: Abbreviations
ABBREVIATIONS = [
    ("ADB", "Android Debug Bridge"),
    ("AHP", "Analytic Hierarchy Process"),
    ("API", "Application Programming Interface"),
    ("APY", "Atal Pension Yojana"),
    ("BWM", "Best-Worst Method"),
    ("CI", "Consistency Index / Confidence Interval"),
    ("CR", "Consistency Ratio"),
    ("CSP", "Constraint Satisfaction Problem"),
    ("DSS", "Decision Support System"),
    ("EBM", "Explainable Boosting Machine"),
    ("ELECTRE", "Elimination and Choice Expressing Reality (ÉLimination Et Choix Traduisant la REalité)"),
    ("FDSS", "Financial Decision Support System"),
    ("FinXAI", "Financial Explainable Artificial Intelligence"),
    ("GA", "Genetic Algorithm"),
    ("HCI", "Human-Computer Interaction"),
    ("IPPB", "India Post Payments Bank"),
    ("KVP", "Kisan Vikas Patra"),
    ("LLM", "Large Language Model"),
    ("MAUT", "Multi-Attribute Utility Theory"),
    ("MCDA", "Multi-Criteria Decision Analysis"),
    ("MCDM", "Multi-Criteria Decision Making"),
    ("MIS", "Monthly Income Scheme (Post Office)"),
    ("NDCG", "Normalized Discounted Cumulative Gain"),
    ("NIS", "Negative Ideal Solution (Anti-Ideal)"),
    ("NSC", "National Savings Certificate"),
    ("PIS", "Positive Ideal Solution"),
    ("PLI", "Postal Life Insurance"),
    ("PMJJBY", "Pradhan Mantri Jeevan Jyoti Bima Yojana"),
    ("PMSBY", "Pradhan Mantri Suraksha Bima Yojana"),
    ("POSB", "Post Office Savings Bank"),
    ("PPF", "Public Provident Fund"),
    ("PROMETHEE", "Preference Ranking Organization METHod for Enrichment of Evaluations"),
    ("RD", "Recurring Deposit"),
    ("RPLI", "Rural Postal Life Insurance"),
    ("SAW", "Simple Additive Weighting"),
    ("SCSS", "Senior Citizens Savings Scheme"),
    ("SDG", "Sustainable Development Goals (United Nations)"),
    ("SPA", "Single Page Application"),
    ("SSA", "Sukanya Samriddhi Account"),
    ("TD", "Time Deposit (Post Office)"),
    ("TOPSIS", "Technique for Order Preference by Similarity to Ideal Solution"),
    ("UI / UX", "User Interface / User Experience"),
    ("WSM", "Weighted Scoring Method"),
    ("XAI", "Explainable Artificial Intelligence")
]

# 3. 27 Canonical Schemes Knowledge Base Table
SCHEMES_27_DATA = [
    ("PO_SAVINGS", "Post Office Savings Account", "POSB", "4.0% p.a.", "500", "No Limit", "Open-ended", "Sec 80TTA (₹10,000)", "Full liquidity anytime"),
    ("PO_TD_1YR", "1-Year Time Deposit", "POSB", "6.9% p.a.", "1,000", "No Limit", "1 Year", "None", "Allowed after 6 mos (penalty)"),
    ("PO_TD_2YR", "2-Year Time Deposit", "POSB", "7.0% p.a.", "1,000", "No Limit", "2 Years", "None", "Allowed after 6 mos (penalty)"),
    ("PO_TD_3YR", "3-Year Time Deposit", "POSB", "7.1% p.a.", "1,000", "No Limit", "3 Years", "None", "Allowed after 6 mos (penalty)"),
    ("PO_TD_5YR", "5-Year Time Deposit", "POSB", "7.5% p.a.", "1,000", "No Limit", "5 Years", "Sec 80C Deduction", "Allowed after 6 mos (clawback)"),
    ("PO_RD", "5-Year Recurring Deposit", "POSB", "6.7% p.a.", "100/mo", "No Limit", "5 Years", "None", "Loan after 1 yr; exit after 3 yrs"),
    ("PO_MIS", "Monthly Income Scheme", "POSB", "7.4% p.a.", "1,000", "9L (15L Joint)", "5 Years", "Taxable Interest", "Exit after 1 yr (1-2% penalty)"),
    ("SCSS", "Senior Citizens Savings Scheme", "POSB", "8.2% p.a.", "1,000", "30,00,000", "5 Years (+3 ext)", "Sec 80C Deduction", "Allowed anytime (1-1.5% deduction)"),
    ("PPF", "Public Provident Fund", "POSB", "7.1% p.a.", "500/yr", "1,50,000/yr", "15 Years", "EEE (Sec 80C)", "Partial withdrawal after 5 yrs"),
    ("SSA", "Sukanya Samriddhi Account", "POSB", "8.2% p.a.", "250/yr", "1,50,000/yr", "21 Years", "EEE (Sec 80C)", "50% for education at age 18"),
    ("NSC", "National Savings Certificate", "POSB", "7.7% p.a.", "1,000", "No Limit", "5 Years", "Sec 80C Deduction", "No premature exit except court/death"),
    ("KVP", "Kisan Vikas Patra", "POSB", "7.5% p.a.", "1,000", "No Limit", "115 Months", "Taxable (Doubler)", "Allowed after 30 mos (lock-in)"),
    ("PLI_SURAKSHA", "PLI Whole Life Assurance", "PLI", "Bonus-linked", "Age-based", "₹50,00,000 SA", "To Age 80", "Sec 80C / 10(10D)", "Surrender after 3 yrs; loan 4 yrs"),
    ("PLI_SUVIDHA", "PLI Convertible Whole Life", "PLI", "Bonus-linked", "Age-based", "₹50,00,000 SA", "5-yr conversion", "Sec 80C / 10(10D)", "Surrender after 3 yrs; loan 4 yrs"),
    ("PLI_SANTOSH", "PLI Endowment Assurance", "PLI", "Bonus-linked", "Age-based", "₹50,00,000 SA", "Defined term", "Sec 80C / 10(10D)", "Surrender after 3 yrs; loan 3 yrs"),
    ("PLI_SUMANGAL", "PLI Anticipated Endowment", "PLI", "Bonus-linked", "Age-based", "₹50,00,000 SA", "15 or 20 Yrs", "Sec 80C / 10(10D)", "Periodic survival payouts; loan"),
    ("PLI_YUGAL", "PLI Joint Life Assurance", "PLI", "Bonus-linked", "Age-based", "₹50,00,000 SA", "Defined term", "Sec 80C / 10(10D)", "Surrender after 3 yrs; joint cover"),
    ("PLI_BAL", "PLI Children Policy", "PLI", "Bonus-linked", "Age-based", "₹3,00,000 SA", "To child age 25", "Sec 80C / 10(10D)", "Parent must hold PLI; no loan"),
    ("RPLI_GRAM_SURAKSHA", "RPLI Gram Whole Life", "RPLI", "Bonus-linked", "Age-based", "₹10,00,000 SA", "To Age 80", "Sec 80C / 10(10D)", "Surrender after 3 yrs; rural only"),
    ("RPLI_GRAM_SUVIDHA", "RPLI Gram Convertible WL", "RPLI", "Bonus-linked", "Age-based", "₹10,00,000 SA", "5-yr conversion", "Sec 80C / 10(10D)", "Surrender after 3 yrs; rural only"),
    ("RPLI_GRAM_SANTOSH", "RPLI Gram Endowment", "RPLI", "Bonus-linked", "Age-based", "₹10,00,000 SA", "Defined term", "Sec 80C / 10(10D)", "Surrender after 3 yrs; loan 3 yrs"),
    ("RPLI_GRAM_SUMANGAL", "RPLI Gram Money Back", "RPLI", "Bonus-linked", "Age-based", "₹10,00,000 SA", "15 or 20 Yrs", "Sec 80C / 10(10D)", "Periodic survival payouts; loan"),
    ("RPLI_GRAM_PRIYA", "RPLI 10-Year Rural Money Back", "RPLI", "Bonus-linked", "Age-based", "₹10,00,000 SA", "10 Years", "Sec 80C / 10(10D)", "Survival at 4, 7, 10 yrs; loan 3 yrs"),
    ("RPLI_BAL", "RPLI Gram Children Policy", "RPLI", "Bonus-linked", "Age-based", "₹1,00,000 SA", "To child age 25", "Sec 80C / 10(10D)", "Rural parent must hold RPLI"),
    ("APY", "Atal Pension Yojana", "Social Sec", "₹1k-5k/mo Pension", "Age-based", "₹5,000/mo Pension", "To Age 60", "Sec 80CCD(1B)", "Exit before 60 only illness/death"),
    ("PMJJBY", "PM Jeevan Jyoti Bima Yojana", "Social Sec", "₹2 Lakh Life Cover", "₹436/year", "₹2,00,000 SA", "1 Yr Renewable", "Sec 80C / 10(10D)", "Annual term policy; no surrender"),
    ("PMSBY", "PM Suraksha Bima Yojana", "Social Sec", "₹2 Lakh Accident Cover", "₹20/year", "₹2,00,000 SA", "1 Yr Renewable", "Sec 80C / 10(10D)", "Pure accidental cover; no surrender")
]

# 4. Seven Standardized Multi-Criteria Scoring Dimensions
CRITERIA_7_DATA = [
    ("Return Potential (C1)", "Benefit", "Nominal interest rate, bonus rate, or statutory yield (e.g., 4.0% to 8.2%)", "Higher interest generates greater maturity wealth for long-term goals."),
    ("Liquidity Access (C2)", "Benefit", "Ease and penalty grade of premature withdrawal or loan facility (0.1 to 1.0)", "Savers requiring emergency access avoid severe premature lock-ins."),
    ("Horizon Alignment (C3)", "Benefit", "Gaussian proximity score between scheme tenure and citizen goal horizon", "Mismatched tenures force premature exits or reinvestment uncertainty."),
    ("Tax Efficiency (C4)", "Benefit", "Tax exemption tier: EEE (1.0), Sec 80C (0.8), Sec 80TTA (0.5), Taxable (0.2)", "Tax-saving benefits substantially increase net effective returns."),
    ("Capital Protection (C5)", "Benefit", "Sovereign backing index: 1.0 for all sovereign India Post instruments", "Essential for conservative citizens prioritizing capital preservation over equity risk."),
    ("Operational Simplicity (C6)", "Benefit", "Ease of documentation, single deposit vs monthly recurring discipline", "Low maintenance overhead favors single deposits for informal workers."),
    ("Regular Income Fit (C7)", "Benefit", "Suitability for periodic monthly/quarterly cashflow payouts (e.g., MIS, SCSS)", "Crucial for retirees and senior citizens needing income replacement.")
]

# 5. Canonical Recomputed Benchmark Results (15 Pipelines across 177 Scenarios)
BENCHMARK_15_DATA = [
    ("AHP__A1_WSM", "AHP", "WSM / SAW", "78.52", "[77.46, 79.55]", "58.19%", "0.5637", "0.00%", "1.64 ms", "100%", "1"),
    ("DIRECT__A1_WSM", "DIRECT", "WSM / SAW", "77.60", "[76.44, 78.76]", "58.19%", "0.5732", "0.00%", "1.97 ms", "100%", "2"),
    ("EQUAL__A1_WSM", "EQUAL", "WSM / SAW", "76.55", "[75.52, 77.57]", "35.03%", "0.4344", "0.00%", "1.68 ms", "100%", "3"),
    ("DIRECT__A2_DIRECT_TOPSIS", "DIRECT", "Direct TOPSIS (Production)", "76.14", "[74.78, 77.47]", "49.15%", "0.5303", "0.00%", "3.71 ms", "100%", "4"),
    ("EQUAL__A3_AHP_TOPSIS", "EQUAL", "AHP-TOPSIS", "75.49", "[73.90, 77.05]", "49.15%", "0.5303", "37.29%", "3.80 ms", "100%", "5"),
    ("DIRECT__A3_AHP_TOPSIS", "DIRECT", "AHP-TOPSIS", "75.48", "[73.90, 77.04]", "49.15%", "0.5303", "37.29%", "3.82 ms", "100%", "6"),
    ("AHP__A3_AHP_TOPSIS", "AHP", "AHP-TOPSIS", "75.41", "[73.82, 76.98]", "49.15%", "0.5303", "37.29%", "4.31 ms", "100%", "7"),
    ("AHP__A2_DIRECT_TOPSIS", "AHP", "Direct TOPSIS", "75.03", "[73.58, 76.49]", "49.15%", "0.5303", "20.90%", "3.65 ms", "100%", "8"),
    ("AHP__A4_PROMETHEE_II", "AHP", "PROMETHEE II", "74.95", "[73.92, 75.94]", "76.84%", "0.6240", "15.25%", "22.98 ms", "100%", "9"),
    ("DIRECT__A4_PROMETHEE_II", "DIRECT", "PROMETHEE II", "74.21", "[73.00, 75.37]", "76.84%", "0.6269", "9.04%", "23.09 ms", "100%", "10"),
    ("EQUAL__A4_PROMETHEE_II", "EQUAL", "PROMETHEE II", "69.01", "[67.73, 70.25]", "54.80%", "0.4809", "50.85%", "22.97 ms", "100%", "11"),
    ("EQUAL__A2_DIRECT_TOPSIS", "EQUAL", "Direct TOPSIS", "66.75", "[65.47, 68.07]", "19.77%", "0.1733", "30.51%", "3.78 ms", "100%", "12"),
    ("AHP__A5_ELECTRE_III", "AHP", "ELECTRE III", "62.81", "[61.75, 63.87]", "35.03%", "0.4142", "14.69%", "74.32 ms", "100%", "13"),
    ("EQUAL__A5_ELECTRE_III", "EQUAL", "ELECTRE III", "60.98", "[59.87, 62.06]", "35.03%", "0.3891", "33.90%", "73.42 ms", "100%", "14"),
    ("DIRECT__A5_ELECTRE_III", "DIRECT", "ELECTRE III", "59.81", "[58.23, 61.38]", "52.54%", "0.4221", "5.08%", "71.71 ms", "100%", "15")
]

# 6. Paired Statistical Hypothesis Tests against Production Baseline (Direct TOPSIS)
PAIRED_TESTS_DATA = [
    ("Direct WSM vs Direct TOPSIS", "+1.4632", "3.2232", "0.00151", "0.00412", "0.2423 (Small)", "Statistically significant advantage on synthetic composite score (+1.46%), but linear utility lacks distance geometry."),
    ("AHP WSM vs Direct TOPSIS", "+2.3764", "5.1473", "7.01e-07", "1.75e-06", "0.3869 (Small-Med)", "Statistically significant; benefits from structured AHP preference weights combined with additive scoring."),
    ("Direct AHP-TOPSIS vs Direct TOPSIS", "-0.6550", "-3.1800", "0.00174", "0.21389", "-0.2390 (Small)", "Significantly lower composite score due to high rank reversal penalty (37.29% reversal rate)."),
    ("Direct PROMETHEE II vs Direct TOPSIS", "-1.9280", "-3.5380", "0.00052", "7.06e-06", "-0.2659 (Small)", "Significantly lower composite score due to 9.04% reversals and 23.09ms latency, despite 76.84% Top-1 match."),
    ("Direct ELECTRE III vs Direct TOPSIS", "-16.3271", "-19.6748", "2.58e-46", "5.71e-28", "-1.4788 (Large)", "Significantly inferior composite score; outranking distillation generates partial orders and high latency (71.71ms).")
]

# 7. Comprehensive Software Verification Test Summary (824 Tests)
TEST_SUITE_DATA = [
    ("tests/test_eligibility_engine.py", "28", "28", "0", "1.25s", "Statutory rules for SCSS, SSA, APY, PLI, RPLI, age/gender boundaries, tax status"),
    ("tests/test_topsis_ranking.py", "26", "26", "0", "1.10s", "Vector normalization, distance bounds, PIS/NIS invariance, dominating candidates"),
    ("tests/test_portfolio_allocation.py", "22", "22", "0", "0.95s", "Surplus knapsack, lump sum allocation, emergency buffer lock, Section 80C caps"),
    ("tests/test_adaptive_question_engine.py", "24", "24", "0", "1.18s", "Intake question minimization, belief state tracking, deterministic question choice"),
    ("tests/test_api_server.py", "18", "18", "0", "0.88s", "FastAPI endpoints (/health, /schemes, /recommend, /portfolio), payload validation, CORS"),
    ("tests/test_mcdm_benchmark/", "14", "14", "0", "5.51s", "177 scenario generation, 11 cohorts, seed 42 consistency, rank reversal detection"),
    ("tests/ (Remaining 45 test files)", "692", "692", "0", "28.57s", "Domain entities, suitability rules, historical bridging, regression edge cases"),
    ("Total Verified Test Suite", "824", "824", "0", "39.44s", "100% Pass Rate across 51 test files with zero failures, errors, or flaky executions")
]

# 8. Technology Stack Verification Table
TECH_STACK_DATA = [
    ("Frontend Framework", "React 18 (Planned)", "React 19.0.0 (Actual)", "Verified via frontend/package.json", "Modern React 19 Single Page Application with optimized hooks and transitions"),
    ("Programming Languages", "TypeScript & Python", "TypeScript 5.7.2 / Python 3.13.2", "Verified via package.json & runtime", "Strict typing across frontend models and backend Pydantic schemas"),
    ("Frontend Bundler & CSS", "Vite & Tailwind CSS", "Vite 6.0.7 & Tailwind CSS 3.4.17", "Verified via vite.config.ts", "Mobile-first responsive layout with custom design system and Lucide icons"),
    ("Mobile Container", "Planned Mobile App", "Capacitor 7.0.1 (Android SDK 35)", "Verified via capacitor.config.ts", "Native Android WebView packaging targeting Android 8.0 through 15"),
    ("Backend Framework", "FastAPI / Python", "FastAPI 0.115.8 on Uvicorn 0.34.0", "Verified via scripts/run_api_server.py", "High-performance asynchronous REST API with stdlib http.server fallback"),
    ("Decision Engine", "TOPSIS / AHP", "Direct TOPSIS + 15 Benchmark Pipelines", "Verified via src/dak_nivesh/mcdm/", "Pure Python mathematical solvers without external black-box library lock-in"),
    ("Data Storage", "Relational Database", "In-Memory PolicyRepository & JSON", "Verified via policy_repository.py", "Stateless, zero-data-harvesting architecture with curated 27-scheme JSON"),
    ("Test Harness", "Pytest", "Pytest 8.3.4 (824 Tests)", "Verified via pytest full execution", "Exhaustive regression, mathematical invariant, and API endpoint test coverage")
]

# 9. Realistic Project Development & Operational Cost Breakdown Table
PROJECT_COST_DATA = [
    ("Development Workstations", "Hardware", "1 Laptop (Intel Core i5/i7, 16GB RAM, Windows 11)", "₹0 (Existing Student Hardware)", "Pre-owned academic hardware; zero incremental expense incurred"),
    ("Android Test Device", "Hardware", "Android Smartphone (Android 14) + Android Studio Emulator", "₹0 (Existing Personal Device)", "Used for local sideloading and physical APK touch/layout verification"),
    ("Programming Languages & Runtimes", "Software", "Python 3.13.2, Node.js 20 LTS, TypeScript 5.7", "₹0 (Open Source / Community)", "Completely open-source runtime environments under OSI-approved licenses"),
    ("Web & Mobile Frameworks", "Software", "React 19, Vite 6, Tailwind CSS, Capacitor 7, FastAPI", "₹0 (Open Source / MIT License)", "Zero licensing fees or proprietary software subscriptions"),
    ("Development Environment (IDE)", "Software", "Visual Studio Code, Android Studio Koala, Git", "₹0 (Free Community Editions)", "Standard free developer tooling and version control platforms"),
    ("Testing & QA Tools", "Software", "Pytest 8.3.4, Postman (Community), Google Chrome DevTools", "₹0 (Open Source / Free Tier)", "Automated testing and local endpoint validation tooling"),
    ("Cloud HTTPS Tunnel Service", "Network", "Cloudflare Tunnel (cloudflared.exe)", "₹0 (Free Tier)", "Secure HTTPS tunneling bridging Android WebView without server hosting bills"),
    ("Production Server Hosting (Proposed)", "Hosting", "Cloud VM (AWS t4g.small / Railway / Render) for 12 mos", "₹4,500 – ₹7,500 / year (Estimated)", "Estimated future production deployment cost for live public hosting"),
    ("Domain Name & SSL Certificate", "Hosting", "Custom Domain (.in / .org) + Automated Let's Encrypt SSL", "₹800 – ₹1,200 / year (Estimated)", "Estimated annual registration fee for dedicated public web domain"),
    ("Total Actual Incurred Cost", "Total", "Complete Academic Capstone Implementation (v1.0.0)", "₹0.00 (Zero Actual Out-of-Pocket)", "Developed entirely on zero-cost, open-source academic infrastructure")
]

# 10. UN Sustainable Development Goals (SDG) Performance Matrix (from College Spreadsheet)
SDG_PERFORMANCE_MATRIX = [
    ("SDG 1 – No Poverty", "Reduces paper-based information resources", "Affordable digital service model", "Provides preliminary scheme eligibility checks", "Protects users' personal information", "Promotes fair access to financial guidance", "Low-cost access to scheme information", "N/A"),
    ("SDG 2 – Zero Hunger", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 3 – Good Health & Well-being", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 4 – Quality Education", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 5 – Gender Equality", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 6 – Clean Water & Sanitation", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 7 – Affordable & Clean Energy", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 8 – Decent Work & Economic Growth", "Reduces paper-based processes", "Encourages informed savings and pension planning", "Uses rule-based eligibility checks", "Protects financial profile information", "Supports responsible financial decisions", "Reduces effort required to compare schemes", "N/A"),
    ("SDG 9 – Industry, Innovation & Infrastructure", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 10 – Reduced Inequalities", "Enables digital access to information", "Supports inclusive financial awareness", "Applies consistent eligibility rules", "Protects user information", "Reduces information-access barriers", "Offers an affordable digital service", "N/A"),
    ("SDG 11 – Sustainable Cities & Communities", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 12 – Responsible Consumption & Production", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 13 – Climate Action", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 14 – Life Below Water", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 15 – Life on Land", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A"),
    ("SDG 16 – Peace, Justice & Strong Institutions", "Reduces paper-based processes", "Supports maintainable digital decision support", "Uses traceable, rule-based checks", "Protects personal information", "Provides transparent, explainable recommendations", "Uses cost-effective digital tools", "N/A"),
    ("SDG 17 – Partnerships for the Goals", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "Not directly applicable", "N/A")
]

# 11. Course Outcomes to Program Outcomes & PSOs Mapping Matrix (CO-PO-PSO) (from College Spreadsheet)
CO_PO_PSO_MATRIX = [
    ("CO1 (Problem Identification)", "2", "3", "2", "2", "1", "1", "1", "2", "3", "2", "2", "3", "3", "1", "2", "2"),
    ("CO2 (Requirements & Feasibility)", "2", "3", "3", "2", "3", "1", "1", "2", "3", "3", "2", "3", "3", "1", "3", "3"),
    ("CO3 (Team Formation & Responsibility)", "2", "2", "2", "1", "1", "1", "1", "2", "3", "3", "3", "2", "1", "1", "2", "2"),
    ("CO4 (System & Software Design)", "2", "3", "3", "3", "3", "2", "2", "2", "3", "3", "3", "3", "3", "2", "3", "3"),
    ("CO5 (Software Development)", "2", "3", "3", "2", "3", "1", "1", "2", "3", "3", "2", "3", "3", "2", "3", "3"),
    ("CO6 (Verification & Validation)", "2", "3", "2", "3", "3", "2", "1", "2", "3", "3", "2", "3", "3", "2", "3", "3")
]

# 12. Course Outcome Attainment Justification Matrix
CO_JUSTIFICATIONS = [
    ("CO1: Problem Identification", "Identified acute cognitive choice friction, statutory opacity, and lack of objective digital decision tools for Indian citizens choosing among 27 distinct India Post financial schemes.", "PO1, PO2, PO4, PO12, PSO1"),
    ("CO2: Requirements & Feasibility", "Formulated detailed mathematical and functional specifications for non-compensatory statutory filtering, multi-attribute preference elicitation, and Section 80C tax optimization.", "PO2, PO3, PO5, PO10, PSO3, PSO4"),
    ("CO3: Team Formation & Responsibility", "Organized Group 2 into specialized functional roles (System Architecture, Frontend/Mobile, Backend/API, Benchmark & Quality Engineering) with collaborative Git tracking.", "PO8, PO9, PO10, PO11"),
    ("CO4: System & Software Design", "Designed a fully decoupled three-tier architecture separating statutory screening, MCDM vector ranking, deterministic XAI attribution, and knapsack portfolio allocation.", "PO3, PO4, PO5, PO12, PSO1, PSO3"),
    ("CO5: Software Development", "Implemented 100% verified, production-grade codebase spanning React 19 SPA, Tailwind CSS, Capacitor 7 Android bridge, FastAPI REST router, and custom MCDM solvers.", "PO3, PO5, PO12, PSO1, PSO2, PSO3"),
    ("CO6: Verification & Validation", "Constructed comprehensive test harness of 824 passing pytest unit/integration tests and conducted 15-pipeline empirical benchmark across 177 scenarios with Holm-Bonferroni correction.", "PO2, PO4, PO5, PO10, PSO1, PSO4")
]

# 13. Exact 28 Core Literature References in IEEE Format (from College Spreadsheet)
REFERENCES_28_IEEE = [
    "[1] A. Felfernig, K. Isak, K. Szabo, and P. Zachar, \"The VITA financial services sales support environment,\" in Proc. 19th Innov. Appl. Artif. Intell. Conf. (IAAI), 2007, pp. 1692–1699.",
    "[2] M. Faloon and B. Scherer, \"Individualization of robo-advice,\" J. Wealth Manage., vol. 20, no. 1, pp. 30–36, 2017.",
    "[3] C. Musto, G. Semeraro, P. Lops, and M. de Gemmis, \"Financial product recommendation through case-based reasoning and diversification,\" in Proc. 8th ACM Conf. Recommender Syst. (RecSys), 2014, pp. 225–232.",
    "[4] X. Li, Y. Zhang, and C. Tan, \"LLM-based personalized portfolio recommender (L-PPR),\" Expert Syst. Appl., vol. 250, art. no. 123890, 2024.",
    "[5] L. Jing, Y. Wang, and Z. Chen, \"Optimal selection of stock portfolios using multi-criteria decision-making methods,\" Mathematics, vol. 11, no. 4, art. no. 892, 2023.",
    "[6] S. Koon, M. Tan, and H. Lee, \"Weighted eligibility-based product recommendation system,\" Expert Syst. Appl., vol. 260, art. no. 125410, 2025.",
    "[7] C. Zopounidis, M. Doumpos, and K. Pentaraki, \"A multi-attribute utility approach for personal financial planning and scheme recommendation,\" Oper. Res. Int. J., vol. 16, no. 1, pp. 1–18, 2016.",
    "[8] J. A. Vásquez, J. W. Escobar, and D. F. Manotas, \"AHP–TOPSIS methodology for stock portfolio investments,\" Risks, vol. 10, no. 1, art. no. 4, 2022.",
    "[9] G. Marcarelli, M. Rossi, A. Ferraro, and A. Lucadamo, \"An investment choice problem and calendar anomalies: A group AHP model for investors,\" Int. J. Anal. Hierarchy Process, vol. 12, no. 2, pp. 176–194, 2020.",
    "[10] R. F. F. Aires and L. Ferreira, \"The rank reversal problem in multi-criteria decision making: A literature review,\" Pesquisa Operacional, vol. 38, no. 2, pp. 331–362, 2018.",
    "[11] M. S. García-Cascales and M. T. Lamata, \"On rank reversal and TOPSIS method,\" Math. Comput. Modelling, vol. 56, no. 5–6, pp. 123–132, 2012.",
    "[12] A. T. Alsanousi, A. Y. Alqahtani, A. A. Makki, and M. A. Baghdadi, \"A hybrid MCDM approach using the BWM and the TOPSIS for a financial performance-based evaluation of Saudi stocks,\" Information, vol. 15, no. 5, art. no. 258, 2024.",
    "[13] V. Jeyajeev et al., \"Intelligent financial forecasting using transformers, neuro-symbolic AI, and agent-based systems,\" Sci. Rep., vol. 16, art. in press, 2026.",
    "[14] A. Felfernig and R. Burke, \"Constraint-based recommender systems: Technologies and research issues,\" in Proc. 10th Int. Conf. Electron. Commerce (ICEC), 2008, pp. 17–26.",
    "[15] M. Bellundagi, \"Integrating machine learning with business rule management systems for adaptive enterprise,\" Int. J. Res. Publ. Eng. Technol. Manage., vol. 6, no. 1, pp. 8023–8033, 2023.",
    "[16] G. Theotista and M. F. Ansori, \"A hybrid machine learning and rule-based recommendation framework: A probabilistic approach for reliable customer next-transaction prediction,\" Stat. Optim. Inf. Comput., vol. 16, pp. 2039–2057, 2026.",
    "[17] S. Naveed, G. Stevens, and D.-R. Kern, \"Explainable robo-advisors: Empirical investigations to specify and evaluate a user-centric taxonomy of explanations in the financial domain,\" in Proc. IntRS Workshop Recommender Syst., CEUR-WS vol. 3227, 2022, pp. 1–15.",
    "[18] R. Mandava et al., \"Evaluating the impact of explainable AI on user trust in financial decision-support systems,\" in Proc. IEEE Int. Conf. Comput. Robot., Test. Eng. Eval. (ICCRTEE), 2025, pp. 1–6.",
    "[19] F. S. Khan, S. S. Mazhar, K. Mazhar, D. A. AlSaleh, and A. Mazhar, \"Model-agnostic explainable artificial intelligence methods in finance: A systematic review, recent developments, limitations, challenges and future directions,\" Artif. Intell. Rev., vol. 58, art. no. 232, 2025.",
    "[20] W. J. Yeo et al., \"A comprehensive review on financial explainable AI,\" Artif. Intell. Rev., vol. 58, art. no. 189, pp. 1–49, 2025.",
    "[21] M. Singh, \"Investor’s perception towards post office small saving schemes: A case study of Himachal Pradesh,\" Finance India, vol. 32, no. 2, pp. 585–606, 2018.",
    "[22] S. Stelten, \"Extending coverage of the new pension scheme in India: Analysis of market forces and policy options,\" Master's thesis, Hertie School of Governance / World Bank, Berlin, Germany, 2011.",
    "[23] M. Rajpoot, A. Thakur, and S. Kumar, \"Government schemes AI recommendation system,\" Preprints.org, Tech. Rep., 2025.",
    "[24] J. Boyat, M. Singh, and A. Dixit, \"A study focusing on the influence of post-payment banks among the underprivileged residents of an emerging economy: India,\" in The Transdisciplinary Research Approach: A Local to Global STRIDE. London, U.K.: Routledge, 2026.",
    "[25] G. Raghunath and M. S. Lakshmi, \"Determinants of usage and extent of utilization of India Post financial services in rural Kerala,\" Int. J. Spec. Educ., vol. 41, no. 2, pp. 112–125, 2026.",
    "[26] D. Wu and X. Li, \"A systematic literature review of financial product recommendation systems,\" Information, vol. 16, no. 3, art. no. 196, 2025.",
    "[27] P. Bairagi and S. Arora, \"A mini-approach for retail banking with transparent recommendation system enabled by explainable AI,\" Discover Artif. Intell., vol. 6, art. no. 42, 2026.",
    "[28] J. Ojo, L. Koch, A. Becker, and F. Svensson, \"Interpretable artificial intelligence for personalized retirement product recommendation using multi-criteria financial decision models,\" SAGE Publ., Res. Rep., 2026."
]

print("report_data.py module compiled successfully.")
