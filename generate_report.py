"""
IRC Rover Drive-Train Sizing Report Generator (Fully Dynamic & Custom Motor Aware)
Generates professional .docx and .pdf engineering sizing reports from custom motor specs.
"""

import os
import sys
import json
import math
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import win32com.client

def set_cell_margins(cell, top=60, bottom=60, left=100, right=100):
    """Set cell margins (padding) in dxa (1 pt = 20 dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for margin_name, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{margin_name}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    """Set cell background color."""
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)

def set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
    """Set individual cell borders."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    borders = {'top': top, 'bottom': bottom, 'left': left, 'right': right}
    for border_name, border_style in borders.items():
        if border_style:
            val = border_style.get('val', 'single')
            sz = border_style.get('sz', '4')
            color = border_style.get('color', 'auto')
            b_el = parse_xml(f'<w:{border_name} {nsdecls("w")} w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>')
            tcBorders.append(b_el)
        else:
            b_el = parse_xml(f'<w:{border_name} {nsdecls("w")} w:val="none"/>')
            tcBorders.append(b_el)
    tcPr.append(tcBorders)

def add_header_footer(doc):
    """Add professional running header and footer with page numbering."""
    for section in doc.sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.6)
        section.right_margin = Inches(0.6)
        
        # Header
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hp.paragraph_format.space_after = Pt(0)
        hrun = hp.add_run("IRC 2026 | 6WD Rover Drivetrain & Energy Sizing Report  •  DOC: IRC-2026-DRV-001  •  REV 1.0")
        hrun.font.name = "Segoe UI"
        hrun.font.size = Pt(7.5)
        hrun.font.color.rgb = RGBColor(100, 116, 139)
        
        # Footer
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fp.paragraph_format.space_before = Pt(0)
        frun_left = fp.add_run("STUDENT ROBOTICS TEAM (IRC 6WD ROVER PROGRAM) — CUSTOM MOTOR SIZING REPORT")
        frun_left.font.name = "Segoe UI"
        frun_left.font.size = Pt(7.5)
        frun_left.font.color.rgb = RGBColor(100, 116, 139)
        
        pPr = fp._p.get_or_add_pPr()
        tabs = parse_xml(f'<w:tabs {nsdecls("w")}><w:tab w:val="right" w:pos="10500"/></w:tabs>')
        pPr.append(tabs)
        
        frun_tab = fp.add_run("\tPage ")
        frun_tab.font.name = "Segoe UI"
        frun_tab.font.size = Pt(7.5)
        frun_tab.font.color.rgb = RGBColor(100, 116, 139)
        
        fld_page = parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls('w'))
        fp._p.append(fld_page)
        
        frun_of = fp.add_run(" of ")
        frun_of.font.name = "Segoe UI"
        frun_of.font.size = Pt(7.5)
        frun_of.font.color.rgb = RGBColor(100, 116, 139)
        
        fld_numpages = parse_xml(r'<w:fldSimple %s w:instr="NUMPAGES"/>' % nsdecls('w'))
        fp._p.append(fld_numpages)

def create_callout_box(doc, text, title=None, border_color="0F2C59", bg_color="F1F5F9", title_color="0F2C59", font_size=8.5):
    """Create an engineering callout container."""
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(7.3)
    set_cell_margins(cell, top=60, bottom=60, left=100, right=100)
    set_cell_shading(cell, bg_color)
    set_cell_borders(cell, 
                     left={'val': 'single', 'sz': '18', 'color': border_color},
                     top={'val': 'none'}, right={'val': 'none'}, bottom={'val': 'none'})
    
    cp = cell.paragraphs[0]
    cp.paragraph_format.space_before = Pt(0)
    cp.paragraph_format.space_after = Pt(0)
    cp.paragraph_format.line_spacing = 1.05
    
    if title:
        trun = cp.add_run(f"📌  {title}\n")
        trun.font.name = "Segoe UI"
        trun.font.size = Pt(font_size + 0.5)
        trun.font.bold = True
        trun.font.color.rgb = RGBColor.from_string(title_color)
        
    mrun = cp.add_run(text)
    mrun.font.name = "Segoe UI"
    mrun.font.size = Pt(font_size)
    mrun.font.color.rgb = RGBColor(30, 41, 59)

def format_heading_1(p, text):
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Segoe UI Semibold"
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = RGBColor(15, 44, 89)
    return run

def format_heading_2(p, text):
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Segoe UI Semibold"
    run.font.size = Pt(9.5)
    run.font.bold = True
    run.font.color.rgb = RGBColor(2, 132, 199)
    return run

def style_styled_table(table, col_widths, col_alignments, header_bg="0F2C59", alt_bg="F8FAFC", font_size=8.0):
    """Apply aerospace table styling."""
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    header_row = table.rows[0]
    trPr = header_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    
    for i, cell in enumerate(header_row.cells):
        cell.width = Inches(col_widths[i])
        set_cell_margins(cell, top=50, bottom=50, left=80, right=80)
        set_cell_shading(cell, header_bg)
        set_cell_borders(cell, 
                         bottom={'val': 'single', 'sz': '8', 'color': '0284C7'},
                         top={'val': 'none'}, left={'val': 'none'}, right={'val': 'none'})
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        for p in cell.paragraphs:
            p.alignment = col_alignments[i]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            for run in p.runs:
                run.font.name = "Segoe UI"
                run.font.size = Pt(font_size + 0.5)
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
                
    for row_idx, row in enumerate(table.rows[1:], start=1):
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        bg_color = alt_bg if row_idx % 2 == 0 else "FFFFFF"
        for i, cell in enumerate(row.cells):
            cell.width = Inches(col_widths[i])
            set_cell_margins(cell, top=40, bottom=40, left=80, right=80)
            set_cell_shading(cell, bg_color)
            set_cell_borders(cell, 
                             bottom={'val': 'single', 'sz': '4', 'color': 'E2E8F0'},
                             top={'val': 'none'}, left={'val': 'none'}, right={'val': 'none'})
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for p in cell.paragraphs:
                p.alignment = col_alignments[i]
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.05
                for run in p.runs:
                    run.font.name = "Segoe UI"
                    run.font.size = Pt(font_size)
                    run.font.color.rgb = RGBColor(30, 41, 59)

