from html import escape
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    Image as PDFImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.config import (
    BASE_DIR, QUOTE_DIR, COMPANY_NAME, COMPANY_NIT, COMPANY_ADDRESS,
    COMPANY_PHONES, COMPANY_EMAIL, BRAND_ORANGE, BRAND_BLUE, BRAND_GRAPHITE,
    COMPANY_WEBSITE,
)
from app.services.quotes import get_quote
from app.services.settings_service import normalize_options, FONT_SCALE

GRAPHITE = colors.HexColor(BRAND_GRAPHITE)
BLUE = colors.HexColor(BRAND_BLUE)
ORANGE = colors.HexColor(BRAND_ORANGE)
LIGHT = colors.HexColor("#F3F6F8")
GRAY = colors.HexColor("#DADDE1")       # 2.2: fondo gris de títulos de columnas y del TOTAL
GRAY_LINE = colors.HexColor("#B9BEC4")
LINE = colors.HexColor("#D9E2E8")
WHITE = colors.white
LOGO_PATH = BASE_DIR / "app" / "static" / "img" / "construaire_logo.png"
FONT_DIR = BASE_DIR / "app" / "static" / "fonts"


def _register_fonts():
    """Carlito (SIL OFL): tipografía completa incrustada; incluye µ, ñ, tildes y símbolos."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.fonts import addMapping
    try:
        if "Carlito" not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont("Carlito", str(FONT_DIR / "Carlito-Regular.ttf")))
            pdfmetrics.registerFont(TTFont("Carlito-Bold", str(FONT_DIR / "Carlito-Bold.ttf")))
            addMapping("Carlito", 0, 0, "Carlito"); addMapping("Carlito", 1, 0, "Carlito-Bold")
            addMapping("Carlito", 0, 1, "Carlito"); addMapping("Carlito", 1, 1, "Carlito-Bold")
        return "Carlito", "Carlito-Bold"
    except Exception:
        return "Helvetica", "Helvetica-Bold"


FONT, FONT_BOLD = _register_fonts()


def quantity_text(value):
    """Show integers without decimals and fractions without trailing zeros."""
    number = float(value or 0)
    if number.is_integer():
        return str(int(number))
    return f"{number:.6f}".rstrip("0").rstrip(".")


def money(value):
    return "$" + f"{float(value or 0):,.0f}".replace(",", ".")


def _paragraph(text, style):
    return Paragraph(str(text), style)


def generate_quote_pdf(quote_id):
    quote, items = get_quote(quote_id)
    if not quote:
        raise ValueError("No existe la cotización solicitada.")

    path = Path(QUOTE_DIR) / f"{quote['number']}.pdf"
    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=10 * mm,
        bottomMargin=17 * mm,
        title=f"Cotización {quote['number']} — {COMPANY_NAME}",
        author=COMPANY_NAME,
        subject="Oferta comercial de climatización y refrigeración",
    )
    opts = normalize_options(quote.get("pdf_options") or "")
    k = FONT_SCALE.get(opts.get("font_size"), 1.0)   # escala del cuerpo (después de los datos de la empresa)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="CompanyMeta", parent=styles["Normal"], fontName=FONT,
        fontSize=8.0, leading=10.8, textColor=colors.HexColor("#53616C"),
    ))
    styles.add(ParagraphStyle(
        name="QuoteMeta", parent=styles["Normal"], fontName=FONT,
        fontSize=8.8, leading=13.0, textColor=GRAPHITE,
    ))
    styles.add(ParagraphStyle(
        name="QuoteMetaRight", parent=styles["QuoteMeta"], alignment=TA_RIGHT,
    ))
    styles.add(ParagraphStyle(
        name="QuoteTitle", parent=styles["Normal"], fontName=FONT_BOLD,
        fontSize=8.8, leading=10.8, textColor=GRAPHITE, alignment=TA_RIGHT,
    ))
    styles.add(ParagraphStyle(
        name="TableHeadWhite", parent=styles["Normal"], fontName=FONT_BOLD,
        fontSize=7.5 * min(k, 1.15), leading=8.6 * min(k, 1.15), textColor=GRAPHITE,
    ))
    styles.add(ParagraphStyle(
        name="TableCell", parent=styles["Normal"], fontName=FONT,
        fontSize=7.7 * k, leading=9.7 * k, textColor=GRAPHITE,
    ))
    styles.add(ParagraphStyle(name="TableCellCenter", parent=styles["TableCell"], alignment=1))
    styles.add(ParagraphStyle(name="TableHeadCenter", parent=styles["TableHeadWhite"], alignment=1))
    styles.add(ParagraphStyle(name="TableCellRight", parent=styles["TableCell"], alignment=TA_RIGHT))
    styles.add(ParagraphStyle(name="TableHeadRight", parent=styles["TableHeadWhite"], alignment=TA_RIGHT))
    styles.add(ParagraphStyle(
        name="SectionHeading", parent=styles["Normal"], fontName=FONT_BOLD,
        fontSize=9.9 * k, leading=13.0 * k, textColor=GRAPHITE, spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        name="TotalLabel", parent=styles["Normal"], fontName=FONT_BOLD,
        fontSize=9.4 * k, leading=13.0 * k, textColor=GRAPHITE,
    ))
    styles.add(ParagraphStyle(
        name="TotalAmount", parent=styles["TotalLabel"], alignment=TA_RIGHT,
    ))
    styles.add(ParagraphStyle(
        name="Amount", parent=styles["Normal"], fontName=FONT,
        fontSize=8.8 * k, leading=11.5 * k, textColor=GRAPHITE, alignment=TA_RIGHT,
    ))
    styles.add(ParagraphStyle(
        name="Tiny", parent=styles["Normal"], fontName=FONT,
        fontSize=7.2 * k, leading=9.2 * k, textColor=colors.HexColor("#6B7782"),
    ))
    styles.add(ParagraphStyle(
        name="SmallGray", parent=styles["Normal"], fontName=FONT,
        fontSize=8.2 * k, leading=10.8 * k, textColor=colors.HexColor("#53616C"),
    ))

    story = []
    if opts["show_logo"] and LOGO_PATH.exists():
        from reportlab.lib.utils import ImageReader
        img_w, img_h = ImageReader(str(LOGO_PATH)).getSize()
        logo_w = 58 * mm
        logo = PDFImage(str(LOGO_PATH), width=logo_w, height=logo_w * img_h / img_w, hAlign="LEFT")
    else:
        logo = Paragraph(f"<b>{escape(COMPANY_NAME)}</b>", styles["SectionHeading"])

    quote_box = [
        [_paragraph("COTIZACIÓN COMERCIAL", styles["QuoteTitle"])],
        [_paragraph(f"<font size='13'><b>{escape(quote['number'])}</b></font>", styles["QuoteMetaRight"])],
        [_paragraph(f"Fecha: {escape(quote['quote_date'])}", styles["QuoteMetaRight"])],
        [_paragraph(f"Válida hasta: {escape(quote['valid_until'])}", styles["QuoteMetaRight"])],
    ]
    quote_table = Table(quote_box, colWidths=[75 * mm])
    quote_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.55, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, ORANGE),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
    ]))
    company_info = "" if not opts["show_company"] else _paragraph(
        f"<b>{escape(COMPANY_NAME)}</b><br/>"
        f"NIT: {escape(COMPANY_NIT)}<br/>"
        f"{escape(COMPANY_ADDRESS)}<br/>"
        f"Tel. {escape(COMPANY_PHONES)}<br/>"
        f"{escape(COMPANY_EMAIL)}"
        + (f" · {escape(COMPANY_WEBSITE)}" if COMPANY_WEBSITE else ""),
        styles["CompanyMeta"],
    )
    header = Table(
        [[logo, quote_table], [company_info, ""]],
        colWidths=[105 * mm, 81 * mm],
    )
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("SPAN", (1, 0), (1, 1)),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LINEBELOW", (0, -1), (-1, -1), 1.8, ORANGE),
    ]))
    story.extend([header, Spacer(1, 4 * mm)])

    client_name = escape(quote.get("client_name") or "Cliente no especificado")
    client_document = escape(quote.get("client_document") or "—")
    client_phone = escape(quote.get("client_phone") or "—")
    client_email = escape(quote.get("client_email") or "—")
    client_address = escape(quote.get("client_address") or "—")
    client_lines = [f"<b>{client_name}</b>"]
    if opts["show_client_document"]:
        ctype = quote.get('client_type') or ''
        client_lines.append((f"Persona {escape(ctype.lower())} · " if ctype else "") + f"Identificación: {client_document}")
    if opts["show_client_phone"]:
        client_lines.append(f"Teléfono: {client_phone}")
    if opts["show_client_email"]:
        client_lines.append(f"Correo: {client_email}")
    if opts["show_client_address"]:
        client_lines.append(f"Dirección: {client_address}")
    cond_lines = []
    if opts["show_payment"]:
        cond_lines.append(f"<b>Forma de pago:</b> {escape(quote.get('payment_terms') or 'Por acordar')}")
    if opts["show_delivery"]:
        cond_lines.append(f"<b>Tiempo de entrega o ejecución:</b> {escape(quote.get('delivery_time') or 'Por acordar')}")
    if opts["show_validity"]:
        cond_lines.append(f"<b>Oferta válida hasta:</b> {escape(quote['valid_until'])}. Después de esa fecha, precios y "
                          "disponibilidad quedan sujetos a confirmación.")
    head = [_paragraph("<b>INFORMACIÓN DEL CLIENTE</b>", styles["TableCell"])]
    body = [_paragraph("<br/>".join(client_lines), styles["SmallGray"])]
    widths = [186 * mm]
    if cond_lines:
        head.append(_paragraph("<b>CONDICIONES COMERCIALES</b>", styles["TableCell"]))
        body.append(_paragraph("<br/>".join(cond_lines), styles["SmallGray"]))
        widths = [93 * mm, 93 * mm]
    ct = Table([head, body], colWidths=widths)
    ct.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GRAY),
        ("BOX", (0, 0), (-1, -1), 0.55, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([ct, Spacer(1, 4 * mm)])

    is_aiu = quote.get("tax_mode") == "aiu"
    # Columnas elegidas por la usuaria; la descripción toma el ancho que se libera.
    columns = []
    w = lambda base: base   # anchos fijos: la descripción conserva su espacio con cualquier tamaño de letra
    # 2.4: Ítem, Código, (Tipo), Descripción, Unidad, Cant., Vr. unitario, IVA % (solo si hay IVA), Total
    has_tax = (not is_aiu) and any(float(it.get("tax_rate") or 0) > 0 for it in items)
    if opts["col_item"]:
        columns.append(("ÍTEM", w(10.5), lambda it: str(it["_n"])))
    if opts["col_code"]:
        columns.append(("CÓDIGO", w(15), lambda it: escape(str(it.get("code") or "—"))))
    if opts["col_type"]:
        columns.append(("TIPO", w(17), lambda it: escape(str(it["item_type"]))))
    columns.append(("DESCRIPCIÓN", 0, lambda it: escape(str(it.get("description", ""))).replace("\n", "<br/>")))
    columns.append(("UNIDAD", w(16), lambda it: escape(str(it.get("unit") or ""))))
    columns.append(("CANT.", w(12), lambda it: quantity_text(it["quantity"])))
    columns.append(("VR. UNITARIO", w(25), lambda it: money(it["unit_price"])))
    if opts["col_tax"] and has_tax:
        columns.append(("IVA %", w(12), lambda it: f"{quantity_text(it['tax_rate'])}%"))
    columns.append(("TOTAL", w(29), lambda it: money(it["line_total"])))
    fixed = sum(w for _, w, _ in columns)
    widths = [(w or (186 - fixed)) * mm for _, w, _ in columns]
    desc_index = [c[0] for c in columns].index("DESCRIPCIÓN")
    rows = [[_paragraph(title, styles["TableHeadWhite"]) for title, _, _ in columns]]
    for n, item in enumerate(items, 1):
        item["_n"] = n
        rows.append([_paragraph(fn(item), styles["TableCell"]) for _, _, fn in columns])
    table = Table(rows, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GRAY),
        ("FONTNAME", (0, 0), (-1, 0), FONT_BOLD),
        ("GRID", (0, 0), (-1, -1), 0.35, LINE),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, GRAY_LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ALIGN", (desc_index + 1, 1), (-1, -1), "RIGHT"),
    ]))
    money_cols = [i for i, c in enumerate(columns) if c[0] in ("VR. UNITARIO", "TOTAL")]
    for r in rows:
        for i in money_cols:
            r[i].style = styles["TableHeadRight"] if r is rows[0] else styles["TableCellRight"]
    if opts["col_item"]:
        for r in rows:
            r[0].style = styles["TableCellCenter"] if r is not rows[0] else styles["TableHeadCenter"]
    story.extend([table, Spacer(1, 5 * mm)])

    # ---- Totales (simplificados) ----
    totals = [[_paragraph("Subtotal", styles["SmallGray"]), _paragraph(money(quote["subtotal"]), styles["Amount"])]]
    if float(quote.get("discount") or 0):
        totals.append([_paragraph("Descuento", styles["SmallGray"]), _paragraph("-" + money(quote["discount"]), styles["Amount"])])
    if is_aiu:
        for label, pct_key, value_key in (("Administración", "aiu_admin_pct", "aiu_admin"),
                                          ("Imprevistos", "aiu_contingency_pct", "aiu_contingency"),
                                          ("Utilidad", "aiu_profit_pct", "aiu_profit")):
            totals.append([_paragraph(f"{label} ({quantity_text(quote.get(pct_key))}%)", styles["SmallGray"]),
                           _paragraph(money(quote.get(value_key)), styles["Amount"])])
    if quote.get("tax_mode") == "exento":
        totals.append([_paragraph("IVA (exento)", styles["SmallGray"]), _paragraph(money(0), styles["Amount"])])
    else:
        totals.append([_paragraph("IVA", styles["SmallGray"]), _paragraph(money(quote.get("tax_amount") or 0), styles["Amount"])])
    if not opts["show_breakdown"]:
        totals = []
    total_label = "TOTAL" if opts["show_breakdown"] or not float(quote.get("tax_amount") or 0) else "TOTAL (IVA incluido)"
    totals.append([_paragraph(total_label, styles["TotalLabel"]),
                   _paragraph(money(quote["total"]), styles["TotalAmount"])])
    tt = Table(totals, colWidths=[46 * mm, 36 * mm], hAlign="RIGHT")
    tt.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, -1), (-1, -1), GRAY),
        ("BOX", (0, -1), (-1, -1), 0.6, GRAY_LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))

    def as_html(text):
        return escape(text.strip()).replace("\n", "<br/>")

    # ---- Observaciones: justo debajo de la tabla, al lado de los totales ----
    obs_parts = []
    if (quote.get("notes") or "").strip():
        obs_parts.append(as_html(quote["notes"]))
    if quote.get("show_exclusions", 1) and (quote.get("exclusions") or "").strip():
        obs_parts.append(as_html(quote["exclusions"]))
    if obs_parts:
        obs = [_paragraph("OBSERVACIONES", styles["SectionHeading"]),
               _paragraph("<br/>".join(obs_parts), styles["SmallGray"])]
        below = Table([[obs, tt]], colWidths=[104 * mm, 82 * mm])
        below.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 10),
            ("RIGHTPADDING", (1, 0), (1, 0), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.extend([below, Spacer(1, 5 * mm)])
    else:
        story.extend([tt, Spacer(1, 5 * mm)])

    # ---- Garantía (opcional por cotización) ----
    def full_width(flowables):
        """Alinea los bloques de texto con el borde de las tablas."""
        block = Table([[flowables]], colWidths=[186 * mm])
        block.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                   ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        return block

    if quote.get("show_warranty", 1) and (quote.get("warranty_terms") or "").strip():
        story.append(KeepTogether([full_width([_paragraph("GARANTÍA", styles["SectionHeading"]),
                                               _paragraph(as_html(quote["warranty_terms"]), styles["SmallGray"])])]))
        story.append(Spacer(1, 4 * mm))

    # ---- Secciones que la usuaria agrega libremente ----
    for sec in opts["extra_sections"]:
        block = []
        if sec["title"]:
            block.append(_paragraph(escape(sec["title"].upper()), styles["SectionHeading"]))
        if sec["text"]:
            block.append(_paragraph(as_html(sec["text"]), styles["SmallGray"]))
        story.append(KeepTogether([full_width(block)]))
        story.append(Spacer(1, 4 * mm))

    # ---- Firma de aceptación (opcional) ----
    if opts["show_signature"]:
        sign = Table([
            [_paragraph("", styles["SmallGray"]), "", _paragraph("", styles["SmallGray"])],
            [_paragraph(f"<b>{escape(COMPANY_NAME)}</b><br/>Firma y sello", styles["SmallGray"]), "",
             _paragraph(f"<b>Acepto la oferta</b> · {client_name}<br/>Firma, nombre y fecha", styles["SmallGray"])],
        ], colWidths=[83 * mm, 20 * mm, 83 * mm], rowHeights=[14 * mm, None])
        sign.setStyle(TableStyle([
            ("LINEBELOW", (0, 0), (0, 0), 0.8, GRAPHITE), ("LINEBELOW", (2, 0), (2, 0), 0.8, GRAPHITE),
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(KeepTogether([sign]))
        story.append(Spacer(1, 5 * mm))

    # ---- Nota breve de tratamiento de datos (Ley 1581 de 2012) ----
    if opts["show_data_note"]:
        from app.services.settings_service import text_defaults
        note = (text_defaults().get("data_note") or "").strip()
        if note:
            story.append(full_width([_paragraph(
                "<b>Tratamiento de datos:</b> " + escape(note).replace("\n", "<br/>"), styles["Tiny"])]))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(LINE)
        canvas.line(15 * mm, 12 * mm, letter[0] - 15 * mm, 12 * mm)
        canvas.setFont(FONT, 7.5)
        canvas.setFillColor(colors.HexColor("#53616C"))
        canvas.drawString(15 * mm, 7 * mm, f"{COMPANY_NAME} · {COMPANY_NIT}")
        canvas.drawRightString(letter[0] - 15 * mm, 7 * mm, f"Página {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    from app.repositories.quote_repository import set_pdf_path
    set_pdf_path(quote_id, path)
    return path
