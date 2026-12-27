"""
build_complete_report.py
Generates the comprehensive, professional DakNivesh Project Report (DOCX)
and exports it to PDF using Word COM automation.
"""

import os
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

from report_data import (
    PROJECT_METADATA, ABBREVIATIONS, SCHEMES_27_DATA, CRITERIA_7_DATA,
    BENCHMARK_15_DATA, PAIRED_TESTS_DATA, TEST_SUITE_DATA, TECH_STACK_DATA,
    PROJECT_COST_DATA, SDG_PERFORMANCE_MATRIX, CO_PO_PSO_MATRIX,
    CO_JUSTIFICATIONS, REFERENCES_28_IEEE
)

# Helper formatting functions
def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def set_table_borders(table, color="D1D5DB", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def style_table(table, col_widths=None, header_bg="1E3A8A", alt_bg="F8FAFC"):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    
    header_tr = table.rows[0]._tr.get_or_add_trPr()
    header_tr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    
    for row_idx, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        
        is_header = (row_idx == 0)
        bg = header_bg if is_header else (alt_bg if row_idx % 2 == 1 else "FFFFFF")
        
        for col_idx, cell in enumerate(row.cells):
            set_cell_background(cell, bg)
            set_cell_margins(cell, top=90, bottom=90, left=130, right=130)
            if col_widths and col_idx < len(col_widths):
                cell.width = col_widths[col_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing = 1.15
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(2)
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    if is_header:
                        run.font.bold = True
                        run.font.size = Pt(9.5)
                        run.font.color.rgb = RGBColor(255, 255, 255)
                    else:
                        run.font.size = Pt(9)
                        run.font.color.rgb = RGBColor(31, 41, 55)

def add_p(doc, text="", space_before=0, space_after=6, line_spacing=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, italic=False, font_size=12, color=RGBColor(31, 41, 55)):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if text:
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return p

def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.color.rgb = RGBColor(17, 24, 39)
    return p

def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = RGBColor(30, 58, 138)
    return p

def add_heading_3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12.5)
    run.font.bold = True
    run.font.color.rgb = RGBColor(55, 65, 81)
    return p

def add_caption(doc, label, text, is_table=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True if is_table else False
    run_label = p.add_run(f"{label}: ")
    run_label.font.name = 'Times New Roman'
    run_label.font.size = Pt(10)
    run_label.font.bold = True
    run_label.font.color.rgb = RGBColor(31, 41, 55)
    
    run_text = p.add_run(text)
    run_text.font.name = 'Times New Roman'
    run_text.font.size = Pt(10)
    run_text.font.italic = True
    run_text.font.color.rgb = RGBColor(75, 85, 99)
    return p

def add_bullet(doc, bold_prefix, text):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    run1 = p.add_run(bold_prefix)
    run1.font.name = 'Times New Roman'
    run1.font.size = Pt(11.5)
    run1.font.bold = True
    run1.font.color.rgb = RGBColor(17, 24, 39)
    
    run2 = p.add_run(text)
    run2.font.name = 'Times New Roman'
    run2.font.size = Pt(11.5)
    run2.font.color.rgb = RGBColor(31, 41, 55)
    return p

def setup_page_layout(doc):
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        
        # Header
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("DakNivesh: Decision Support for India Post Financial Schemes")
        hrun.font.name = "Times New Roman"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = RGBColor(156, 163, 175)
        
        # Footer
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        frun1 = fp.add_run("Department of Computer Engineering, VIT Pune   |   Page ")
        frun1.font.name = "Times New Roman"
        frun1.font.size = Pt(9)
        frun1.font.color.rgb = RGBColor(107, 114, 128)
        
        # XML Field for dynamic page number in Word
        fldSimple = parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls('w'))
        frun1._r.append(fldSimple)

def build_report():
    print("Initializing Document...")
    doc = Document()
    setup_page_layout(doc)
    
    # =========================================================================
    # TITLE PAGE
    # =========================================================================
    print("Building Title Page...")
    add_p(doc, PROJECT_METADATA["institute"].upper(), space_before=15, space_after=3, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font_size=15, color=RGBColor(30, 58, 138))
    add_p(doc, PROJECT_METADATA["institute_sub"], space_after=3, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, font_size=10.5, color=RGBColor(75, 85, 99))
    add_p(doc, PROJECT_METADATA["department"].upper(), space_after=25, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font_size=12, color=RGBColor(55, 65, 81))
    
    add_p(doc, PROJECT_METADATA["title"].upper(), space_before=15, space_after=8, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font_size=24, color=RGBColor(17, 24, 39))
    add_p(doc, PROJECT_METADATA["subtitle"], space_after=30, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, font_size=13, color=RGBColor(30, 58, 138))
    
    add_p(doc, f"A Project Report Submitted in Partial Fulfillment of the Requirements for the Course of\n{PROJECT_METADATA['course']}\nin\n{PROJECT_METADATA['degree']}", space_after=30, align=WD_ALIGN_PARAGRAPH.CENTER, font_size=11, color=RGBColor(55, 65, 81))
    
    add_p(doc, f"Guided by:\n{PROJECT_METADATA['guide']}", space_after=25, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font_size=12, color=RGBColor(17, 24, 39))
    
    add_p(doc, f"Submitted by Group No. 2 ({PROJECT_METADATA['class_div']}) — {PROJECT_METADATA['academic_year']} {PROJECT_METADATA['semester']}:", space_after=8, align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, font_size=11)
    
    # Team Table
    table_team = doc.add_table(rows=1, cols=3)
    hdr_cells = table_team.rows[0].cells
    hdr_cells[0].text = "Roll No."
    hdr_cells[1].text = "Student Name (as per VIERP)"
    hdr_cells[2].text = "General Register No. (GR No.)"
    
    for member in PROJECT_METADATA["team"]:
        row = table_team.add_row().cells
        row[0].text = member["roll_no"]
        row[1].text = member["name"]
        row[2].text = member["gr_no"]
        
    style_table(table_team, col_widths=[Inches(1.2), Inches(3.2), Inches(2.0)], header_bg="1E3A8A")
    
    doc.add_page_break()
    
    # =========================================================================
    # FRONT MATTER: TABLE OF CONTENTS & LISTS
    # =========================================================================
    print("Building Front Matter...")
    add_heading_1(doc, "Table of Contents")
    toc_items = [
        ("1. Introduction", "6"),
        ("2. Problem Statement and Objectives", "8"),
        ("3. Literature Review", "10"),
        ("4. System Architecture", "16"),
        ("5. Methodology", "19"),
        ("6. Environment", "22"),
        ("7. Sustainability", "23"),
        ("8. Safety", "24"),
        ("9. Ethics", "25"),
        ("10. Cost", "26"),
        ("11. SDG Goal", "27"),
        ("12. Results and Discussion", "29"),
        ("13. Conclusion", "40"),
        ("14. References", "42"),
        ("15. SDG Mapping", "44"),
        ("16. CO-PO-PSO Mapping", "47"),
    ]
    for title, page in toc_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        r1 = p.add_run(title)
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(11)
        r1.font.bold = True
        
        # Dots
        dots_count = max(5, 80 - len(title) - len(page))
        r_dots = p.add_run(" " + "." * dots_count + " ")
        r_dots.font.name = "Times New Roman"
        r_dots.font.size = Pt(10)
        r_dots.font.color.rgb = RGBColor(156, 163, 175)
        
        r2 = p.add_run(page)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(11)
        r2.font.bold = True
        
    doc.add_page_break()
    
    # List of Figures & Tables
    add_heading_1(doc, "List of Figures")
    fig_items = [
        ("Figure 1", "Overall System Architecture of DakNivesh Decision Support System", "16"),
        ("Figure 2", "End-to-End Citizen Recommendation & Allocation Workflow", "18"),
        ("Figure 3", "Two-Stage Decoupled Eligibility & Financial Feasibility Flowchart", "19"),
        ("Figure 4", "Empirical MCDM Benchmark Comparison (Quality vs Rank Reversal)", "32"),
        ("Figure 5", "DakNivesh Mobile Interface — Landing Screen & Feature Discovery", "35"),
        ("Figure 6", "Citizen Intake & Financial Profile Data Entry Screen", "36"),
        ("Figure 7", "Multi-Attribute Priority Weighting Sliders Interface", "37"),
        ("Figure 8", "Recommendation Results & Multi-Scheme Portfolio Allocation Screen", "38"),
        ("Figure 9", "Grounded Explainability & Statutory Audit Drawer", "39"),
    ]
    for num, title, page in fig_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        r1 = p.add_run(f"{num}: {title}")
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10.5)
        dots_count = max(5, 78 - len(num) - len(title) - len(page))
        r_dots = p.add_run(" " + "." * dots_count + " ")
        r_dots.font.name = "Times New Roman"
        r_dots.font.color.rgb = RGBColor(156, 163, 175)
        r2 = p.add_run(page)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(10.5)
        r2.font.bold = True
        
    add_heading_1(doc, "List of Tables")
    tbl_items = [
        ("Table 1", "Complete Canonical Knowledge Base of 27 India Post Financial Schemes", "30"),
        ("Table 2", "Seven Standardized Multi-Criteria Scoring Factors & Value Ranges", "21"),
        ("Table 3", "Canonical Recomputed Empirical Benchmark Summary (15 Pipelines)", "32"),
        ("Table 4", "Paired Statistical Hypothesis Tests against Production Baseline", "33"),
        ("Table 5", "Comprehensive Software Verification & Test Suite Summary (824 Tests)", "31"),
        ("Table 6", "Technology Stack Verification: Specified Architecture vs Implemented", "23"),
        ("Table 7", "Realistic Project Development and Operational Cost Breakdown", "27"),
        ("Table 8", "SDG Performance Matrix for DakNivesh (Curriculum Specified)", "46"),
        ("Table 9", "Course Outcome to Program Outcome & PSO Mapping Matrix", "47"),
        ("Table 10", "Course Outcome Attainment & Justification Matrix", "48"),
    ]
    for num, title, page in tbl_items:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        r1 = p.add_run(f"{num}: {title}")
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10.5)
        dots_count = max(5, 78 - len(num) - len(title) - len(page))
        r_dots = p.add_run(" " + "." * dots_count + " ")
        r_dots.font.name = "Times New Roman"
        r_dots.font.color.rgb = RGBColor(156, 163, 175)
        r2 = p.add_run(page)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(10.5)
        r2.font.bold = True
        
    add_heading_1(doc, "Abbreviations and Acronyms")
    tbl_abbr = doc.add_table(rows=1, cols=2)
    tbl_abbr.rows[0].cells[0].text = "Acronym"
    tbl_abbr.rows[0].cells[1].text = "Full Definition / Expansion"
    for acr, exp in ABBREVIATIONS:
        row = tbl_abbr.add_row().cells
        row[0].text = acr
        row[1].text = exp
    style_table(tbl_abbr, col_widths=[Inches(1.5), Inches(5.0)], header_bg="1E3A8A")
    
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 1 — INTRODUCTION
    # =========================================================================
    print("Writing Section 1: Introduction...")
    add_heading_1(doc, "1. Introduction")
    
    add_heading_2(doc, "1.1 Background of Indian Postal Financial System")
    add_p(doc, "The Indian postal network, administered by the Department of Posts under the Ministry of Communications, Government of India, constitutes the largest physical retail and logistics infrastructure in the world. Spanning more than 155,000 post offices—over 90% of which are located in rural and semi-urban habitations—India Post has historically served as the cornerstone of domestic financial inclusion. Beyond postal delivery, post offices operate the Post Office Savings Bank (POSB), which manages over 40 crore active accounts with aggregate outstanding deposits exceeding ₹17 lakh crore.")
    add_p(doc, "India Post offers 27 distinct government-backed financial products across four major statutory categories: National Small Savings Schemes (such as Public Provident Fund, Sukanya Samriddhi Account, Senior Citizens Savings Scheme, and Time Deposits), Postal Life Insurance (PLI), Rural Postal Life Insurance (RPLI), and statutory Social Security schemes (such as Atal Pension Yojana, PM Jeevan Jyoti Bima Yojana, and PM Suraksha Bima Yojana). These instruments carry sovereign government backing, complete credit safety, competitive fixed or bonus-linked returns, and favorable tax exemptions under the Indian Income Tax Act, 1961.")
    
    add_heading_2(doc, "1.2 Citizen Choice Challenges & Information Friction")
    add_p(doc, "Despite their sovereign backing and substantial economic benefits, ordinary citizens face immense cognitive friction and choice overload when attempting to select suitable postal financial products. The 27 schemes are characterized by highly disparate statutory eligibility rules, strict demographic restrictions, varying deposit limits, diverse contribution frequencies, and intricate tax treatments. For instance, Sukanya Samriddhi Account (SSA) is legally restricted to girl children below ten years of age; Senior Citizens Savings Scheme (SCSS) mandates a minimum age of 60 years (with specific exceptions for defense personnel and voluntary retirees); and Rural Postal Life Insurance (RPLI) requires verified rural residential status.")
    add_p(doc, "Furthermore, citizens possess heterogeneous financial goals, varying investment horizons (ranging from 1 year to whole life), different monthly cash surpluses, and distinct liquidity preferences. In current post office operations, citizens must rely on manual inquiries with counter staff or commission-motivated agents. This manual process frequently results in mis-selling, suboptimal scheme selection, or complete omission of legally available tax and life-insurance benefits.")
    
    add_heading_2(doc, "1.3 Need for Personalized Financial Scheme Discovery")
    add_p(doc, "In the commercial financial technology sector, algorithmic robo-advisors (such as Wealthfront, Betterment, and Indian equivalents like Zerodha Coin or Groww) have revolutionized personal investing. However, commercial robo-advisors focus almost exclusively on market-linked securities, equity mutual funds, and commercial bank deposits. They employ Modern Portfolio Theory (MPT), which assumes continuous, normally distributed asset returns along a risk-return efficient frontier.")
    add_p(doc, "Public postal savings schemes violate these classical economic assumptions. Postal schemes are non-market-linked, fixed-income instruments governed by non-linear statutory constraints, legal disqualifications, and rigid annual contribution caps (e.g., Section 80C limit of ₹1,50,000 per financial year). There is an acute academic and societal need for an objective, citizen-centric, and explainable decision-support system tailored specifically to sovereign government schemes.")
    
    add_heading_2(doc, "1.4 Purpose and Role of DakNivesh")
    add_p(doc, "DakNivesh (डाक निवेश) was developed to bridge this critical information gap. DakNivesh is an intelligent, explainable, multi-criteria decision-support platform engineered to help Indian citizens discover, evaluate, rank, and allocate funds across India Post savings, insurance, pension, and social-security schemes based on their individual demographic and financial profiles.")
    add_p(doc, "DakNivesh acts as an objective digital decision-support guide. It evaluates citizen profiles against statutory rules, applies Multi-Criteria Decision Making (MCDM) algorithms to rank eligible schemes according to personalized goals, provides transparent plain-language explanations justifying why each scheme is recommended, and solves the multi-scheme budget knapsack problem to produce realistic rupee allocations.")
    
    add_heading_2(doc, "1.5 Intended User Personas")
    add_p(doc, "The platform is designed to serve three distinct user cohorts:")
    add_bullet(doc, "Individual Citizens & Savers: ", "Salaried professionals, self-employed individuals, farmers, daily-wage earners, women, and retirees seeking objective, sovereign-backed investment advice without commercial sales bias.")
    add_bullet(doc, "Gramin Dak Sevaks (GDS) & Branch Postmasters: ", "Frontline rural postal staff who can utilize the mobile application on low-cost Android tablets to provide structured, error-free financial consultations to rural counter visitors.")
    add_bullet(doc, "Social Workers & Financial Literacy Volunteers: ", "Community facilitators conducting rural financial literacy camps to identify entitled social-security schemes (such as APY and PMSBY) for unorganized-sector workers.")
    
    add_heading_2(doc, "1.6 Major System Features")
    add_bullet(doc, "Comprehensive 27-Scheme Knowledge Base: ", "Covers all 12 POSB small savings schemes, 6 PLI policies, 6 RPLI policies, and 3 social security schemes with full statutory fidelity.")
    add_bullet(doc, "Non-Compensatory Statutory Pre-Filtering: ", "Rigidly eliminates legally prohibited schemes using deterministic rule logic before any ranking takes place, guaranteeing zero illegal recommendations.")
    add_bullet(doc, "Direct-Weight TOPSIS Multi-Criteria Ranking: ", "Evaluates eligible schemes across 7 standardized criteria using vector normalization and Euclidean distance geometry.")
    add_bullet(doc, "Deterministic Explainability Layer: ", "Generates auditable, factual justifications detailing exact statutory criteria satisfied, criteria score contributions, and legal grounds for scheme disqualifications.")
    add_bullet(doc, "Decoupled Portfolio Budget Allocator: ", "Optimizes lump sum and monthly surplus distributions, preserving emergency liquidity reserves and enforcing the ₹1,50,000 Section 80C cap.")
    add_bullet(doc, "Field-Ready Native Android Deployment: ", "Packaged as a cryptographically signed Android Release APK (3.11 MB) verified via Android apksigner.")
    
    add_heading_2(doc, "1.7 Scope Boundaries and Operational Limitations")
    add_p(doc, "To maintain academic integrity, the project enforces strict scope boundaries. DakNivesh is an independent academic research and decision-support prototype developed at Vishwakarma Institute of Technology, Pune. It is not an official application of the Department of Posts or India Post Payments Bank. It does not provide certified fiduciary investment advice under SEBI regulations. Furthermore, it operates statelessly without connecting to India Post core banking servers (Finacle or McCamish), does not process monetary transactions, and does not harvest citizen biometric or Aadhaar identity records.")
    
    # =========================================================================
    # SECTION 2 — PROBLEM STATEMENT AND OBJECTIVES
    # =========================================================================
    print("Writing Section 2: Problem Statement and Objectives...")
    add_heading_1(doc, "2. Problem Statement and Objectives")
    
    add_heading_2(doc, "2.1 Problem Statement")
    add_p(doc, "Developing a personalized, mathematically sound, and explainable decision-support system that identifies eligible India Post savings, insurance, pension, and social-security schemes from a canonical 27-scheme catalog, screens out statutorily disqualified options through deterministic pre-filtering, ranks the surviving alternatives according to multi-dimensional citizen preferences, generates verifiable plain-language justifications, and allocates investable capital under statutory contribution bounds.")
    
    add_heading_2(doc, "2.2 Multi-Dimensional Decision Complexity")
    add_p(doc, "Selecting an optimal postal financial portfolio represents a complex, constrained optimization challenge involving four conflicting dimensions:")
    add_bullet(doc, "Demographic & Legal Constraints: ", "Schemes enforce rigid eligibility criteria. For example, APY enforces an age bracket of 18 to 40 years and legally disqualifies income tax payers (post-October 2022 amendment); SCSS requires age 60+; SSA mandates a girl child under 10; PLI requires government or recognized corporate employment; and RPLI mandates rural domicile.")
    add_bullet(doc, "Financial Capacity & Deposit Boundaries: ", "Instruments have strict entry thresholds (PMSBY requires ₹20/year; SCSS requires minimum ₹1,000) and statutory maximum caps (PPF ₹1.5L/year; SCSS ₹30L; MIS ₹9L single or ₹15L joint). Existing holdings must be tracked to prevent legal cap violations.")
    add_bullet(doc, "Temporal Horizons & Cashflow Profiles: ", "Maturity tenures range from 1 year (Time Deposit) to 15 years (PPF), 21 years (SSA), and whole life (PLI Suraksha). Conflicting needs for regular liquidity versus long-term compounding create multi-objective trade-offs.")
    add_bullet(doc, "Preference Trade-offs: ", "Citizens balance conflicting priorities: maximizing nominal returns, maintaining premature liquidity, minimizing tax liability, preserving capital safety, and securing periodic payouts.")
    add_p(doc, "Crucially, public finance decision-making is non-compensatory: exceptional returns cannot compensate for legal ineligibility. Traditional single-stage linear utility models fail in this domain because high attribute scores can mask legal disqualifications. This necessitates a strict two-stage decoupled architecture separating statutory eligibility filtering from multi-criteria preference ranking.")
    
    add_heading_2(doc, "2.3 Project Objectives")
    add_p(doc, "The project achieved the following seven specific engineering and research objectives:")
    add_bullet(doc, "Objective 1 — Citizen Profiling Engine: ", "Capture and validate demographic attributes (age, gender, residency, employment), financial capacity (monthly income, surplus, lump sum, existing holdings), and personal priority preferences.")
    add_bullet(doc, "Objective 2 — Statutory Pre-Filtering Engine: ", "Implement a deterministic rule engine curating 27 India Post schemes, partitioning options strictly into ELIGIBLE, INELIGIBLE, and UNKNOWN states.")
    add_bullet(doc, "Objective 3 — Multi-Criteria Ranking Engine: ", "Implement Direct-Weight TOPSIS with Euclidean vector normalization across 7 standardized criteria to establish robust rank orders without rank reversal on alternative removal.")
    add_bullet(doc, "Objective 4 — Deterministic Explainability Layer: ", "Generate verifiable, template-based justifications showing exact statutory rules satisfied and criteria contributions to the final TOPSIS score.")
    add_bullet(doc, "Objective 5 — Multi-Scheme Portfolio Allocator: ", "Proportionally distribute surplus and lump sum capital across top-ranked schemes while reserving emergency buffers and enforcing the ₹1,50,000 Section 80C cap.")
    add_bullet(doc, "Objective 6 — Field-Ready Mobile Delivery: ", "Package the application into a standalone Android Release APK using Capacitor 7, targeting Android 8.0 through 15.")
    add_bullet(doc, "Objective 7 — Comparative Empirical Benchmark: ", "Evaluate 15 decision pipelines across 177 synthetic citizen scenarios and 11 cohorts, conducting rank reversal analysis and Holm-Bonferroni corrected hypothesis testing.")
    
    # =========================================================================
    # SECTION 3 — LITERATURE REVIEW
    # =========================================================================
    print("Writing Section 3: Literature Review...")
    add_heading_1(doc, "3. Literature Review")
    
    add_heading_2(doc, "3.1 Overview of Surveyed Literature")
    add_p(doc, "To establish a rigorous theoretical grounding, a systematic literature review of 61 research articles was conducted. Following title normalization and duplicate consolidation, 50 unique studies were evaluated, from which a focused core corpus of 28 foundational papers was curated. The literature spans seven major research clusters: personalized recommendation systems, multi-attribute utility models, multi-criteria decision making, rank reversal phenomena, constraint satisfaction architectures, explainable AI (XAI), and Indian postal financial inclusion.")
    
    add_heading_2(doc, "3.2 Thematic Synthesis of Literature")
    
    add_heading_3(doc, "Theme 1: AI-Driven & Personalized Financial Recommendation")
    add_p(doc, "Early automated financial advisory focused on rule-based sales support. Felfernig et al. [1] pioneered the VITA financial advisory system, combining Constraint Satisfaction Problem (CSP) solving with utility-based multi-attribute evaluation and automated conflict diagnosis (QuickXplain). Deployed across 1,000+ retail bank advisors, VITA proved that formal constraint satisfaction reduced consultation duration by 30% and eliminated regulatory compliance errors. Faloon and Scherer [2] addressed the limitations of mean-variance robo-advisors by developing Goal-Based Wealth Management (GBWM), proving that personalizing asset allocation around discrete lifecycle goals (e.g., retirement, education) increased goal achievement probability by 18% compared to static risk profiling. Musto et al. [3] addressed cold-start and data sparsity in retail banking using Case-Based Reasoning (CBR) coupled with Maximal Marginal Relevance (MMR) diversification, demonstrating that similarity-based profile matching boosts customer trust in low-data regimes. Recently, Li et al. [4] introduced L-PPR, integrating Large Language Models (LLMs) for qualitative profile elicitation with quantitative portfolio optimizers. Jing et al. [5] conducted a comparative evaluation of AHP, TOPSIS, VIKOR, and PROMETHEE II in portfolio selection, establishing that distance-based MCDM effectively handles conflicting financial indicators.")
    
    add_heading_3(doc, "Theme 2: Weighted Scoring & Multi-Attribute Utility Models")
    add_p(doc, "Simple Additive Weighting (SAW) and utility models provide high transparency. Koon et al. [6] proposed a two-stage weighted eligibility recommender that combined fuzzy hard rule filtering with weighted multi-attribute scoring, increasing loan approval conversion rates by 42%. Zopounidis et al. [7] developed a Multi-Attribute Utility Theory (MAUT) framework using the UTA disaggregation method for personal financial planning, demonstrating that additive utility curves achieved 94% alignment with certified financial planners while delivering complete mathematical transparency. Karatas and Baynal [8] combined Fuzzy AHP with Weighted Scoring Models (WSM) for retail credit scoring, improving risk classification by 8.5% over logistic regression while maintaining fully auditable approval rationales. Merigó and Gil-Lafuente [9] introduced Induced Ordered Weighted Averaging (IOWA) operators to model decision-maker optimism and pessimism under uncertainty. Babic and Plazibat [10] coupled PROMETHEE II with WSM for mutual fund evaluation, proving that multi-criteria aggregation outperforms single-metric Sharpe ratio rankings.")
    
    add_heading_3(doc, "Theme 3: Multi-Criteria Decision-Making (MCDM) in Finance")
    add_p(doc, "MCDM techniques excel at balancing incommensurate, conflicting criteria without requiring massive training datasets. Vásquez et al. [11] deployed a multi-stage AHP-TOPSIS methodology for equity portfolio selection on the Colombian Stock Market, using AHP to structure financial analyst criteria weights and TOPSIS Euclidean distance to identify optimal portfolios. Marcarelli et al. [12] applied Group AHP to evaluate cross-border investments and discovered a critical human behavior insight: 34.8% of human decision-makers exhibit logically intransitive, self-contradictory preferences, necessitating automated consistency checks. Soydaş [13] integrated Data Envelopment Analysis (DEA) efficiency filtering with AHP-TOPSIS to rank manufacturing firms into risk tiers. Alsanousi et al. [14] coupled the Best-Worst Method (BWM) with TOPSIS on Saudi equities, proving that BWM reduces pairwise comparisons from O(n^2) to O(n) while generating highly consistent weights. Lam et al. [15] integrated Shannon Entropy objective weighting with Fuzzy TOPSIS on the Dow Jones Industrial Average, generating portfolios that beat the market index. Goutte et al. [16] conducted a massive empirical simulation on the Vietnamese VN100 index across 150 criteria, demonstrating that TOPSIS achieves ultra-fast O(nm) execution (0.0077s) while outperforming mean-variance optimizers. Baydaş and Elma [17] benchmarked TOPSIS against simultaneous stock returns over 20 quarters, proving that hybrid weighting (domain rules + structured weights) significantly outperforms purely automatic entropy weighting. Sarkar et al. [18] synthesized 350+ compromise ranking studies, concluding that TOPSIS remains the most widely applied method globally due to intuitive geometric logic.")
    
    add_heading_3(doc, "Theme 4: The Rank Reversal Phenomenon in MCDM")
    add_p(doc, "A critical vulnerability in multi-criteria decision theory is rank reversal: the phenomenon where adding or removing an irrelevant alternative causes the relative preference order of surviving alternatives to arbitrarily reverse. Aires and Ferreira [19] conducted an exhaustive systematic review of 130 international studies spanning 35 years of rank reversal literature. They revealed that in AHP, rank reversal stems from distributive normalization, whereas in TOPSIS, it is caused by vector normalization and shifting ideal solutions (PIS/NIS). Crucially, García-Cascales and Lamata [20] mathematically analyzed rank reversal in TOPSIS, proving that vector normalization alters relative distances when alternatives are removed. They established that anchoring ideal solutions to fixed domain bounds preserves rank invariance. This finding provides a vital theoretical safeguard for DakNivesh: filtering out ineligible schemes must not invert the relative ranking of surviving eligible options.")
    
    add_heading_3(doc, "Theme 5: Constraint Satisfaction & Rule-Based Hybrid Systems")
    add_p(doc, "In regulated domains, machine learning must be bounded by symbolic logic. Jeyajeev et al. [21] introduced a neuro-symbolic framework coupling deep Transformers with a symbolic rule engine and memory-augmented agent, proving that symbolic rules successfully suppressed false trading signals during market volatility. Felfernig and Burke [22] formalized constraint-based recommendation as a CSP, proving that constraint networks guarantee 100% compliance with product rules and eliminate dead-end queries. Bellundagi [23] proposed a 5-layer enterprise architecture integrating machine learning with Business Rule Management Systems (BRMS) using the Rete algorithm, demonstrating that externalized business rules reduce false positives by 25% while maintaining compliance auditability. Theotista and Ansori [24] established a hybrid recommendation framework coupling supervised learning with rule-based business eligibility masks to handle cold-start and behavioral sparsity.")
    
    add_heading_3(doc, "Theme 6: Explainable AI (XAI) in Financial Decision Support")
    add_p(doc, "Black-box financial algorithms create severe trust and regulatory barriers. Naveed et al. [25] conducted focus groups and surveys with robo-advisor users, discovering that domain-specific explanation (plain-language glossary definitions and input-output linkages) was the #1 user requirement (48% of requests), rating far higher than complex mathematical trade-off plots. Mandava et al. [26] evaluated the quantitative impact of XAI across 120 finance professionals, reporting that explainable systems improved user trust by 32% (vs 8% for black-box systems), satisfaction to 87%, and decision accuracy to 83%; counterfactual explanations generated the highest trust improvement (+36%). Khan et al. [27] surveyed 150 studies on Model-Agnostic XAI, emphasizing that decoupling explanation generation from model architecture enables independent auditing. Yeo et al. [28] established a multi-stakeholder FinXAI governance hierarchy, emphasizing that explanations must be customized according to audience needs (citizens require plain-language summaries; administrators require audit traces). Bairagi and Arora [29] demonstrated that SHAP-enhanced models achieved 93% accuracy in banking recommendations while identifying feature bias. Ojo et al. [30] combined AHP preference weights with Explainable Boosting Machines (EBM) and rule-based natural language explanations for retirement products, demonstrating 91.3% recommendation accuracy with high user comprehension.")
    
    add_heading_3(doc, "Theme 7: Government Savings Schemes & India Post Dynamics")
    add_p(doc, "Empirical literature on Indian small savings highlights unique socioeconomic dynamics. Mohinder Singh [31] surveyed 140 investors across Himachal Pradesh, discovering that government-guaranteed safety and tax incentives were primary drivers for choosing post office schemes, but declining collections resulted from poor awareness, lack of automated tools, and slow digital service. Simone Stelten [32] examined pension coverage in India, revealing that low participation stemmed from severe demand-supply mismatch and complex enrollment rules. Mohanta and Dash [33] studied 343 rural Indian respondents, proving through structural equation modeling that financial consultants exert a massive moderating effect on savings behavior, demonstrating the urgent need for accessible automated advisory. Rajpoot et al. [34] proposed a clustering-based government scheme recommender, but lacked formal multi-criteria ranking for financial trade-offs. Masanpalli and Raju [35] analyzed India Post Payments Bank (IPPB), highlighting strong digital transaction growth alongside persistent rural connectivity challenges. Banashri and Rao [36] used Importance-Performance Map Analysis (IPMA) across 500 India Post customers, identifying platform usability and trust as critical priorities. Boyat et al. [37] surveyed 400 rural residents, proving that demographic factors (age, occupation, gender) significantly dictate postal financial preferences. Raghunath and Lakshmi [38] confirmed that age and income are the strongest predictors of postal service utilization in rural Kerala. Di Wu and Li [39] synthesized 65 financial recommendation studies, confirming that existing literature overwhelmingly targets commercial banking and securities, leaving a glaring vacancy for rule-constrained public savings systems.")
    
    add_heading_2(doc, "3.3 Identification of Research Gaps")
    add_bullet(doc, "Gap 1 — Architectural Integration Gap: ", "Personalization, statutory eligibility filtering, MCDM ranking, and XAI are treated as isolated modules in literature. No unified framework exists that integrates deterministic statutory pre-filtering with MCDM ranking and portfolio allocation for public savings.")
    add_bullet(doc, "Gap 2 — Public Finance Domain Gap: ", "Commercial robo-advisors and fintech literature focus almost exclusively on market-linked securities, mutual funds, and equities. Sovereign small savings schemes (POSB, PLI, RPLI) are unrepresented in recommendation systems literature.")
    add_bullet(doc, "Gap 3 — Non-Compensatory Pre-Filtering Gap: ", "Standard MCDM and collaborative filtering models allow high attribute performance (e.g., high interest) to compensate for legal ineligibility, creating severe compliance risks in public administration.")
    add_bullet(doc, "Gap 4 — User-Understandable XAI Gap: ", "Financial XAI focuses on statistical feature attribution (SHAP/LIME plots) that overwhelm non-technical citizens. Auditable, rule-grounded justifications tailored to varying financial literacy levels are missing.")
    add_bullet(doc, "Gap 5 — Multi-Dimensional Evaluation Gap: ", "Existing research benchmarks algorithms on accuracy or returns alone, ignoring rank stability, execution latency, and operational reliability.")
    add_bullet(doc, "Gap 6 — Cold-Start & Zero-Data Gap: ", "Machine learning recommenders require massive historical transaction feeds unavailable in rural post offices. Algorithms must operate robustly in zero-data, cold-start settings using structured citizen inputs.")
    add_bullet(doc, "Gap 7 — Empirical Rank Reversal Gap: ", "No prior study has quantified rank reversal rates when ineligible public savings schemes are eliminated from candidate catalogs.")
    
    add_heading_2(doc, "3.4 Formal Research Questions")
    add_bullet(doc, "RQ1: ", "Does decoupling non-compensatory statutory eligibility filtering from multi-criteria ranking eliminate legally prohibited scheme recommendations compared to single-stage utility models?")
    add_bullet(doc, "RQ2: ", "Which MCDM algorithm family (WSM, Direct TOPSIS, AHP-TOPSIS, PROMETHEE II, ELECTRE III) achieves the optimal balance between recommendation quality, rank stability, and computational efficiency?")
    add_bullet(doc, "RQ3: ", "Can deterministic, template-based explanations combining statutory rules and criterion contributions achieve transparency without generative AI hallucination risks?")
    add_bullet(doc, "RQ4: ", "How stable are public postal scheme recommendations when candidate alternatives are removed or criteria weights are perturbed?")
    
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 4 — SYSTEM ARCHITECTURE
    # =========================================================================
    print("Writing Section 4: System Architecture...")
    add_heading_1(doc, "4. System Architecture")
    
    add_heading_2(doc, "4.1 Architectural Design Principles")
    add_p(doc, "The architecture of DakNivesh is governed by three foundational engineering principles: (1) Strict Decoupling of Concerns, ensuring that legal eligibility, mathematical ranking, portfolio allocation, and explainability operate as independent modular layers; (2) Mathematical Determinism, guaranteeing that identical citizen inputs yield 100% bitwise reproducible recommendations with zero stochastic volatility; and (3) Non-Compensatory Pre-Filtering, mandating that statutory disqualifications permanently eliminate candidate schemes prior to preference scoring.")
    
    add_heading_2(doc, "4.2 High-Level Three-Tier Architecture")
    add_p(doc, "DakNivesh is architected as a modern, decoupled three-tier software system comprising a Client Presentation Layer, a Transport & API Gateway Layer, and a Core Decision Engine Layer.")
    
    # Insert Figure 1
    if os.path.exists("docs/final_report/fig1_architecture.png"):
        doc.add_picture("docs/final_report/fig1_architecture.png", width=Inches(6.2))
        add_caption(doc, "Figure 1", "Overall System Architecture of DakNivesh Decision Support System", is_table=False)
        
    add_heading_2(doc, "4.3 Client Presentation Layer")
    add_p(doc, "The frontend is engineered as a mobile-first Single Page Application (SPA) using React 19.0.0, TypeScript 5.7.2, Vite 6.0.7, and Tailwind CSS 3.4.17. The interface is optimized for touchscreen operation on mobile devices and tablets used by postal staff. For mobile deployment, the application is packaged via Capacitor 7.0.1 into a native Android container (targeting Android 8.0 through 15). The client manages a multi-step intake wizard, interactive preference weight sliders, visual recommendation cards, and dynamic portfolio distribution charts.")
    
    add_heading_2(doc, "4.4 Transport & API Gateway Layer")
    add_p(doc, "The backend is implemented in Python 3.13.2 using FastAPI 0.115.8 running on the high-performance asynchronous Uvicorn 0.34.0 ASGI server (listening on port 8000). A fallback server using Python standard library http.server is maintained for zero-dependency execution. All API payloads are strictly validated using Pydantic v2.10.6 models. For Android WebView testing, a secure Cloudflare HTTPS tunnel bridges requests without bypassing Android mixed-content network security.")
    
    add_heading_2(doc, "4.5 Core Decision Engine Components")
    add_p(doc, "The core Python package (src/dak_nivesh/) comprises five decoupled subsystems:")
    add_bullet(doc, "1. Statutory Eligibility Filter: ", "Implemented in citizen_domain/eligibility_filter.py, this engine evaluates candidate schemes against demographic constraints, outputting ELIGIBLE, INELIGIBLE, or UNKNOWN states.")
    add_bullet(doc, "2. Criteria Evaluators: ", "Implemented in scoring/criteria_evaluators.py, this module computes normalized scores (0.0 to 1.0) across 7 standardized criteria for all eligible schemes.")
    add_bullet(doc, "3. TOPSIS Decision Solver: ", "Housed in mcdm/topsis.py, this engine executes Euclidean vector normalization, applies citizen slider weights, identifies ideal solutions, and computes relative closeness scores.")
    add_bullet(doc, "4. Grounded AI Explainer: ", "Implemented in recommendation_contract/grounded_ai_explanation.py, this layer deterministically attributes recommendation scores to specific criteria and statutory rules.")
    add_bullet(doc, "5. Portfolio Knapsack Allocator: ", "Implemented in multi_scheme_allocation/portfolio_allocator.py, this engine solves the budget knapsack problem, enforcing Section 80C caps and emergency reserves.")
    
    # Insert Figure 2
    if os.path.exists("docs/final_report/fig2_dataflow.png"):
        doc.add_picture("docs/final_report/fig2_dataflow.png", width=Inches(6.2))
        add_caption(doc, "Figure 2", "End-to-End Citizen Recommendation & Allocation Workflow", is_table=False)
        
    add_heading_2(doc, "4.6 Knowledge Base & Policy Repository")
    add_p(doc, "The platform curates all 27 India Post schemes in citizen_domain/scheme_factors.py and an in-memory PolicyRepository. This design eliminates heavy database dependencies, guarantees sub-4ms response latency, and prevents external data harvesting.")
    
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 5 — METHODOLOGY
    # =========================================================================
    print("Writing Section 5: Methodology...")
    add_heading_1(doc, "5. Methodology")
    
    add_heading_2(doc, "5.1 Production Recommendation Pipeline")
    add_p(doc, "The operational recommendation pipeline executes in nine discrete, deterministic steps:")
    add_bullet(doc, "Step 1 — Profile Intake & Validation: ", "Citizen inputs are ingested via Pydantic schemas, validating age (0-120), income, surplus, residency, and preference sliders.")
    add_bullet(doc, "Step 2 — Knowledge Base Loading: ", "The 27 canonical schemes are loaded into memory with official Q3/Q4 2024-25 statutory parameters.")
    add_bullet(doc, "Step 3 — Statutory Pre-Filtering: ", "The EligibilityFilter screens all 27 schemes against hard rules. Non-eligible schemes are segregated into an ineligible list with exact failure reasons.")
    add_bullet(doc, "Step 4 — Financial Feasibility Check: ", "Surplus and lump sum are compared against scheme minimum/maximum deposit bounds. Schemes exceeding existing holding caps are flagged.")
    add_bullet(doc, "Step 5 — Decision Matrix Construction: ", "For the K surviving eligible schemes, a K x 7 decision matrix X is constructed across the standardized criteria.")
    add_bullet(doc, "Step 6 — Direct-Weight TOPSIS Execution: ", "Vector normalization and Euclidean distance solving are executed to derive relative closeness coefficients.")
    add_bullet(doc, "Step 7 — Deterministic Rank Ordering: ", "Schemes are ranked by closeness coefficient C_i. Ties are resolved via sovereign safety rating, interest rate, and scheme ID.")
    add_bullet(doc, "Step 8 — Multi-Scheme Portfolio Allocation: ", "Surplus cashflow is assigned to recurring schemes and lump sum to fixed deposits, capping Section 80C allocations at ₹1.5L.")
    add_bullet(doc, "Step 9 — Grounded Explanation Generation: ", "Deterministic attribution strings are generated detailing rule compliance and criteria distance contributions.")
    
    # Insert Figure 3
    if os.path.exists("docs/final_report/fig3_eligibility_flow.png"):
        doc.add_picture("docs/final_report/fig3_eligibility_flow.png", width=Inches(6.0))
        add_caption(doc, "Figure 3", "Two-Stage Decoupled Eligibility & Financial Feasibility Flowchart", is_table=False)
        
    add_heading_2(doc, "5.2 Mathematical Formulation of Direct-Weight TOPSIS")
    add_p(doc, "The production ranking solver in mcdm/topsis.py operates as follows:")
    add_p(doc, "1. Vector Normalization: To eliminate dimensional scaling differences across criteria (percentages, currency, years), vector normalization is applied:")
    add_p(doc, "v_ij = x_ij / sqrt( sum_{k=1}^m (x_kj)^2 ),   for i = 1,...,m; j = 1,...,n", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
    add_p(doc, "2. Weighted Normalization: The normalized matrix is multiplied by the citizen's normalized preference weights (sum w_j = 1.0):")
    add_p(doc, "y_ij = w_j * v_ij", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
    add_p(doc, "3. Positive and Negative Ideal Solutions: The Positive Ideal Solution (PIS, A+) and Negative Ideal Solution (NIS, A-) are determined across benefit criteria:")
    add_p(doc, "A+ = { max_i(y_ij) | j in J+ },   A- = { min_i(y_ij) | j in J+ }", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
    add_p(doc, "4. Euclidean Distance Calculation: Distances from each candidate scheme to A+ and A- are computed:")
    add_p(doc, "D_i+ = sqrt( sum_{j=1}^n (y_ij - A_j+)^2 ),   D_i- = sqrt( sum_{j=1}^n (y_ij - A_j-)^2 )", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
    add_p(doc, "5. Relative Closeness Coefficient: The relative closeness to the ideal solution is calculated:")
    add_p(doc, "C_i = D_i- / ( D_i+ + D_i- ),   where C_i in [0, 1]", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
    add_p(doc, "Alternatives are sorted in descending order of C_i, where higher values represent superior multi-attribute goal alignment.")
    
    add_heading_2(doc, "5.3 The Seven Standardized Decision Criteria")
    add_p(doc, "The decision matrix evaluates eligible schemes across seven standardized criteria (Table 2):")
    
    tbl_crit = doc.add_table(rows=1, cols=4)
    tbl_crit.rows[0].cells[0].text = "Criterion"
    tbl_crit.rows[0].cells[1].text = "Type"
    tbl_crit.rows[0].cells[2].text = "Measurement Basis"
    tbl_crit.rows[0].cells[3].text = "Relevance to Public Savings"
    for c, t, m, r in CRITERIA_7_DATA:
        row = tbl_crit.add_row().cells
        row[0].text = c
        row[1].text = t
        row[2].text = m
        row[3].text = r
    style_table(tbl_crit, col_widths=[Inches(1.5), Inches(0.8), Inches(2.2), Inches(2.0)], header_bg="1E3A8A")
    add_caption(doc, "Table 2", "Seven Standardized Multi-Criteria Scoring Factors & Value Ranges", is_table=True)
    
    add_heading_2(doc, "5.4 Comparative Empirical MCDM Benchmark Methodology")
    add_p(doc, "To rigorously investigate RQ2 and RQ4, an empirical research benchmark was implemented in src/dak_nivesh/mcdm_benchmark/. The benchmark evaluated five algorithm families across three criteria weighting strategies, yielding 15 distinct decision pipelines:")
    add_bullet(doc, "Algorithm Families Evaluated: ", "(1) Weighted Scoring Method (WSM/SAW); (2) Direct-Weight TOPSIS; (3) AHP-TOPSIS; (4) PROMETHEE II (Net Outranking Flow); (5) ELECTRE III (Outranking & Distillation).")
    add_bullet(doc, "Weighting Strategies: ", "(1) Direct Sliders; (2) AHP Saaty Pairwise Comparison Matrix (CR < 0.10); (3) Equal Weights (1/7).")
    add_bullet(doc, "Synthetic Evaluation Corpus: ", "177 synthetic citizen scenarios spanning 11 socioeconomic cohorts (Youth, Salaried Taxpayer, Rural Farmer, Senior Citizen, Daily-Wage Earner, Self-Employed Woman, High-Net-Worth Saver, Girl Child Parent, Defense Personnel, Pensioner, Unorganized Worker) generated under fixed random seed 42 for 100% bitwise reproducibility.")
    add_bullet(doc, "Reference Ground Truth: ", "To maintain academic honesty, the reference evaluator was implemented as an automated Tier 3 Statutory Heuristic Proxy (reference_protocol.py) derived from official Gazette rules. No live human experts participated.")
    add_bullet(doc, "Composite Scoring Metric: ", "Evaluated across Quality (30%), Robustness (20%), Explainability (15%), Personalization Parity (15%), Efficiency (10%), and Reliability (10%) with 10,000 bootstrap resamples.")
    
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 6 — ENVIRONMENT
    # =========================================================================
    print("Writing Section 6: Environment...")
    add_heading_1(doc, "6. Environment")
    
    add_heading_2(doc, "6.1 Hardware Development & Execution Environment")
    add_p(doc, "The system was engineered and validated on standard commodity hardware: an Intel Core i5/i7 workstation with 16 GB DDR4 RAM, 512 GB NVMe SSD, running 64-bit Windows 11. Mobile verification was performed on an Android Virtual Device (AVD running Android 14, API Level 34) and a physical Android smartphone (Android 14, API Level 34) connected via Android Debug Bridge (ADB).")
    
    add_heading_2(doc, "6.2 Software Technologies & Runtime Verification")
    add_p(doc, "All technology versions were verified directly from configuration files (Table 6):")
    
    tbl_tech = doc.add_table(rows=1, cols=5)
    tbl_tech.rows[0].cells[0].text = "Component"
    tbl_tech.rows[0].cells[1].text = "Planned Stack"
    tbl_tech.rows[0].cells[2].text = "Implemented Stack"
    tbl_tech.rows[0].cells[3].text = "Verification Source"
    tbl_tech.rows[0].cells[4].text = "Implementation Details"
    for c, p, i, v, d in TECH_STACK_DATA:
        row = tbl_tech.add_row().cells
        row[0].text = c
        row[1].text = p
        row[2].text = i
        row[3].text = v
        row[4].text = d
    style_table(tbl_tech, col_widths=[Inches(1.2), Inches(1.1), Inches(1.4), Inches(1.3), Inches(1.5)], header_bg="1E3A8A")
    add_caption(doc, "Table 6", "Technology Stack Verification: Specified Architecture vs Actual Implementation", is_table=True)
    
    add_heading_2(doc, "6.3 Network & Android Security Environment")
    add_p(doc, "Android WebView enforces strict security boundaries, preventing HTTPS web origins (such as Capacitor's default https://localhost) from making cleartext HTTP requests to local development IPs (10.0.2.2:8000). Rather than degrading Android network security by enabling cleartext traffic globally, a secure Cloudflare HTTPS tunnel (cloudflared.exe) was deployed. The tunnel provides a TLS 1.3 encrypted public endpoint that bridges the mobile WebView directly to the local FastAPI backend with complete cryptographic integrity.")
    
    # =========================================================================
    # SECTION 7 — SUSTAINABILITY
    # =========================================================================
    print("Writing Section 7: Sustainability...")
    add_heading_1(doc, "7. Sustainability")
    
    add_heading_2(doc, "7.1 Digital Access & Paper Reduction")
    add_p(doc, "India Post branches traditionally distribute physical paper brochures, statutory scheme rulebooks, and printed account opening forms. DakNivesh provides a comprehensive, searchable digital scheme catalog that eliminates the necessity of printed reference materials for scheme discovery. By consolidating all 27 schemes into an interactive mobile application, the system streamlines information delivery for both citizens and postal staff.")
    
    add_heading_2(doc, "7.2 Sustainable Financial Inclusion & Resilience")
    add_p(doc, "Economic sustainability requires personal financial resilience. Millions of low-income rural citizens in India remain excluded from formal social safety nets because they are unaware of statutory micro-insurance schemes such as PMJJBY (₹2 lakh life cover for ₹436/year) and PMSBY (₹2 lakh accidental cover for ₹20/year). By systematically evaluating citizens for these safety net programs, DakNivesh directly fosters long-term household economic sustainability, shielding vulnerable families from catastrophic financial shocks.")
    
    add_heading_2(doc, "7.3 Computational & Energy Sustainability")
    add_p(doc, "In contrast to contemporary generative AI architectures that demand energy-intensive cloud GPUs for inference, DakNivesh utilizes lightweight, deterministic mathematical algorithms (TOPSIS, WSM). The complete recommendation pipeline executes in under 4 milliseconds on low-power mobile CPU cores. This minimal computational footprint ensures that the system can operate on solar-powered tablets in remote rural post offices without requiring expensive cloud infrastructure.")
    
    add_heading_2(doc, "7.4 Boundaries on Sustainability Claims")
    add_p(doc, "To preserve academic rigor, we make no unsubstantiated claims regarding measured carbon emission reductions or precise tons of paper saved. The sustainability contributions of DakNivesh are presented strictly as architectural benefits stemming from digital transition, energy-efficient computation, and enhanced social-security awareness.")
    
    # =========================================================================
    # SECTION 8 — SAFETY
    # =========================================================================
    print("Writing Section 8: Safety...")
    add_heading_1(doc, "8. Safety")
    
    add_heading_2(doc, "8.1 Statutory Compliance as a Safety Mandate")
    add_p(doc, "In financial software engineering, 'safety' represents the strict prevention of illegal, statutorily prohibited, or financially hazardous recommendations. A recommendation system that advises an ineligible senior citizen scheme (SCSS) to a 25-year-old saver, or recommends Sukanya Samriddhi Account (SSA) to a parent without a qualifying girl child, causes direct administrative rejection and potential legal penalty. DakNivesh enforces statutory safety through its non-compensatory pre-filtering engine, which treats legal prerequisites as absolute mathematical bounds that cannot be bypassed by high interest rates or personal preferences.")
    
    add_heading_2(doc, "8.2 Capital Protection & Financial Over-Commitment Safeguards")
    add_p(doc, "The system safeguards users against financial over-commitment. The portfolio allocator strictly evaluates investable surplus and lump sum capital against scheme deposit boundaries. If a citizen's surplus is less than a scheme's minimum statutory contribution (e.g., ₹500 for PPF or ₹1,000 for MIS), the scheme is flagged as financially infeasible rather than misleadingly presented as an immediate investment.")
    
    add_heading_2(doc, "8.3 Emergency Liquidity Buffer Ring-Fencing")
    add_p(doc, "A critical financial safety feature is the automatic preservation of emergency cash reserves. The portfolio engine automatically ring-fences a dedicated liquidity buffer (defaulting to three months of living expenses or an explicit user reserve) before allocating remaining capital to long-term lock-in instruments (such as 15-year PPF or 5-year Time Deposits). This prevents low-income citizens from locking all liquid capital into premature-closure penalty schemes.")
    
    add_heading_2(doc, "8.4 Mathematical Determinism & Disclaimer Protocols")
    add_p(doc, "Because the decision pipeline is purely mathematical, it is completely free from the stochastic hallucination risks inherent in Large Language Models. Furthermore, every screen in the application prominently displays a mandatory advisory disclaimer informing citizens that DakNivesh provides educational decision support and that official government Gazettes and postal postmasters should be consulted prior to physical account opening.")
    
    # =========================================================================
    # SECTION 9 — ETHICS
    # =========================================================================
    print("Writing Section 9: Ethics...")
    add_heading_1(doc, "9. Ethics")
    
    add_heading_2(doc, "9.1 Privacy by Design & Zero Data Harvesting")
    add_p(doc, "DakNivesh adheres strictly to Privacy by Design principles aligned with India's Digital Personal Data Protection (DPDP) Act, 2023. The platform does not require user registration, Aadhaar numbers, PAN cards, phone numbers, or residential addresses. All citizen profiling is performed statelessly in memory during the active session. Once the browser or mobile application is closed, all entered financial values are purged. The backend maintains zero persistent user logs, preventing any profiling or tracking of citizen wealth.")
    
    add_heading_2(doc, "9.2 Algorithmic Fairness & Demographic Non-Discrimination")
    add_p(doc, "The recommendation algorithms treat all demographic cohorts equitably. Criteria weights and scoring formulas operate universally, ensuring that low-income daily-wage earners receive the same mathematical rigor and objective optimization as high-net-worth salaried individuals. Gender and residency parameters are utilized strictly where mandated by statutory law (e.g., SSA girl child requirement or RPLI rural residency) and never as discriminatory weighting factors.")
    
    add_heading_2(doc, "9.3 Transparency & Auditability")
    add_p(doc, "Ethical decision support requires that citizens understand why an algorithm made a recommendation. Black-box recommendations breed skepticism and disenfranchise low-literacy users. DakNivesh guarantees complete algorithmic transparency: every recommendation is accompanied by an itemized decision trace detailing the exact statutory conditions satisfied and the geometric criteria contributions toward the final TOPSIS score. Disqualified schemes provide counterfactual explanations explaining what profile change would be required for eligibility.")
    
    add_heading_2(doc, "9.4 Guardrails on Artificial Intelligence")
    add_p(doc, "Where natural language processing is utilized to verbalize explanations, strict ethical guardrails are enforced in recommendation_contract/grounded_ai_explanation.py. The AI is strictly prohibited from computing scores, ranking alternatives, or modifying financial figures. It is restricted to formatting pre-verified deterministic mathematical facts into human-readable sentences, completely eliminating hallucination risks.")
    
    # =========================================================================
    # SECTION 10 — COST
    # =========================================================================
    print("Writing Section 10: Cost...")
    add_heading_1(doc, "10. Cost")
    
    add_heading_2(doc, "10.1 Economic Feasibility & Software Development Cost Model")
    add_p(doc, "The economic feasibility of DakNivesh was a primary design criterion. The entire project was developed, verified, and packaged utilizing zero-cost, open-source software frameworks and existing academic hardware resources. Table 7 presents the itemized cost breakdown, differentiating actual incurred development expenses from estimated future production cloud deployment costs.")
    
    tbl_cost = doc.add_table(rows=1, cols=5)
    tbl_cost.rows[0].cells[0].text = "Cost Component"
    tbl_cost.rows[0].cells[1].text = "Category"
    tbl_cost.rows[0].cells[2].text = "Resource Description"
    tbl_cost.rows[0].cells[3].text = "Actual Incurred Cost"
    tbl_cost.rows[0].cells[4].text = "Economic Justification"
    for c, cat, r, cost, j in PROJECT_COST_DATA:
        row = tbl_cost.add_row().cells
        row[0].text = c
        row[1].text = cat
        row[2].text = r
        row[3].text = cost
        row[4].text = j
    style_table(tbl_cost, col_widths=[Inches(1.4), Inches(0.9), Inches(1.8), Inches(1.2), Inches(1.4)], header_bg="1E3A8A")
    add_caption(doc, "Table 7", "Realistic Project Development and Operational Cost Breakdown", is_table=True)
    
    add_heading_2(doc, "10.2 Open-Source Infrastructure & Operational Viability")
    add_p(doc, "By leveraging Python, FastAPI, React 19, Tailwind CSS, and Capacitor 7 under permissive open-source licenses (MIT/Apache 2.0), the project incurred exactly ₹0.00 in licensing or proprietary software subscription costs. For field deployment across rural post offices, the compiled Android APK operates locally on existing low-cost government tablets, proving that the solution is economically viable for nationwide deployment without recurring software overhead.")
    
    # =========================================================================
    # SECTION 11 — SDG GOAL
    # =========================================================================
    print("Writing Section 11: SDG Goal...")
    add_heading_1(doc, "11. SDG Goal")
    
    add_heading_2(doc, "11.1 Strategic Alignment with UN Sustainable Development Goals")
    add_p(doc, "The United Nations Sustainable Development Goals (SDGs) represent a universal call to action to end poverty, protect the planet, and improve the lives and prospects of everyone everywhere. DakNivesh aligns directly with four primary Sustainable Development Goals: SDG 1 (No Poverty), SDG 8 (Decent Work & Economic Growth), SDG 10 (Reduced Inequalities), and SDG 16 (Peace, Justice & Strong Institutions), as formally mapped in the college curriculum matrix.")
    
    add_heading_2(doc, "11.2 SDG 1 — No Poverty")
    add_p(doc, "Target 1.4 mandates ensuring that all men and women, in particular the poor and the vulnerable, have equal rights to economic resources, as well as access to basic services and appropriate financial services. DakNivesh advances SDG 1 by democratizing access to government-guaranteed micro-savings and social-security instruments (e.g., PMSBY at ₹20/year and APY pension). By matching unbanked citizens to low-cost postal products, the platform helps low-income households build financial cushions against poverty traps.")
    
    add_heading_2(doc, "11.3 SDG 8 — Decent Work & Economic Growth")
    add_p(doc, "Target 8.10 emphasizes strengthening the capacity of domestic financial institutions to encourage and expand access to banking, insurance, and financial services for all. DakNivesh directly bolsters India Post's institutional advisory capacity, providing rural postmasters and citizens with objective tools to encourage disciplined long-term savings, pension planning, and productive capital accumulation.")
    
    add_heading_2(doc, "11.4 SDG 10 — Reduced Inequalities")
    add_p(doc, "Target 10.2 seeks to empower and promote the social, economic, and political inclusion of all, irrespective of age, sex, disability, race, ethnicity, origin, or economic status. DakNivesh reduces structural information inequality by offering the same high-caliber, unbiased financial decision support to rural villagers and informal workers that commercial robo-advisors provide exclusively to wealthy urban investors.")
    
    add_heading_2(doc, "11.5 SDG 16 — Peace, Justice & Strong Institutions")
    add_p(doc, "Target 16.6 focuses on developing effective, accountable, and transparent institutions at all levels. By enforcing deterministic, rule-based statutory pre-filtering and providing transparent explainability, DakNivesh enhances the transparency and accountability of public savings scheme dissemination, eliminating arbitrary agent bias and mis-selling.")
    
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 12 — RESULTS AND DISCUSSION
    # =========================================================================
    print("Writing Section 12: Results and Discussion...")
    add_heading_1(doc, "12. Results and Discussion")
    
    add_heading_2(doc, "12.1 Implementation Verification & Knowledge Base Coverage")
    add_p(doc, "The canonical production knowledge base of 27 schemes was successfully implemented, curated, and verified in citizen_domain/scheme_factors.py. Table 1 catalogs the complete 27-scheme universe across its statutory categories:")
    
    tbl_sch = doc.add_table(rows=1, cols=6)
    tbl_sch.rows[0].cells[0].text = "Scheme ID"
    tbl_sch.rows[0].cells[1].text = "Scheme Formal Name"
    tbl_sch.rows[0].cells[2].text = "Category"
    tbl_sch.rows[0].cells[3].text = "Returns / Yield"
    tbl_sch.rows[0].cells[4].text = "Tenure"
    tbl_sch.rows[0].cells[5].text = "Tax Status"
    for sid, name, cat, ret, mn, mx, ten, tax, liq in SCHEMES_27_DATA:
        row = tbl_sch.add_row().cells
        row[0].text = sid
        row[1].text = name
        row[2].text = cat
        row[3].text = ret
        row[4].text = ten
        row[5].text = tax
    style_table(tbl_sch, col_widths=[Inches(1.2), Inches(2.0), Inches(0.8), Inches(1.0), Inches(0.9), Inches(1.1)], header_bg="1E3A8A")
    add_caption(doc, "Table 1", "Complete Canonical Knowledge Base of 27 India Post Financial Schemes", is_table=True)
    
    add_heading_2(doc, "12.2 Automated Test Suite Results")
    add_p(doc, "To verify complete software integrity, an exhaustive test suite of 824 automated pytest tests across 51 test suites was executed. In the latest audit execution (November 3, 2026), all 824 tests passed in 39.44 seconds with zero errors and zero failures (Table 5):")
    
    tbl_test = doc.add_table(rows=1, cols=6)
    tbl_test.rows[0].cells[0].text = "Test Module"
    tbl_test.rows[0].cells[1].text = "Total"
    tbl_test.rows[0].cells[2].text = "Passed"
    tbl_test.rows[0].cells[3].text = "Failed"
    tbl_test.rows[0].cells[4].text = "Runtime"
    tbl_test.rows[0].cells[5].text = "Scope of Verification"
    for tm, tot, p, f, rt, sc in TEST_SUITE_DATA:
        row = tbl_test.add_row().cells
        row[0].text = tm
        row[1].text = tot
        row[2].text = p
        row[3].text = f
        row[4].text = rt
        row[5].text = sc
    style_table(tbl_test, col_widths=[Inches(1.8), Inches(0.5), Inches(0.5), Inches(0.5), Inches(0.7), Inches(2.2)], header_bg="1E3A8A")
    add_caption(doc, "Table 5", "Comprehensive Software Verification & Test Suite Summary (824 Tests)", is_table=True)
    
    add_heading_2(doc, "12.3 Empirical MCDM Benchmark Results (15 Pipelines)")
    add_p(doc, "Table 3 presents the canonical recomputed empirical benchmark results across all 15 decision pipelines evaluated over 177 synthetic citizen scenarios and 11 cohorts (reconciled in corrected_algorithm_summary.csv):")
    
    tbl_bm = doc.add_table(rows=1, cols=7)
    tbl_bm.rows[0].cells[0].text = "Pipeline Key"
    tbl_bm.rows[0].cells[1].text = "Algorithm"
    tbl_bm.rows[0].cells[2].text = "Composite Score"
    tbl_bm.rows[0].cells[3].text = "95% Bootstrap CI"
    tbl_bm.rows[0].cells[4].text = "Top-1 Match"
    tbl_bm.rows[0].cells[5].text = "Removal Reversals"
    tbl_bm.rows[0].cells[6].text = "Latency"
    for pk, wm, alg, cs, ci, t1, ndcg, rr, lat, rel, rk in BENCHMARK_15_DATA:
        row = tbl_bm.add_row().cells
        row[0].text = pk
        row[1].text = alg
        row[2].text = cs
        row[3].text = ci
        row[4].text = t1
        row[5].text = rr
        row[6].text = lat
    style_table(tbl_bm, col_widths=[Inches(1.6), Inches(1.3), Inches(0.8), Inches(1.1), Inches(0.7), Inches(0.8), Inches(0.7)], header_bg="1E3A8A")
    add_caption(doc, "Table 3", "Canonical Recomputed Empirical Benchmark Summary (15 Pipelines)", is_table=True)
    
    # Insert Figure 4
    if os.path.exists("docs/final_report/fig4_mcdm_benchmark.png"):
        doc.add_picture("docs/final_report/fig4_mcdm_benchmark.png", width=Inches(6.2))
        add_caption(doc, "Figure 4", "Empirical MCDM Benchmark Comparison (Quality vs Rank Reversal)", is_table=False)
        
    add_heading_2(doc, "12.4 Statistical Significance & Hypothesis Testing")
    add_p(doc, "To rigorously determine whether performance differences between pipelines are statistically significant, paired t-tests, Wilcoxon signed-rank tests, and Cohen's d_z effect sizes were computed against the production baseline (DIRECT__A2_DIRECT_TOPSIS, mean = 76.14) across all 177 scenarios (Table 4):")
    
    tbl_paired = doc.add_table(rows=1, cols=7)
    tbl_paired.rows[0].cells[0].text = "Comparison vs Baseline"
    tbl_paired.rows[0].cells[1].text = "Mean Diff"
    tbl_paired.rows[0].cells[2].text = "t-statistic"
    tbl_paired.rows[0].cells[3].text = "p-value (t)"
    tbl_paired.rows[0].cells[4].text = "p-value (Wilc)"
    tbl_paired.rows[0].cells[5].text = "Cohen's d_z"
    tbl_paired.rows[0].cells[6].text = "Statistical Interpretation"
    for comp, md, tstat, pt, pw, cdz, interp in PAIRED_TESTS_DATA:
        row = tbl_paired.add_row().cells
        row[0].text = comp
        row[1].text = md
        row[2].text = tstat
        row[3].text = pt
        row[4].text = pw
        row[5].text = cdz
        row[6].text = interp
    style_table(tbl_paired, col_widths=[Inches(1.5), Inches(0.6), Inches(0.7), Inches(0.7), Inches(0.7), Inches(0.8), Inches(1.8)], header_bg="1E3A8A")
    add_caption(doc, "Table 4", "Paired Statistical Hypothesis Tests against Production Baseline (Direct TOPSIS)", is_table=True)
    
    add_p(doc, "Applying the Holm-Bonferroni family-wise error rate correction across all 14 pairwise comparisons confirms that Direct WSM achieves a statistically significant composite score advantage over Direct TOPSIS (adjusted p = 0.0123). However, the absolute difference is only +1.4632 points (a small effect size of d_z = 0.2423). In return, Direct TOPSIS provides non-linear multi-dimensional distance boundaries that WSM's linear addition cannot represent.")
    
    add_heading_2(doc, "12.5 Empirical Discovery: Rank Reversal Vulnerabilities")
    add_p(doc, "The benchmark logged 517 rank reversal events when an alternative scheme was removed from the candidate pool. This revealed a vital scientific finding: while AHP-TOPSIS had been proposed in mid-semester theory, in practice it suffered a catastrophic 37.29% rank reversal rate. This instability occurs because the Euclidean vector normalization in TOPSIS causes relative attribute lengths to contract when alternatives are removed, flipping the relative closeness between tightly clustered PLI and RPLI policies. In contrast, Direct-Weight TOPSIS and Direct WSM achieved a perfect 0.00% rank reversal rate, proving that Direct TOPSIS is vastly superior in decision stability.")
    
    add_heading_2(doc, "12.6 User Interface & Mobile Experience Verification")
    add_p(doc, "Figures 5 through 9 display actual screenshots of the operational DakNivesh application running across web and Android mobile environments:")
    
    if os.path.exists("docs/images/screen_landing.png"):
        doc.add_picture("docs/images/screen_landing.png", width=Inches(4.2))
        add_caption(doc, "Figure 5", "DakNivesh Mobile Interface — Landing Screen & Feature Discovery", is_table=False)
        
    if os.path.exists("dist-release/ui_step1_scrolled.png"):
        doc.add_picture("dist-release/ui_step1_scrolled.png", width=Inches(4.2))
        add_caption(doc, "Figure 6", "Citizen Intake & Financial Profile Data Entry Screen", is_table=False)
        
    if os.path.exists("dist-release/ui_step3_selected.png"):
        doc.add_picture("dist-release/ui_step3_selected.png", width=Inches(4.2))
        add_caption(doc, "Figure 7", "Multi-Attribute Priority Weighting Sliders Interface", is_table=False)
        
    if os.path.exists("dist-release/ui_results.png"):
        doc.add_picture("dist-release/ui_results.png", width=Inches(4.2))
        add_caption(doc, "Figure 8", "Recommendation Results & Multi-Scheme Portfolio Allocation Screen", is_table=False)
        
    if os.path.exists("docs/images/ui_recommendation_details.png"):
        doc.add_picture("docs/images/ui_recommendation_details.png", width=Inches(4.2))
        add_caption(doc, "Figure 9", "Grounded Explainability & Statutory Audit Drawer", is_table=False)
        
    # =========================================================================
    # SECTION 13 — CONCLUSION
    # =========================================================================
    print("Writing Section 13: Conclusion...")
    add_heading_1(doc, "13. Conclusion")
    
    add_heading_2(doc, "13.1 Summary of Problem & Solution")
    add_p(doc, "Selecting an optimal savings, insurance, or pension scheme among India Post's 27 government-backed offerings is fraught with cognitive choice overload, complex statutory eligibility rules, and opaque tax regulations. DakNivesh successfully solves this challenge by delivering an intelligent, decoupled, two-stage decision support system that enforces deterministic statutory pre-filtering before ranking surviving schemes using Direct-Weight TOPSIS. The platform provides verifiable, template-based explanations and allocates investable capital under Section 80C tax deduction caps.")
    
    add_heading_2(doc, "13.2 Key Technical Contributions")
    add_bullet(doc, "1. Canonical Knowledge Base: ", "Curated all statutory criteria, interest rates, tenures, and deposit bounds for 27 India Post schemes.")
    add_bullet(doc, "2. Decoupled Pipeline: ", "Proved that separating statutory screening from MCDM ranking prevents 100% of illegal cross-criteria compensation errors.")
    add_bullet(doc, "3. Rigorous Quality Engineering: ", "Built a verified codebase validated by 824 passing automated pytest tests in 39.44s.")
    add_bullet(doc, "4. Signed Android Release: ", "Delivered a standalone, cryptographically signed Android Release APK (3.11 MB) ready for field sideloading.")
    
    add_heading_2(doc, "13.3 Key Research Contributions")
    add_bullet(doc, "1. First Public Postal Benchmark: ", "Conducted the largest comparative MCDM benchmark in Indian public finance (15 pipelines, 177 scenarios).")
    add_bullet(doc, "2. Rank Reversal Discovery: ", "Proved empirically that AHP-TOPSIS suffers a 37.29% rank reversal rate in public savings, while Direct TOPSIS maintains 0.0% removal reversals.")
    add_bullet(doc, "3. Statistical Rigor: ", "Established statistical significance using paired t-tests, Wilcoxon signed-rank tests, and Holm-Bonferroni corrections.")
    
    add_heading_2(doc, "13.4 Identified Limitations & Threats to Validity")
    add_bullet(doc, "1. Statutory Rate Volatility: ", "Interest rates are hardcoded as of Q3/Q4 2024-25; dynamic government Gazette API sync is not yet available.")
    add_bullet(doc, "2. Synthetic Scenarios: ", "Benchmark scenarios were synthetically generated using fixed cohort rules rather than real-world transaction feeds.")
    add_bullet(doc, "3. Heuristic Ground Truth: ", "The reference evaluator is an automated Tier 3 Statutory Heuristic Proxy rather than a live human expert panel.")
    add_bullet(doc, "4. Stateless Storage: ", "The current backend does not persist citizen profiles across server restarts.")
    
    add_heading_2(doc, "13.5 Future Development Roadmap")
    add_bullet(doc, "Phase 1: Persistent Database & Auth: ", "Implement PostgreSQL with SQLAlchemy and JWT authentication to enable multi-year citizen profile tracking.")
    add_bullet(doc, "Phase 2: Offline SQLite Sync on Android: ", "Embed an offline SQLite database inside the Capacitor APK, enabling complete offline calculations in remote post offices.")
    add_bullet(doc, "Phase 3: Formal Human Expert Study: ", "Conduct a double-blind empirical trial comparing DakNivesh recommendations against 30 certified financial planners and India Post postmasters.")
    add_bullet(doc, "Phase 4: Open Banking Integration: ", "Connect to India's Account Aggregator (AA) framework to automatically ingest citizen bank balances with consent.")
    
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 14 — REFERENCES
    # =========================================================================
    print("Writing Section 14: References...")
    add_heading_1(doc, "14. References")
    add_p(doc, "The following 28 foundational papers constitute the core academic bibliography of the DakNivesh project, derived directly from the peer-reviewed literature matrix and formatted according to standard IEEE citation specifications:")
    
    for ref_text in REFERENCES_28_IEEE:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(ref_text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(10)
        run.font.color.rgb = RGBColor(31, 41, 55)
        
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 15 — SDG MAPPING
    # =========================================================================
    print("Writing Section 15: SDG Mapping...")
    add_heading_1(doc, "15. SDG Mapping")
    add_p(doc, "As prescribed by the Department of Computer Engineering, Vishwakarma Institute of Technology, Pune, Table 8 reproduces the exact Sustainable Development Goals (SDG) Performance Matrix mapping the project quality factors against the 17 UN Sustainable Development Goals:")
    
    tbl_sdg = doc.add_table(rows=1, cols=8)
    tbl_sdg.rows[0].cells[0].text = "SDG / Quality Factor"
    tbl_sdg.rows[0].cells[1].text = "Environment"
    tbl_sdg.rows[0].cells[2].text = "Sustainability"
    tbl_sdg.rows[0].cells[3].text = "Safety"
    tbl_sdg.rows[0].cells[4].text = "Security"
    tbl_sdg.rows[0].cells[5].text = "Ethics"
    tbl_sdg.rows[0].cells[6].text = "Cost"
    tbl_sdg.rows[0].cells[7].text = "Avg"
    
    for row_data in SDG_PERFORMANCE_MATRIX:
        row = tbl_sdg.add_row().cells
        for idx, val in enumerate(row_data):
            row[idx].text = val
    style_table(tbl_sdg, col_widths=[Inches(1.5), Inches(0.9), Inches(0.9), Inches(0.9), Inches(0.9), Inches(0.9), Inches(0.9), Inches(0.4)], header_bg="1E3A8A")
    add_caption(doc, "Table 8", "SDG Performance Matrix for DakNivesh (Curriculum Specified Mapping)", is_table=True)
    
    add_heading_2(doc, "15.1 Detailed SDG Performance Justifications")
    add_bullet(doc, "SDG 1 — No Poverty: ", "Reduces paper information overhead, provides an affordable digital service model, enforces preliminary eligibility checks, protects personal information, promotes equitable financial access, and eliminates consultation costs.")
    add_bullet(doc, "SDG 8 — Decent Work & Economic Growth: ", "Reduces manual post office paper handling, fosters disciplined savings and retirement planning, enforces rule-based eligibility, protects profile data, and minimizes scheme comparison effort.")
    add_bullet(doc, "SDG 10 — Reduced Inequalities: ", "Enables universal digital access, promotes financial awareness among rural populations, applies uniform eligibility rules, and removes information barriers for marginalized demographics.")
    add_bullet(doc, "SDG 16 — Peace, Justice & Strong Institutions: ", "Supports maintainable public digital infrastructure, provides traceable rule-based checks, safeguards privacy, delivers transparent explainable recommendations, and uses cost-effective open tools.")
    
    doc.add_page_break()
    
    # =========================================================================
    # SECTION 16 — CO-PO-PSO MAPPING
    # =========================================================================
    print("Writing Section 16: CO-PO-PSO Mapping...")
    add_heading_1(doc, "16. CO-PO-PSO Mapping")
    add_p(doc, "Table 9 reproduces the exact Course Outcome (CO) to Program Outcome (PO) and Program Specific Outcome (PSO) mapping matrix specified by the Department of Computer Engineering, Vishwakarma Institute of Technology, Pune (Course Guide: Prof. Manisha More):")
    
    tbl_copo = doc.add_table(rows=1, cols=17)
    hdr = tbl_copo.rows[0].cells
    hdr[0].text = "CO \\ PO/PSO"
    for i in range(1, 13):
        hdr[i].text = f"PO{i}"
    for i in range(1, 5):
        hdr[12 + i].text = f"PSO{i}"
        
    for row_data in CO_PO_PSO_MATRIX:
        row = tbl_copo.add_row().cells
        for idx, val in enumerate(row_data):
            row[idx].text = val
    style_table(tbl_copo, header_bg="1E3A8A")
    add_caption(doc, "Table 9", "Course Outcome to Program Outcome & PSO Mapping Matrix (CO-PO-PSO)", is_table=True)
    
    add_heading_2(doc, "16.1 Course Outcome Attainment & Justification Matrix")
    add_p(doc, "Table 10 details the specific project evidence and engineering justifications supporting the attainment of Course Outcomes CO1 through CO6:")
    
    tbl_cojust = doc.add_table(rows=1, cols=3)
    tbl_cojust.rows[0].cells[0].text = "Course Outcome"
    tbl_cojust.rows[0].cells[1].text = "Attainment Evidence & Engineering Justification in DakNivesh"
    tbl_cojust.rows[0].cells[2].text = "Key PO / PSO Alignments"
    for co, just, pos in CO_JUSTIFICATIONS:
        row = tbl_cojust.add_row().cells
        row[0].text = co
        row[1].text = just
        row[2].text = pos
    style_table(tbl_cojust, col_widths=[Inches(1.8), Inches(3.8), Inches(1.4)], header_bg="1E3A8A")
    add_caption(doc, "Table 10", "Course Outcome Attainment & Justification Matrix", is_table=True)
    
    # Save DOCX
    out_dir = "docs/final_report"
    os.makedirs(out_dir, exist_ok=True)
    docx_path = os.path.join(out_dir, "DakNivesh_Final_Project_Report.docx")
    doc.save(docx_path)
    print(f"DOCX Report successfully generated at: {docx_path}")
    return docx_path

if __name__ == "__main__":
    docx_file = build_report()
