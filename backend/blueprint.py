from io import BytesIO
from typing import Any
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _build_bar_diagram(calming: dict[str, Any]) -> Drawing:
    """Render a to-scale top-down vector schematic of the logarithmic speed bars."""
    w = 182 * mm
    h = 38 * mm
    d = Drawing(w, h)

    d.add(Rect(0, 0, w, h, fillColor=colors.HexColor("#F8F8F8"), strokeColor=colors.HexColor("#222222"), strokeWidth=0.8))

    road_x = 12 * mm
    road_w = 148 * mm
    road_y = 10 * mm
    road_h = 17 * mm
    d.add(Rect(road_x, road_y, road_w, road_h, fillColor=colors.HexColor("#1E1E1E"), strokeColor=colors.black, strokeWidth=0.6))

    d.add(Line(road_x, road_y + 1.2 * mm, road_x + road_w, road_y + 1.2 * mm, strokeColor=colors.white, strokeWidth=0.8))
    d.add(Line(road_x, road_y + road_h - 1.2 * mm, road_x + road_w, road_y + road_h - 1.2 * mm, strokeColor=colors.white, strokeWidth=0.8))
    d.add(
        Line(
            road_x,
            road_y + road_h / 2,
            road_x + road_w,
            road_y + road_h / 2,
            strokeColor=colors.HexColor("#BBBBBB"),
            strokeWidth=0.6,
            strokeDashArray=[4, 4],
        )
    )

    hz_x = road_x + road_w
    hz_w = 18 * mm
    d.add(Rect(hz_x, road_y, hz_w, road_h, fillColor=colors.HexColor("#D9D9D9"), strokeColor=colors.black, strokeWidth=0.6))
    d.add(String(hz_x + 2.2 * mm, road_y + 9.5 * mm, "HAZARD", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.black))
    d.add(String(hz_x + 3.0 * mm, road_y + 5.2 * mm, "ENTRY", fontName="Helvetica-Bold", fontSize=6.5, fillColor=colors.black))

    positions = calming.get("bar_positions_m", [])
    zone_len = max(float(calming.get("zone_length_m", 100.0)), 1.0)
    usable_x0 = road_x + 4 * mm
    usable_w = road_w - 8 * mm

    for pos in positions:
        frac = min(max(float(pos) / zone_len, 0.0), 1.0)
        bx = usable_x0 + frac * usable_w
        d.add(
            Rect(
                bx,
                road_y + 1.6 * mm,
                1.35 * mm,
                road_h - 3.2 * mm,
                fillColor=colors.HexColor("#F5C400"),
                strokeColor=colors.HexColor("#F5C400"),
                strokeWidth=0.2,
            )
        )

    arrow_y = road_y + road_h + 4.5 * mm
    d.add(Line(road_x + 2 * mm, arrow_y, road_x + 34 * mm, arrow_y, strokeColor=colors.black, strokeWidth=1.0))
    d.add(Polygon([road_x + 34 * mm, arrow_y + 1.4 * mm, road_x + 38 * mm, arrow_y, road_x + 34 * mm, arrow_y - 1.4 * mm], fillColor=colors.black, strokeColor=colors.black))
    d.add(String(road_x + 40 * mm, arrow_y - 1.2 * mm, "TRAFFIC APPROACH DIRECTION (LOGARITHMIC COMPRESSION)", fontName="Helvetica-Bold", fontSize=6.8, fillColor=colors.black))

    dim_y = 4.2 * mm
    d.add(Line(usable_x0, dim_y, usable_x0 + usable_w, dim_y, strokeColor=colors.HexColor("#333333"), strokeWidth=0.7))
    d.add(Line(usable_x0, dim_y - 1.5 * mm, usable_x0, dim_y + 1.5 * mm, strokeColor=colors.black, strokeWidth=0.7))
    d.add(Line(usable_x0 + usable_w, dim_y - 1.5 * mm, usable_x0 + usable_w, dim_y + 1.5 * mm, strokeColor=colors.black, strokeWidth=0.7))
    d.add(
        String(
            road_x + 36 * mm,
            dim_y + 1.5 * mm,
            f"Total Zone: {calming['zone_length_m']} m  |  {calming['num_bars']} Bars (300 mm wide)  |  Gap: {calming['first_gap_m']} m -> {calming['last_gap_m']} m",
            fontName="Helvetica-Bold",
            fontSize=6.6,
            fillColor=colors.black,
        )
    )

    return d