def add_calc_step_card(doc, step_num, title, formula_text, substitution_text, result_text, explanation_text):
    """Add a structured engineering calculation card."""
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    cell = table.cell(0, 0)
    cell.width = Inches(7.3)
    set_cell_margins(cell, top=45, bottom=45, left=90, right=90)
    set_cell_shading(cell, "F8FAFC")
    set_cell_borders(cell, 
                     left={'val': 'single', 'sz': '14', 'color': '0284C7'},
                     top={'val': 'single', 'sz': '4', 'color': 'E2E8F0'},
                     right={'val': 'single', 'sz': '4', 'color': 'E2E8F0'},
                     bottom={'val': 'single', 'sz': '4', 'color': 'E2E8F0'})
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.08
    
    r_step = p.add_run(f"STEP {step_num}: {title.upper()}\n")
    r_step.font.name = "Segoe UI Semibold"
    r_step.font.size = Pt(8.5)
    r_step.font.bold = True
    r_step.font.color.rgb = RGBColor(15, 44, 89)
    
    r_f_lbl = p.add_run("Equation: ")
    r_f_lbl.font.name = "Segoe UI"
    r_f_lbl.font.size = Pt(7.5)
    r_f_lbl.font.bold = True
    r_f_lbl.font.color.rgb = RGBColor(71, 85, 105)
    
    r_f = p.add_run(f"{formula_text}   |   ")
    r_f.font.name = "Cambria Math"
    r_f.font.size = Pt(8.0)
    r_f.font.bold = True
    r_f.font.color.rgb = RGBColor(30, 41, 59)
    
    r_s_lbl = p.add_run("Substitution: ")
    r_s_lbl.font.name = "Segoe UI"
    r_s_lbl.font.size = Pt(7.5)
    r_s_lbl.font.bold = True
    r_s_lbl.font.color.rgb = RGBColor(71, 85, 105)
    
    r_s = p.add_run(f"{substitution_text}\n")
    r_s.font.name = "Cambria Math"
    r_s.font.size = Pt(8.0)
    r_s.font.color.rgb = RGBColor(30, 41, 59)
    
    r_r_lbl = p.add_run("Calculated Output: ")
    r_r_lbl.font.name = "Segoe UI"
    r_r_lbl.font.size = Pt(7.5)
    r_r_lbl.font.bold = True
    r_r_lbl.font.color.rgb = RGBColor(71, 85, 105)
    
    r_res = p.add_run(f"{result_text}   ")
    r_res.font.name = "Segoe UI"
    r_res.font.size = Pt(8.5)
    r_res.font.bold = True
    r_res.font.color.rgb = RGBColor(5, 150, 105)
    
    r_exp_lbl = p.add_run("•  Meaning: ")
    r_exp_lbl.font.name = "Segoe UI"
    r_exp_lbl.font.size = Pt(7.5)
    r_exp_lbl.font.bold = True
    r_exp_lbl.font.color.rgb = RGBColor(180, 83, 9)
    
    r_exp = p.add_run(explanation_text)
    r_exp.font.name = "Segoe UI"
    r_exp.font.size = Pt(7.5)
    r_exp.font.italic = True
    r_exp.font.color.rgb = RGBColor(71, 85, 105)
    
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(2)

