"""Recursos de exportación reutilizables para los módulos de Cotizaire."""
from io import BytesIO, StringIO
import csv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

def table_to_excel(columns, rows, sheet_title="Datos", number_formats=None):
    """Retorna un XLSX con encabezados de alto contraste, filtros y primera fila congelada."""
    number_formats = number_formats or {}
    wb = Workbook()
    ws = wb.active
    ws.title = (sheet_title or "Datos")[:31]
    ws.append(list(columns))
    for row in rows:
        if isinstance(row, dict):
            ws.append([row.get(c, "") for c in columns])
        else:
            ws.append(list(row))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor="303942")
        cell.font = Font(name="Aptos", size=10, bold=True, color="FFFFFF")
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        cell.border = Border(bottom=Side(style="medium", color="D95724"))
    ws.row_dimensions[1].height = 30
    for idx, column in enumerate(columns, 1):
        values = [str(column)] + [str(ws.cell(r, idx).value or "") for r in range(2, min(ws.max_row, 100)+1)]
        width = min(36, max(13, max((len(v) for v in values), default=10) + 2))
        ws.column_dimensions[get_column_letter(idx)].width = width
        fmt = number_formats.get(column)
        if fmt:
            for r in range(2, ws.max_row + 1):
                ws.cell(r, idx).number_format = fmt
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()

def table_to_csv(columns, rows):
    buffer = StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(columns)
    for row in rows:
        if isinstance(row, dict):
            writer.writerow([row.get(c, "") for c in columns])
        else:
            writer.writerow(list(row))
    return ("\ufeff" + buffer.getvalue()).encode("utf-8")

def table_to_pdf(title, columns, rows, company_name=""):
    """Genera un PDF genérico de tabla para reutilizar en reportes futuros."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from html import escape

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter), leftMargin=12*mm, rightMargin=12*mm, topMargin=12*mm, bottomMargin=12*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TableReportHead", parent=styles["Normal"], fontName="Helvetica-Bold",
                              fontSize=7, leading=8, textColor=colors.white))
    styles.add(ParagraphStyle(name="TableReportCell", parent=styles["Normal"], fontName="Helvetica",
                              fontSize=7, leading=9, textColor=colors.HexColor("#303942")))
    story = [Paragraph(escape(company_name or "Cotizaire"), styles["Heading3"]),
             Paragraph(escape(title), styles["Title"]), Spacer(1, 5*mm)]
    table_data = [[Paragraph(escape(str(c)), styles["TableReportHead"]) for c in columns]]
    for row in rows:
        values = [row.get(c, "") for c in columns] if isinstance(row, dict) else list(row)
        table_data.append([Paragraph(escape(str(v if v is not None else "")), styles["TableReportCell"]) for v in values])
    widths = [(landscape(letter)[0]-24*mm)/max(1,len(columns))]*len(columns)
    table = Table(table_data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#303942")),
        ("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#D9E2E8")),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F3F6F8")]),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),
        ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5),
    ]))
    story.append(table)
    doc.build(story)
    return buffer.getvalue()