def generate_pwd_blueprint_pdf(audit: dict[str, Any], trap: dict[str, Any]) -> bytes:
    """Generate a single-page IRC:35-2015 PWD Engineering Spec Sheet PDF."""
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=11 * mm,
        bottomMargin=11 * mm,
        title=f"VEGANK PWD Spec - {trap['trap_id']}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "VegankTitle",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=14.5,
        leading=17,
        textColor=colors.white,
    )
    subtitle_style = ParagraphStyle(
        "VegankSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=10.5,
        textColor=colors.HexColor("#D4D4D4"),
    )
    section_style = ParagraphStyle(
        "SectionHead",
        parent=styles["Normal"],
        fontName="Times-Bold",
        fontSize=10,
        leading=12.5,
        spaceBefore=5,
        spaceAfter=3,
        textColor=colors.black,
    )
    cell_label = ParagraphStyle(
        "CellLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.4,
        leading=9.5,
        textColor=colors.black,
    )
    cell_val = ParagraphStyle(
        "CellVal",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.4,
        leading=9.5,
        textColor=colors.HexColor("#111111"),
    )
    cell_val_right = ParagraphStyle(
        "CellValRight",
        parent=cell_val,
        alignment=TA_RIGHT,
    )
    cell_bold_right = ParagraphStyle(
        "CellBoldRight",
        parent=cell_label,
        alignment=TA_RIGHT,
    )
    cell_head = ParagraphStyle(
        "CellHead",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        textColor=colors.white,
    )
    cell_head_right = ParagraphStyle(
        "CellHeadRight",
        parent=cell_head,
        alignment=TA_RIGHT,
    )
    body_small = ParagraphStyle(
        "BodySmall",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.4,
        leading=9.8,
        textColor=colors.HexColor("#222222"),
    )

    corridor = audit["corridor"]
    calming = trap["calming"]
    story = []

    # 1. Header Banner
    banner_data = [
        [
            Paragraph(f"VEGANK  |  PWD PERCEPTUAL CALMING WORK ORDER ({trap['trap_id']})", title_style),
            Paragraph(f"<b>SEVERITY:</b> {trap['severity']}<br/><b>STANDARD:</b> IRC:73 / IRC:35-2015", subtitle_style),
        ],
        [
            Paragraph(f"{corridor['name']}  —  {corridor['region']}", subtitle_style),
            Paragraph(f"Audit Date: {audit.get('fetched_at', 'Live Scan')}", subtitle_style),
        ],
    ]
    banner = Table(banner_data, colWidths=[126 * mm, 56 * mm])
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#111111")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 6),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 4))

    # 2. Site Telemetry & Physics Audit Grid (auto-wrapped Paragraphs)
    story.append(Paragraph("1. SITE COORDINATES & DESIGN CONSISTENCY AUDIT (IRC:73 / LAMM CRITERIA)", section_style))
    settlement_label = (
        f"{trap['nearest_settlement']} ({trap['settlement_kind']})"
        if trap.get("nearest_settlement")
        else "Open Rural Corridor (No Mapped Settlement)"
    )
    v_low, v_high = trap["v_safe_band_kmh"]

    raw_meta = [
        ("GPS Coordinates", f"{trap['lat']:.6f} N, {trap['lon']:.6f} E", "Predicted Approach (V85)", f"{trap['v85_approach_kmh']} km/h"),
        ("Corridor Chainage", f"Km {trap['km']}  (Elev: {trap['elev_m']} m)", "Physics-Safe Speed (Mid)", f"{trap['v_safe_mid_kmh']} km/h"),
        ("Hazard Classification", trap["trap_type"], "Safe Speed Band (e=0..7%)", f"{v_low} to {v_high} km/h"),
        ("Horizontal Radius (R)", f"{trap['radius_m']} m", "Speed Discrepancy (dV85)", f"<b>{trap['delta_v85_kmh']} km/h  [{trap['severity']}]</b>"),
        ("Longitudinal Grade (G)", f"{trap['grade_pct']}%", "Lamm Consistency Rating", trap["lamm_class"]),
        ("Nearest Settlement", settlement_label, "OSM Node Confidence", f"{trap['data_confidence']} (~{trap['osm_node_gap_m']} m gap)"),
    ]
    meta_rows = [
        [Paragraph(a, cell_label), Paragraph(b, cell_val), Paragraph(c, cell_label), Paragraph(d, cell_val)]
        for a, b, c, d in raw_meta
    ]
    meta_table = Table(meta_rows, colWidths=[35 * mm, 56 * mm, 40 * mm, 51 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFEFEF")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EFEFEF")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#888888")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 4))

    # 3. Vector Blueprint Diagram
    story.append(Paragraph("2. LOGARITHMIC OPTICAL SPEED-BAR LAYOUT SCHEMATIC (NOT TO LATERAL SCALE)", section_style))
    story.append(_build_bar_diagram(calming))
    story.append(Spacer(1, 3))

    # 4. Two-Column Field Chalk-Line Placement Schedule
    story.append(Paragraph("3. FIELD MARKING SCHEDULE (MEASURE FROM START OF TREATMENT ZONE)", section_style))
    positions = calming["bar_positions_m"]
    spacings = calming["bar_spacings_m"]
    n_bars = len(positions)
    half = (n_bars + 1) // 2

    sched_rows = [["Bar #", "Distance (m)", "Gap to Next (m)", "Bar #", "Distance (m)", "Gap to Next (m)"]]
    for i in range(half):
        left_gap = f"{spacings[i]:.2f} m" if i < len(spacings) else "HAZARD ENTRY"
        row = [f"B-{i + 1:02d}", f"{positions[i]:.2f} m", left_gap]
        j = i + half
        if j < n_bars:
            right_gap = f"{spacings[j]:.2f} m" if j < len(spacings) else "HAZARD ENTRY"
            row.extend([f"B-{j + 1:02d}", f"{positions[j]:.2f} m", right_gap])
        else:
            row.extend(["", "", ""])
        sched_rows.append(row)

    sched_table = Table(sched_rows, colWidths=[22 * mm, 34 * mm, 35 * mm, 22 * mm, 34 * mm, 35 * mm])
    sched_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A1A1A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.4),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F5F5")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#999999")),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ]
        )
    )
    story.append(sched_table)
    story.append(Spacer(1, 4))

    # 5. Bill of Quantities (BOQ) & Impact Summary (auto-wrapped Paragraphs)
    story.append(Paragraph("4. BILL OF QUANTITIES (BOQ) & EXPECTED SAFETY IMPACT", section_style))
    boq_rows = [
        [
            Paragraph("Item / Specification", cell_head),
            Paragraph("Quantity / Engineering Metric", cell_head),
            Paragraph("Est. Cost (INR)", cell_head_right),
        ],
        [
            Paragraph("Hot-Applied Retro-Reflective Thermoplastic Paint (IRC:35-2015, 3.0 mm + Glass Beads)", cell_val),
            Paragraph(f"{calming['paint_area_sqm']} sq.m ({calming['num_bars']} bars x 0.30 m x {calming['approach_width_m']} m)", cell_val),
            Paragraph(f"Rs. {calming['paint_cost_inr']:,}", cell_val_right),
        ],
        [
            Paragraph("Surface Cleaning, Tack Coat Primer, Chalk Stenciling & Traffic Cones", cell_val),
            Paragraph("1 Site Mobilization", cell_val),
            Paragraph(f"Rs. {calming['mobilization_inr']:,}", cell_val_right),
        ],
        [
            Paragraph("TOTAL PERCEPTUAL CALMING SITE COST (vs. Rs. 10,00,000 Speed Radar Gantry)", cell_label),
            Paragraph(f"<b>{calming['cost_savings_pct']}% CapEx Savings</b> | Est. Speed Drop: -{calming['expected_speed_drop_kmh']} km/h", cell_val),
            Paragraph(f"Rs. {calming['total_cost_inr']:,}", cell_bold_right),
        ],
    ]
    boq_table = Table(boq_rows, colWidths=[86 * mm, 64 * mm, 32 * mm])
    boq_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1A1A1A")),
                ("BACKGROUND", (0, 3), (-1, 3), colors.HexColor("#E8E8E8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#888888")),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(boq_table)
    story.append(Spacer(1, 4))

    # 6. Field Verification & Engineering Limitations Footer
    story.append(Paragraph("5. MANDATORY 10-MINUTE PWD FIELD VERIFICATION & ASSUMPTIONS", section_style))
    caveats = (
        "<b>Pre-Painting Checklist:</b> (1) Verify actual road banking/superelevation (e) with a digital inclinometer—OSM/DEM cannot "
        "measure cross-slope directly. (2) Inspect for temporary roadside obstructions (parked trucks, foliage, encroachments) blocking sight distance. "
        "(3) Apply glass-bead drop-on coating per IRC:35-2015 to mitigate monsoon night glare and pair with IRC:67 warning signage to counter daily commuter habituation."
    )
    story.append(Paragraph(caveats, body_small))

    doc.build(story)
    return buf.getvalue()