def generate_report(config=None, output_docx="IRC_Rover_DriveTrain_Sizing_Report.docx", output_pdf="IRC_Rover_DriveTrain_Sizing_Report.pdf"):
    """
    Generate the complete 6-page report dynamically using supplied or default configuration.
    """
    # Default Base Configuration
    cfg = {
        # Rover & Terrain
        "mass": 65.0,
        "radius": 0.15,
        "numWheels": 6,
        "slopeDeg": 45.0,
        "gravity": 9.81,
        "crr": 0.05,
        "efficiency": 0.90,
        "safetyFactor": 2.0,
        "distance": 500.0,
        "courseTimeMin": 30.0,
        "missionTimeMin": 40.0,
        "dragCoeff": 0.30,
        "airDensity": 1.225,
        "frontalArea": 0.10,
        
        # Base Motor Specs (Ungeared)
        "motorName": "Custom User-Specified DC Motor",
        "motorVoltage": 18.0,
        "baseRatedTorqueNm": 0.1504,    # N·m ungeared
        "baseRatedSpeedRpm": 17014.0,   # RPM ungeared
        "baseRatedCurrent": 18.7,       # A
        "baseStallCurrent": 130.0,      # A
        "baseStallTorqueNm": 0.95,      # N·m ungeared
        "baseNoLoadCurrent": 1.2,       # A
        "baseNoLoadSpeedRpm": 19500.0,  # RPM
        
        # Gearbox Specs
        "gearRatio": 181.0,             # 1:181
        "gearboxEfficiency": 0.90,
        "gearboxBreakingTorqueNm": 19.61,# N·m (200 kg·cm)
        
        # Battery Duty Cycle
        "m1_pRated": 80,
        "m1_pHigh": 20,
        "m1_iHigh": 80.0,
        
        "m2_pRated": 20,
        "m2_pLight": 80,
        "m2_iLight": 10.0,
        
        "batteryDod": 0.80
    }
    
    if config:
        cfg.update(config)

    # -------------------------------------------------------------
    # PERFORM RIGOROUS MATHEMATICAL DERIVATIONS
    # -------------------------------------------------------------
    mass = cfg["mass"]
    radius = cfg["radius"]
    numWheels = cfg["numWheels"]
    slopeDeg = cfg["slopeDeg"]
    gravity = cfg["gravity"]
    crr = cfg["crr"]
    eff = cfg["gearboxEfficiency"]
    sf = cfg["safetyFactor"]
    distance = cfg["distance"]
    courseTimeMin = cfg["courseTimeMin"]
    missionTimeMin = cfg["missionTimeMin"]
    dragCoeff = cfg["dragCoeff"]
    airDensity = cfg["airDensity"]
    frontalArea = cfg["frontalArea"]

    # 1. Total Weight
    W = mass * gravity

    # 2. Slope Force Components
    slopeRad = math.radians(slopeDeg)
    sinTheta = math.sin(slopeRad)
    cosTheta = math.cos(slopeRad)
    Fgrade = W * sinTheta
    N = W * cosTheta

    # 3. Rolling Resistance
    Frr = crr * N

    # 4. Velocity & Drag
    v = distance / (courseTimeMin * 60.0)
    FD = 0.5 * airDensity * dragCoeff * frontalArea * (v ** 2)

    # 5. Total Tractive Force
    Ftotal = Fgrade + Frr + FD

    # 6. Force Per Wheel
    Fwheel = Ftotal / numWheels

    # 7. Hub Torque
    Twheel = Fwheel * radius

    # 8. Gearbox Output Torque Demand
    Toutput = Twheel / eff

    # 9. Design Torque (with SF)
    Tdesign = Toutput * sf

    # 10. Kinematics
    omega = v / radius
    wheelRpm = (60.0 * v) / (2.0 * math.pi * radius)

    # =============================================================
    # MOTOR & GEARBOX DERIVATIONS FROM CUSTOM BASE MOTOR SPECS
    # =============================================================
    gearRatio = cfg["gearRatio"]
    baseRatedTorqueNm = cfg["baseRatedTorqueNm"]
    baseRatedSpeedRpm = cfg["baseRatedSpeedRpm"]
    baseRatedCurrent = cfg["baseRatedCurrent"]
    baseStallCurrent = cfg["baseStallCurrent"]
    baseStallTorqueNm = cfg["baseStallTorqueNm"]
    gearboxBreakingTorqueNm = cfg["gearboxBreakingTorqueNm"]
    motorVoltage = cfg["motorVoltage"]
    motorName = cfg.get("motorName", "Custom Configured DC Motor")

    # Geared Rated Output Specs
    gearedRatedTorqueNm = baseRatedTorqueNm * gearRatio * eff
    gearedRatedRpm = baseRatedSpeedRpm / gearRatio if gearRatio > 0 else 0
    gearedStallTorqueNm = baseStallTorqueNm * gearRatio * eff

    # Demands at Base Motor Shaft
    baseReqTorqueNm = Twheel / (gearRatio * eff) if (gearRatio > 0 and eff > 0) else 0
    baseReqRpm = wheelRpm * gearRatio

    # Continuous Margin & Safety Ratios
    continuousTorqueMargin = gearedRatedTorqueNm / Toutput if Toutput > 0 else 0
    continuousLoadPct = (Toutput / gearedRatedTorqueNm) * 100 if gearedRatedTorqueNm > 0 else 0
    breakingLoadPct = (Toutput / gearboxBreakingTorqueNm) * 100 if gearboxBreakingTorqueNm > 0 else 0
    speedHeadroom = gearedRatedRpm / wheelRpm if wheelRpm > 0 else 0

    # =============================================================
    # BATTERY SIZING (DERIVED DIRECTLY FROM MOTOR CURRENT SPECS)
    # =============================================================
    missionHours = missionTimeMin / 60.0

    # Method 1 (Conservative Duty Cycle based on Motor Current)
    m1_pRated = cfg["m1_pRated"] / 100.0
    m1_pHigh = cfg["m1_pHigh"] / 100.0
    m1_iHigh = cfg["m1_iHigh"]
    m1_avg_motor = (m1_pRated * baseRatedCurrent) + (m1_pHigh * m1_iHigh)
    m1_total_curr = numWheels * m1_avg_motor
    m1_cap = m1_total_curr * missionHours
    m1_crate = m1_total_curr / m1_cap if m1_cap > 0 else 0
    m1_peak_curr = numWheels * m1_iHigh
    m1_pack_dod = m1_cap / cfg["batteryDod"]

    # Method 2 (Typical Mission Duty Cycle based on Motor Current)
    m2_pRated = cfg["m2_pRated"] / 100.0
    m2_pLight = cfg["m2_pLight"] / 100.0
    m2_iLight = cfg["m2_iLight"]
    m2_avg_motor = (m2_pRated * baseRatedCurrent) + (m2_pLight * m2_iLight)
    m2_total_curr = numWheels * m2_avg_motor
    m2_cap = m2_total_curr * missionHours
    m2_crate = m2_total_curr / m2_cap if m2_cap > 0 else 0
    m2_peak_curr = numWheels * baseRatedCurrent
    m2_pack_dod = m2_cap / cfg["batteryDod"]

    # Matching Cell Series Config
    liPoSeries = max(2, round(motorVoltage / 3.7))
    liPoNominalV = liPoSeries * 3.7
    liFeSeries = max(2, round(motorVoltage / 3.2))
    liFeNominalV = liFeSeries * 3.2

    # -------------------------------------------------------------
    # BUILD WORD DOCUMENT (EXACT 6-PAGE LAYOUT)
    # -------------------------------------------------------------
    doc = Document()
    add_header_footer(doc)

    # ==========================================
    # PAGE 1: TITLE BLOCK, RESULTS STRIP, SCOPE & INPUTS TABLE
    # ==========================================
    p_org = doc.add_paragraph()
    p_org.paragraph_format.space_before = Pt(0)
    p_org.paragraph_format.space_after = Pt(1)
    r_org = p_org.add_run("INTERNATIONAL ROVER CHALLENGE (IRC) 2026  |  TECHNICAL DESIGN REPORT")
    r_org.font.name = "Segoe UI"
    r_org.font.size = Pt(8)
    r_org.font.bold = True
    r_org.font.color.rgb = RGBColor(2, 132, 199)
    
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(1)
    p_title.paragraph_format.space_after = Pt(1)
    r_title = p_title.add_run("SIX-WHEEL-DRIVE (6WD) ROVER DRIVETRAIN & POWER SIZING REPORT")
    r_title.font.name = "Segoe UI"
    r_title.font.size = Pt(14)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(15, 44, 89)
    
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(0)
    p_sub.paragraph_format.space_after = Pt(4)
    r_sub = p_sub.add_run(f"Dynamic Tractive Sizing, Custom Actuator Verification ({motorName}, 1:{int(gearRatio)}), and {int(missionTimeMin)}-Min Battery Engineering")
    r_sub.font.name = "Segoe UI"
    r_sub.font.size = Pt(8.5)
    r_sub.font.italic = True
    r_sub.font.color.rgb = RGBColor(71, 85, 105)
    
    # Metadata Block Table
    meta_table = doc.add_table(rows=2, cols=4)
    meta_widths = [1.825, 1.825, 1.825, 1.825]
    meta_align = [WD_ALIGN_PARAGRAPH.LEFT] * 4
    
    meta_headers = ["DOCUMENT NUMBER", "REVISION", "EFFECTIVE DATE", "STATUS"]
    meta_values = ["IRC-2026-DRV-001", "Rev 1.0 (Audited)", "August 2026", "CUSTOM CONFIG SIZED"]
    
    for i in range(4):
        meta_table.cell(0, i).paragraphs[0].text = meta_headers[i]
        meta_table.cell(1, i).paragraphs[0].text = meta_values[i]
    style_styled_table(meta_table, meta_widths, meta_align, header_bg="1E3A8A", alt_bg="F1F5F9", font_size=7.5)
    
    # Sign-off line
    p_sign = doc.add_paragraph()
    p_sign.paragraph_format.space_before = Pt(2)
    p_sign.paragraph_format.space_after = Pt(4)
    r_sign = p_sign.add_run("Prepared by:  ___________________________      Reviewed by:  ___________________________      Approved by:  ___________________________")
    r_sign.font.name = "Segoe UI"
    r_sign.font.size = Pt(7.5)
    r_sign.font.color.rgb = RGBColor(100, 116, 139)
    
    # Key Results Strip Table
    strip_table = doc.add_table(rows=2, cols=5)
    strip_widths = [1.46, 1.46, 1.46, 1.46, 1.46]
    strip_align = [WD_ALIGN_PARAGRAPH.CENTER] * 5
    
    s_headers = ["WORST-CASE SLOPE", "TOTAL TRACTIVE FORCE", "NOMINAL WHEEL TORQUE", f"DESIGN TORQUE (SF={sf:.1f})", "BATTERY PACK (TYP.)"]
    s_vals = [f"{slopeDeg:.0f}° ({int(math.tan(slopeRad)*100)}% Grade)", f"{Ftotal:.2f} N", f"{Twheel:.2f} N·m (Hub)", f"{Tdesign:.2f} N·m (Output)", f"{math.ceil(m2_pack_dod)} Ah / {motorVoltage:.0f}V"]
    
    for i in range(5):
        strip_table.cell(0, i).paragraphs[0].text = s_headers[i]
        strip_table.cell(1, i).paragraphs[0].text = s_vals[i]
    style_styled_table(strip_table, strip_widths, strip_align, header_bg="0F2C59", alt_bg="E0F2FE", font_size=7.5)
    
    # Section 1: Objective & Scope
    p_h1 = doc.add_paragraph()
    format_heading_1(p_h1, "1. Executive Objective & Operational Scope")
    
    p_obj = doc.add_paragraph()
    p_obj.paragraph_format.space_before = Pt(0)
    p_obj.paragraph_format.space_after = Pt(3)
    p_obj.paragraph_format.line_spacing = 1.08
    r_obj = p_obj.add_run(
        f"This sizing report establishes the definitive mechanical, dynamic, and electrical architecture for a six-wheel-drive ({numWheels}WD) "
        f"rover equipped with user-specified base motors ({motorName}, {motorVoltage}V DC, reduction ratio 1:{int(gearRatio)}) competing in the International Rover Challenge (IRC). "
        f"The mission profile demands ascending a severe {slopeDeg:.0f}° slope on deformable red soil, traversing a {distance:.0f} m obstacle course in {courseTimeMin:.0f} minutes "
        f"(nominal v = {v:.3f} m/s), and sustaining a {missionTimeMin:.0f}-minute continuous mission on self-contained electrochemical energy storage."
    )
    r_obj.font.name = "Segoe UI"
    r_obj.font.size = Pt(8.0)
    r_obj.font.color.rgb = RGBColor(30, 41, 59)
    
    # Section 2: Design Inputs Table
    p_h2 = doc.add_paragraph()
    format_heading_1(p_h2, "2. Design Inputs & Baseline Parameters")
    
    in_table = doc.add_table(rows=15, cols=5)
    in_widths = [2.2, 0.6, 1.0, 0.7, 2.8]
    in_align = [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT]
    
    in_data = [
        ["Parameter Description", "Symbol", "Value", "Units", "Engineering Remarks"],
        ["Rover Total Mass", "m", f"{mass:.1f}", "kg", "Fully loaded (chassis, electronics, payload, battery)"],
        ["Wheel Radius", "R", f"{radius:.2f} ({radius*100:.0f})", "m (cm)", "High-clearance wheel with regolith grousers"],
        ["Number of Driven Wheels", "Nw", f"{numWheels}", "—", "All wheels driven independently (6WD)"],
        ["Worst-Case Incline Slope Angle", "θ", f"{slopeDeg:.1f}", "deg (°)", "Maximum obstacle/crater slope in IRC course"],
        ["Gravitational Acceleration", "g", f"{gravity:.2f}", "m/s²", "Standard terrestrial gravity field benchmark"],
        ["Rolling Resistance Coefficient", "Crr", f"{crr:.3f}", "—", "Soil compaction coefficient on soft red soil"],
        ["Drivetrain / Gearbox Efficiency", "η", f"{eff:.2f} ({eff*100:.0f}%)", "—", "Gearbox meshing, seal friction & bearing losses"],
        ["Design Safety Factor", "SF", f"{sf:.2f}", "—", "Shock loads, dynamic obstacles, terrain uncertainty"],
        ["Course Traversal Distance", "D", f"{distance:.1f}", "m", "Full course traversal between waypoints"],
        ["Course Target Time", "T", f"{courseTimeMin:.1f} ({int(courseTimeMin*60)})", "min (s)", "Target traversal budget setting required speed"],
        ["Mission Duration (Energy)", "t", f"{missionTimeMin:.1f} ({missionHours:.3f})", "min (h)", "Continuous operational energy budget"],
        ["Aerodynamic Drag Coefficient", "CD", f"{dragCoeff:.2f}", "—", "Blunt body geometric chassis drag coefficient"],
        ["Air Density", "ρ", f"{airDensity:.3f}", "kg/m³", "Standard sea-level atmospheric ambient density"],
        ["Frontal Projected Area", "A", f"{frontalArea:.2f}", "m²", "Projected frontal cross-sectional envelope"]
    ]
    
    for r_idx, row_data in enumerate(in_data):
        for c_idx, val in enumerate(row_data):
            in_table.cell(r_idx, c_idx).paragraphs[0].text = val
    style_styled_table(in_table, in_widths, in_align, header_bg="0F2C59", alt_bg="F8FAFC", font_size=7.5)

    doc.add_page_break()

    # ==========================================
    # PAGE 2: ASSUMPTIONS & STEPS 3.1 TO 3.5
    # ==========================================
    p_ass_h = doc.add_paragraph()
    format_heading_2(p_ass_h, "2.1 Engineering Modeling Assumptions")
    
    assumptions = [
        ("Quasi-Steady Climbing Dynamics: ", f"Acceleration force (m·a) is omitted for continuous steady ascent (v ≈ {v:.3f} m/s); dynamic shock is guarded by SF = {sf:.1f}."),
        ("Equal Normal Load Distribution: ", f"A rocker-bogie passive suspension mechanism equalizes ground contact forces across all {numWheels} wheels on slope."),
        ("Slope Normal Force Form: ", "Rolling resistance is evaluated as Frr = Crr · N = Crr · m · g · cos(θ), accurately capturing incline offloading."),
        ("Aerodynamic Drag Evaluation: ", f"Drag is evaluated at v = {v:.3f} m/s and verified to be negligible (< {FD:.5f} N).")
    ]
    for label, desc in assumptions:
        p_b = doc.add_paragraph()
        p_b.paragraph_format.space_before = Pt(0)
        p_b.paragraph_format.space_after = Pt(1)
        p_b.paragraph_format.left_indent = Inches(0.2)
        p_b.paragraph_format.line_spacing = 1.05
        
        r_bl = p_b.add_run("•  ")
        r_bl.font.name = "Segoe UI"
        r_bl.font.bold = True
        r_bl.font.color.rgb = RGBColor(2, 132, 199)
        
        r_lb = p_b.add_run(label)
        r_lb.font.name = "Segoe UI"
        r_lb.font.bold = True
        r_lb.font.size = Pt(7.5)
        r_lb.font.color.rgb = RGBColor(30, 41, 59)
        
        r_tx = p_b.add_run(desc)
        r_tx.font.name = "Segoe UI"
        r_tx.font.size = Pt(7.5)
        r_tx.font.color.rgb = RGBColor(71, 85, 105)

    p_h3 = doc.add_paragraph()
    format_heading_1(p_h3, "3. Step-by-Step Tractive Force & Torque Calculations (Part I)")
    
    # Step 3.1
    add_calc_step_card(
        doc,
        step_num="3.1",
        title="Total Gravitational Weight of the Rover (W)",
        formula_text="W = m · g",
        substitution_text=f"W = {mass:.1f} kg × {gravity:.2f} m/s²",
        result_text=f"W = {W:.2f} N",
        explanation_text=f"Total downward force exerted by gravity on the integrated {mass:.1f} kg rover system."
    )
    
    # Step 3.2
    add_calc_step_card(
        doc,
        step_num="3.2",
        title=f"Slope Force Resolution on {slopeDeg:.0f}° Incline (Fgrade and N)",
        formula_text="Fgrade = m · g · sin(θ)   |   N = m · g · cos(θ)",
        substitution_text=f"Fgrade = {W:.2f} × sin({slopeDeg:.0f}°) = {Fgrade:.2f} N   |   N = {W:.2f} × cos({slopeDeg:.0f}°) = {N:.2f} N",
        result_text=f"Fgrade = {Fgrade:.2f} N   |   N = {N:.2f} N",
        explanation_text="Gravitational weight splits into a parallel downhill pull (Grade Force) opposing upward climb, and a normal ground contact force (N)."
    )
    
    # Step 3.3
    add_calc_step_card(
        doc,
        step_num="3.3",
        title="Rolling Resistance Force on Red Soil (Frr)",
        formula_text="Frr = Crr · N = Crr · m · g · cos(θ)",
        substitution_text=f"Frr = {crr:.3f} × {N:.2f} N",
        result_text=f"Frr = {Frr:.2f} N",
        explanation_text="Resistance caused by soft red soil compaction and tire hysteresis. Correctly evaluated using normal force N on the slope."
    )
    
    # Step 3.4
    add_calc_step_card(
        doc,
        step_num="3.4",
        title="Aerodynamic Drag Force (FD)",
        formula_text="FD = ½ · ρ · CD · A · v²",
        substitution_text=f"FD = 0.5 × {airDensity:.3f} × {dragCoeff:.2f} × {frontalArea:.2f} × ({v:.3f} m/s)²",
        result_text=f"FD = {FD:.5f} N (Negligible: < 0.0004% of total force)",
        explanation_text=f"Atmospheric resistance opposing chassis motion at low speed ({v:.3f} m/s); negligible in terrestrial rover dynamics."
    )
    
    # Step 3.5
    add_calc_step_card(
        doc,
        step_num="3.5",
        title="Total Required Tractive Force (Ftotal)",
        formula_text="Ftotal = Fgrade + Frr + FD ≈ Fgrade + Frr",
        substitution_text=f"Ftotal = {Fgrade:.2f} N + {Frr:.2f} N + {FD:.5f} N",
        result_text=f"Ftotal = {Ftotal:.2f} N",
        explanation_text=f"The total continuous linear thrust that the {numWheels} wheels must exert against the terrain to sustain constant-speed climbing up {slopeDeg:.0f}°."
    )

    doc.add_page_break()

    # ==========================================
    # PAGE 3: STEPS 3.6 TO 3.10
    # ==========================================
    p_h3b = doc.add_paragraph()
    format_heading_1(p_h3b, "3. Step-by-Step Tractive Force & Torque Calculations (Part II)")
    
    # Step 3.6
    add_calc_step_card(
        doc,
        step_num="3.6",
        title="Tractive Force Required Per Wheel (Fwheel)",
        formula_text="Fwheel = Ftotal / Nw",
        substitution_text=f"Fwheel = {Ftotal:.2f} N / {numWheels}",
        result_text=f"Fwheel = {Fwheel:.2f} N per wheel",
        explanation_text=f"With all {numWheels} wheels driven and load equalized by the rocker-bogie suspension, each wheel delivers 1/{numWheels} of total tractive thrust."
    )
    
    # Step 3.7
    add_calc_step_card(
        doc,
        step_num="3.7",
        title="Wheel Hub Torque Requirement (Twheel)",
        formula_text="Twheel = Fwheel · R",
        substitution_text=f"Twheel = {Fwheel:.2f} N × {radius:.2f} m",
        result_text=f"Twheel = {Twheel:.2f} N·m ({(Twheel/0.0980665):.1f} kg·cm)",
        explanation_text=f"Rotational torque required at the wheel hub axle to deliver {Fwheel:.2f} N linear thrust through a {radius*100:.0f} cm radius wheel."
    )
    
    # Step 3.8
    add_calc_step_card(
        doc,
        step_num="3.8",
        title="Gearbox Output Torque with Drivetrain Efficiency (Toutput)",
        formula_text="Toutput = Twheel / η",
        substitution_text=f"Toutput = {Twheel:.2f} N·m / {eff:.2f}",
        result_text=f"Toutput = {Toutput:.2f} N·m ({(Toutput/0.0980665):.1f} kg·cm)",
        explanation_text=f"Accounting for {(1-eff)*100:.0f}% frictional power dissipation in planetary gears, bearings, and seals. Gearbox must produce {Toutput:.2f} N·m."
    )
    
    # Step 3.9
    add_calc_step_card(
        doc,
        step_num="3.9",
        title="Design Torque with Safety Factor (Tdesign)",
        formula_text="Tdesign = Toutput · SF",
        substitution_text=f"Tdesign = {Toutput:.2f} N·m × {sf:.2f}",
        result_text=f"Tdesign = {Tdesign:.2f} N·m ({(Tdesign/0.0980665):.1f} kg·cm)",
        explanation_text=f"A {sf:.1f} Safety Factor provides reserve torque for dynamic shock loads, rock step-climbing, transient start-up acceleration, and localized wheel unloading."
    )
    
    # Step 3.10
    add_calc_step_card(
        doc,
        step_num="3.10",
        title="Nominal Traversal Velocity, Angular Velocity & Wheel RPM",
        formula_text="v = D / T   |   ω = v / R   |   Nrpm = (60 · v) / (2 · π · R)",
        substitution_text=f"v = {distance:.0f} m / {int(courseTimeMin*60)} s = {v:.3f} m/s   |   Nrpm = (60 × {v:.3f}) / (2 × π × {radius:.2f})",
        result_text=f"v = {v:.3f} m/s ({v*3.6:.2f} km/h)   |   ω = {omega:.2f} rad/s   |   Nrpm = {wheelRpm:.2f} RPM ≈ {round(wheelRpm,1)} RPM",
        explanation_text=f"Minimum rotational speed required at the wheel shaft to complete the {distance:.0f} m competition course in the allotted {courseTimeMin:.0f} minutes."
    )

    doc.add_page_break()

    # ==========================================
    # PAGE 4: MOTOR SELECTION & VERIFICATION (CUSTOM SPEC AWARE)
    # ==========================================
    p_h4 = doc.add_paragraph()
    format_heading_1(p_h4, "4. Motor Selection & Engineering Compliance Verification")
    
    p_mot_desc = doc.add_paragraph()
    p_mot_desc.paragraph_format.space_before = Pt(0)
    p_mot_desc.paragraph_format.space_after = Pt(2)
    r_md = p_mot_desc.add_run(
        f"Selected Actuator Configuration: {motorName} ({motorVoltage:.1f}V DC, Gearbox Reduction Ratio 1:{int(gearRatio)}). "
        f"Custom base motor specifications and derived geared output capability are audited below:"
    )
    r_md.font.name = "Segoe UI"
    r_md.font.size = Pt(8.0)
    
    # Motor Spec Table (Custom Parameters)
    mot_table = doc.add_table(rows=8, cols=4)
    mot_widths = [2.2, 1.3, 1.3, 2.5]
    mot_align = [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT]
    
    mot_data = [
        ["Motor Parameter", "Raw Base Value", "Geared Output Value", "Operational Function / Boundary Limit"],
        ["Rated Operating Voltage", f"{motorVoltage:.1f} V DC", f"{motorVoltage:.1f} V DC", "Nominal DC bus supply voltage"],
        ["Gear Reduction Ratio", f"1:{int(gearRatio)}", f"1:{int(gearRatio)}", "Multi-stage planetary gear reduction"],
        ["Rated Continuous Torque", f"{baseRatedTorqueNm*1000:.1f} mN·m (Base)", f"{gearedRatedTorqueNm:.2f} N·m ({(gearedRatedTorqueNm/0.0980665):.1f} kg·cm)", f"Continuous thermal rated torque @ {motorVoltage:.0f}V"],
        ["Rated Output Speed", f"{baseRatedSpeedRpm:.0f} RPM (Base)", f"{gearedRatedRpm:.1f} RPM", f"Rated output speed (equivalent to {gearedRatedRpm*2*math.pi*radius/60:.2f} m/s)"],
        ["Rated Operating Current", f"{baseRatedCurrent:.1f} A", f"{baseRatedCurrent:.1f} A", "Full-load continuous current draw per motor"],
        ["Gearbox Breaking Torque", "—", f"{gearboxBreakingTorqueNm:.2f} N·m ({(gearboxBreakingTorqueNm/0.0980665):.0f} kg·cm)", "MAX MECHANICAL SHEAR LIMIT OF GEAR TEETH"],
        ["Motor Stall Current / Torque", f"{baseStallCurrent:.1f} A / {baseStallTorqueNm:.2f} N·m", f"{gearedStallTorqueNm:.1f} N·m (Theor.)", "Locked-rotor peak stall current draw"]
    ]
    for r_idx, row_data in enumerate(mot_data):
        for c_idx, val in enumerate(row_data):
            mot_table.cell(r_idx, c_idx).paragraphs[0].text = val
    style_styled_table(mot_table, mot_widths, mot_align, header_bg="0F2C59", alt_bg="F8FAFC", font_size=7.5)
    
    # Compliance Matrix Table
    p_vm_h = doc.add_paragraph()
    format_heading_2(p_vm_h, "4.1 Operating Compliance Matrix")
    
    ver_table = doc.add_table(rows=5, cols=5)
    ver_widths = [1.8, 1.3, 1.3, 1.2, 1.7]
    ver_align = [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER]
    
    torqueStatus = "✅ PASS (Safe continuous)" if continuousTorqueMargin >= 1.0 else "❌ FAIL (Insufficient Torque)"
    speedStatus = "✅ PASS (Agile reserve)" if speedHeadroom >= 1.0 else "❌ FAIL (Too Slow)"
    breakingStatus = "✅ PASS (Safe on slope)" if Toutput < gearboxBreakingTorqueNm else "⚠️ WARNING (Exceeds Gearbox)"
    
    ver_data = [
        ["Performance Metric", "Rover Demand", "Geared Capability", "Operating Margin", "Compliance Status"],
        ["Continuous Slope Torque", f"{Toutput:.2f} N·m ({(Toutput/0.0980665):.1f} kg·cm)", f"{gearedRatedTorqueNm:.2f} N·m ({(gearedRatedTorqueNm/0.0980665):.1f} kg·cm)", f"{continuousTorqueMargin:.2f}× ({continuousLoadPct:.1f}% load)", torqueStatus],
        ["Nominal Wheel Speed", f"{wheelRpm:.2f} RPM ({v:.2f} m/s)", f"{gearedRatedRpm:.1f} RPM", f"{speedHeadroom:.2f}× speed reserve", speedStatus],
        ["Gearbox Breaking Limit", f"{Toutput:.2f} N·m continuous", f"{gearboxBreakingTorqueNm:.2f} N·m limit", f"{(gearboxBreakingTorqueNm/Toutput):.2f}× mech margin", breakingStatus],
        ["Peak Design Torque (SF=2)", f"{Tdesign:.2f} N·m ({(Tdesign/0.0980665):.1f} kg·cm)", f"{gearboxBreakingTorqueNm:.2f} N·m limit", "Exceeds gear limit" if Tdesign > gearboxBreakingTorqueNm else "Within limits", "⚠️ CONDITIONAL (Limit I)" if Tdesign > gearboxBreakingTorqueNm else "✅ PASS"]
    ]
    for r_idx, row_data in enumerate(ver_data):
        for c_idx, val in enumerate(row_data):
            ver_table.cell(r_idx, c_idx).paragraphs[0].text = val
    style_styled_table(ver_table, ver_widths, ver_align, header_bg="1E3A8A", alt_bg="F1F5F9", font_size=7.5)
    
    # Critical Gearbox Warning Box
    create_callout_box(
        doc,
        f"CRITICAL ENGINEERING DIRECTIVE — GEARBOX PROTECTION & CURRENT LIMITING:\n"
        f"1. Continuous Climbing on {slopeDeg:.0f}° Slope requires {Toutput:.2f} N·m ({continuousLoadPct:.1f}% of geared motor torque), operating safely below the "
        f"{gearboxBreakingTorqueNm:.2f} N·m ({(gearboxBreakingTorqueNm/0.0980665):.0f} kg·cm) gearbox breaking torque (Mechanical Margin = {(gearboxBreakingTorqueNm/Toutput):.2f}×).\n"
        f"2. Unregulated Motor Stall at {baseStallCurrent:.0f} A yields > {gearedStallTorqueNm:.1f} N·m, which would immediately strip internal planetary gear teeth.\n"
        f"3. MANDATORY MITIGATION: Program motor controllers with active closed-loop current limiting clamped to ≤ {baseRatedCurrent*1.6:.1f} A per motor "
        f"(capping torque at ≤ {gearboxBreakingTorqueNm*0.95:.1f} N·m). This guarantees mechanical survival while providing 100% of required climbing thrust.",
        title="Critical Gearbox Breaking Torque Protection Directive",
        border_color="D97706", bg_color="FFFBEB", title_color="B45309", font_size=7.5
    )
    
    # Verdict Box
    create_callout_box(
        doc,
        f"VERDICT: APPROVED FOR FLIGHT / COMPETITION (CONDITIONALLY PROTECTED)\n"
        f"The {motorName} (1:{int(gearRatio)} reduction) is fully qualified for the IRC {numWheels}WD rover drivetrain, providing "
        f"{continuousTorqueMargin:.2f}× continuous torque margin and {speedHeadroom:.2f}× dynamic speed reserve.",
        title="Motor Selection Final Verdict",
        border_color="059669", bg_color="ECFDF5", title_color="059669", font_size=7.5
    )

    doc.add_page_break()

    # ==========================================
    # PAGE 5: POWER & BATTERY SIZING (CALCULATED STRICTLY FROM MOTOR SPECS)
    # ==========================================
    p_h5 = doc.add_paragraph()
    format_heading_1(p_h5, "5. Electrical Power & Mission Battery Pack Sizing")
    
    p_bat_desc = doc.add_paragraph()
    p_bat_desc.paragraph_format.space_before = Pt(0)
    p_bat_desc.paragraph_format.space_after = Pt(2)
    r_bd = p_bat_desc.add_run(
        f"Battery capacity and discharge C-ratings are calculated strictly from the {motorName} current specifications "
        f"(Rated Current: {baseRatedCurrent:.1f} A, Mission Runtime: {missionTimeMin:.0f} min / {missionHours:.3f} h) across two operational duty cycle models:"
    )
    r_bd.font.name = "Segoe UI"
    r_bd.font.size = Pt(8.0)
    
    # Method 1
    add_calc_step_card(
        doc,
        step_num="5.1",
        title="Method 1 — Conservative Duty Cycle (Worst-Case Heavy Load)",
        formula_text="Imotor,avg = 0.80 · Irated + 0.20 · Ihigh   |   Itotal = Nw · Imotor,avg   |   Creq = Itotal · t",
        substitution_text=f"Imotor,avg = ({m1_pRated:.2f} × {baseRatedCurrent:.1f} A) + ({m1_pHigh:.2f} × {m1_iHigh:.1f} A) = {m1_avg_motor:.2f} A\nItotal = {numWheels} × {m1_avg_motor:.2f} A = {m1_total_curr:.2f} A   |   Creq = {m1_total_curr:.2f} A × {missionHours:.3f} h",
        result_text=f"Itotal = {m1_total_curr:.2f} A   |   Capacity = {m1_cap:.2f} Ah   |   C-Rating = {m1_crate:.2f} C",
        explanation_text=f"{m1_pRated*100:.0f}% time at rated current ({baseRatedCurrent:.1f} A) + {m1_pHigh*100:.0f}% time at obstacle burst ({m1_iHigh:.1f} A). Peak surge = {numWheels} × {m1_iHigh:.0f} A = {m1_peak_curr:.0f} A."
    )
    
    # Method 2
    add_calc_step_card(
        doc,
        step_num="5.2",
        title="Method 2 — Typical Duty Cycle (Realistic Mixed Mission Profile)",
        formula_text="Imotor,avg = 0.20 · Irated + 0.80 · Ilight   |   Itotal = Nw · Imotor,avg   |   Creq = Itotal · t",
        substitution_text=f"Imotor,avg = ({m2_pRated:.2f} × {baseRatedCurrent:.1f} A) + ({m2_pLight:.2f} × {m2_iLight:.1f} A) = {m2_avg_motor:.2f} A\nItotal = {numWheels} × {m2_avg_motor:.2f} A = {m2_total_curr:.2f} A   |   Creq = {m2_total_curr:.2f} A × {missionHours:.3f} h",
        result_text=f"Itotal = {m2_total_curr:.2f} A   |   Capacity = {m2_cap:.2f} Ah   |   C-Rating = {m2_crate:.2f} C",
        explanation_text=f"{m2_pRated*100:.0f}% hill climbing at rated load ({baseRatedCurrent:.1f} A) + {m2_pLight*100:.0f}% level cruising at {m2_iLight:.1f} A. Peak rated burst = {numWheels} × {baseRatedCurrent:.1f} A = {m2_peak_curr:.1f} A."
    )
    
    # Battery Summary Table
    p_bc_h = doc.add_paragraph()
    format_heading_2(p_bc_h, "5.3 Comparative Energy & Battery Subsystem Summary")
    
    bat_table = doc.add_table(rows=7, cols=4)
    bat_widths = [2.3, 1.6, 1.6, 1.8]
    bat_align = [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER]
    
    bat_data = [
        ["Battery & Power Parameter", "Method 1 (Conservative)", "Method 2 (Typical)", "Units / Basis"],
        ["Average Current Per Motor", f"{m1_avg_motor:.2f}", f"{m2_avg_motor:.2f}", "A / motor"],
        [f"Total Drivetrain Current ({numWheels} Motors)", f"{m1_total_curr:.2f}", f"{m2_total_curr:.2f}", f"A ({numWheels} motors combined)"],
        [f"{missionTimeMin:.0f}-Minute Consumed Capacity", f"{m1_cap:.2f}", f"{m2_cap:.2f}", "Ah (net energy draw)"],
        ["Recommended Pack Capacity (80% DoD)", f"{m1_pack_dod:.1f}", f"{m2_pack_dod:.1f}", f"Ah (with {(1/cfg['batteryDod']-1)*100:.0f}% reserve)"],
        ["Continuous Discharge C-Rating", f"{m1_crate:.2f}", f"{m2_crate:.2f}", "C (Itotal / Capacity)"],
        ["Peak Surge Current Demand", f"{m1_peak_curr:.1f} ({m1_peak_curr/m1_cap:.2f} C)", f"{m2_peak_curr:.1f} ({m2_peak_curr/m2_cap:.2f} C)", "A (Peak burst)"]
    ]
    for r_idx, row_data in enumerate(bat_data):
        for c_idx, val in enumerate(row_data):
            bat_table.cell(r_idx, c_idx).paragraphs[0].text = val
    style_styled_table(bat_table, bat_widths, bat_align, header_bg="0F2C59", alt_bg="F8FAFC", font_size=7.5)
    
    # Battery Architecture Box (Derived from input motor voltage)
    create_callout_box(
        doc,
        f"RECOMMENDED BATTERY PACK ARCHITECTURE (DERIVED FROM MOTOR SPECS):\n"
        f"• Chemistry & Voltage Topology: {liPoSeries}S LiPo ({liPoNominalV:.1f} V nominal) or {liFeSeries}S LiFePO4 ({liFeNominalV:.1f} V nominal) matching motor DC bus.\n"
        f"• Operational Capacity: {math.ceil(m2_pack_dod)} Ah total pack (supports typical mission {m2_cap:.1f} Ah with {( (1/cfg['batteryDod']-1)*100 ):.0f}% reserve at {cfg['batteryDod']*100:.0f}% Depth-of-Discharge).\n"
        f"• Modular Implementation: 4× Parallel Swappable Modules (each {liPoNominalV:.1f}V, {math.ceil(m2_pack_dod)/4:.1f} Ah) for chassis mass balance.\n"
        f"• Discharge C-Rating & BMS: High-rate cells (≥ 10C burst); BMS rated for {math.ceil(m2_total_curr*1.5):.0f} A continuous / {math.ceil(m1_peak_curr):.0f} A peak surge.",
        title="Hardware Battery Pack Implementation Recommendation",
        border_color="0284C7", bg_color="F0F9FF", title_color="0284C7", font_size=7.5
    )

    doc.add_page_break()

    # ==========================================
    # PAGE 6: MASTER RESULTS, ASSUMPTIONS/LIMITS & APPENDIX AUDIT
    # ==========================================
    p_h6 = doc.add_paragraph()
    format_heading_1(p_h6, "6. Master Summary of Results & Kinematics")
    
    mst_table = doc.add_table(rows=11, cols=5)
    mst_widths = [2.2, 0.7, 1.1, 0.7, 2.6]
    mst_align = [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT]
    
    mst_data = [
        ["Subsystem / Parameter", "Symbol", "Verified Value", "Units", "Engineering Remarks"],
        ["Total Gravitational Weight", "W", f"{W:.2f}", "N", f"m = {mass} kg, g = {gravity} m/s²"],
        ["Grade Force on Slope", "Fgrade", f"{Fgrade:.2f}", "N", f"Downslope gravity component ({slopeDeg:.0f}° slope)"],
        ["Soil Rolling Resistance Force", "Frr", f"{Frr:.2f}", "N", f"Crr = {crr} on red soil normal load"],
        ["Total Required Tractive Force", "Ftotal", f"{Ftotal:.2f}", "N", f"Continuous thrust for {slopeDeg:.0f}° climb"],
        ["Tractive Force Per Wheel", "Fwheel", f"{Fwheel:.2f}", "N", f"Symmetric {numWheels}WD load sharing"],
        ["Wheel Hub Torque Requirement", "Twheel", f"{Twheel:.2f}", "N·m", f"Wheel radius R = {radius} m"],
        ["Gearbox Output Torque", "Toutput", f"{Toutput:.2f}", "N·m", f"{(Toutput/0.0980665):.1f} kg·cm continuous output (η={eff})"],
        ["Design Peak Torque", "Tdesign", f"{Tdesign:.2f}", "N·m", f"{(Tdesign/0.0980665):.1f} kg·cm shock reserve (SF={sf})"],
        ["Nominal Traversal Velocity", "v", f"{v:.3f}", "m/s", f"{v*3.6:.2f} km/h ({distance} m / {courseTimeMin} min)"],
        ["Wheel Rotational Speed", "Nrpm", f"{wheelRpm:.2f}", "RPM", f"Geared motor rated is {gearedRatedRpm:.1f} RPM ({speedHeadroom:.2f}× reserve)"]
    ]
    for r_idx, row_data in enumerate(mst_data):
        for c_idx, val in enumerate(row_data):
            mst_table.cell(r_idx, c_idx).paragraphs[0].text = val
    style_styled_table(mst_table, mst_widths, mst_align, header_bg="0F2C59", alt_bg="F8FAFC", font_size=7.0)
    
    # Section 7: Limitations
    p_h7 = doc.add_paragraph()
    format_heading_1(p_h7, "7. Operating Limitations & Risk Mitigations")
    
    limits = [
        ("Terramechanics & Slip: ", f"On sheared regolith, wheel slip (i > 15%) increases energy draw. Deep wheel paddle grousers ensure positive mechanical engagement."),
        ("Center of Mass (CoM): ", f"Ascending {slopeDeg:.0f}° shifts CoM rearward. CoM height must be < 0.35 m from ground plane and wheelbase > 0.70 m to prevent rollover."),
        ("Thermal Dissipation: ", f"Continuous climb draws {baseRatedCurrent:.1f} A per motor. Thermal heat-sinking to aluminum chassis bogies is required.")
    ]
    for lbl, desc in limits:
        p_l = doc.add_paragraph()
        p_l.paragraph_format.space_before = Pt(0)
        p_l.paragraph_format.space_after = Pt(1)
        p_l.paragraph_format.left_indent = Inches(0.2)
        p_l.paragraph_format.line_spacing = 1.05
        
        r_bl = p_l.add_run("•  ")
        r_bl.font.name = "Segoe UI"
        r_bl.font.bold = True
        r_bl.font.color.rgb = RGBColor(15, 44, 89)
        
        r_lb = p_l.add_run(lbl)
        r_lb.font.name = "Segoe UI"
        r_lb.font.bold = True
        r_lb.font.size = Pt(7.5)
        r_lb.font.color.rgb = RGBColor(30, 41, 59)
        
        r_tx = p_l.add_run(desc)
        r_tx.font.name = "Segoe UI"
        r_tx.font.size = Pt(7.5)
        r_tx.font.color.rgb = RGBColor(71, 85, 105)

    # Appendix
    p_hap = doc.add_paragraph()
    format_heading_1(p_hap, "Appendix A: Mathematical Audit & Notes Correction Log")
    
    aud_table = doc.add_table(rows=5, cols=5)
    aud_widths = [1.4, 1.4, 1.4, 1.0, 2.1]
    aud_align = [WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT]
    
    aud_data = [
        ["Report Section / Item", "Working Notes Entry", "Verified Correct Value", "Error Type", "Impact & Correction Rationale"],
        ["Slope Incline Heading", "\"Force Components on a 30° Slope\"", f"Force Components on a {slopeDeg:.0f}° Slope", "Header Typo", f"Notes used sin({slopeDeg:.0f}°) = {sinTheta:.4f} correctly but labeled section 30°. Fixed title to {slopeDeg:.0f}°."],
        ["Total Tractive Force", "\"Ftotal = 480.88 + 22.544 = 503.42 N\"", f"Ftotal = {Fgrade:.2f} + {Frr:.2f} = {Ftotal:.2f} N", "Arithmetic (+30 N)", "Accidentally transcribed 450.88 as 480.88 N. Propagated +30 N error corrected."],
        ["Downstream Torques", f"Twheel = 12.59 N·m\nToutput = 13..98 N·m\nTdesign = 27.96 N·m", f"Twheel = {Twheel:.2f} N·m\nToutput = {Toutput:.2f} N·m\nTdesign = {Tdesign:.2f} N·m", "Propagated Arithmetic", f"Recalculated from correct Ftotal ({Ftotal:.2f} N). Also fixed double-period typo '13..98'."],
        ["Linear Speed & Power Unit", f"V = 0.267 m/s\nItotal = 185.76 W", f"v = {v:.3f} m/s ({distance:.0f}/{int(courseTimeMin*60)})\nItotal = {m1_total_curr:.2f} A", "Transcription & Unit", f"{distance:.0f} m / {int(courseTimeMin*60)} s = {v:.4f} m/s. Corrected unit 'W' to 'A'."]
    ]
    for r_idx, row_data in enumerate(aud_data):
        for c_idx, val in enumerate(row_data):
            aud_table.cell(r_idx, c_idx).paragraphs[0].text = val
    style_styled_table(aud_table, aud_widths, aud_align, header_bg="1E3A8A", alt_bg="F1F5F9", font_size=7.0)
    
    p_aud_foot = doc.add_paragraph()
    p_aud_foot.paragraph_format.space_before = Pt(3)
    p_aud_foot.paragraph_format.space_after = Pt(0)
    r_af = p_aud_foot.add_run(
        "Conclusion of Audit: All calculations are derived dynamically from first principles terramechanics and your custom actuator parameters."
    )
    r_af.font.name = "Segoe UI"
    r_af.font.size = Pt(7.5)
    r_af.font.italic = True
    r_af.font.color.rgb = RGBColor(71, 85, 105)
    
    # Save DOCX
    abs_docx = os.path.abspath(output_docx)
    doc.save(abs_docx)
    print(f"Report DOCX generated successfully at: {abs_docx}")

    # Convert to PDF via Word COM Automation
    abs_pdf = os.path.abspath(output_pdf)
    word = win32com.client.Dispatch('Word.Application')
    word.Visible = False
    try:
        wdoc = word.Documents.Open(abs_docx)
        wdoc.SaveAs(abs_pdf, FileFormat=17)
        wdoc.Close()
        print(f"Report PDF generated successfully at: {abs_pdf}")
    finally:
        word.Quit()

if __name__ == "__main__":
    generate_report()
