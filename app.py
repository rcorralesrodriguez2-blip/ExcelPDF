from io import BytesIO
import json

from flask import Flask, jsonify, render_template, request, send_file
from openpyxl import load_workbook
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, TableStyle

app = Flask(__name__, template_folder="templetes", static_folder="templetes/statis", static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024
ALLOWED_EXTENSIONS = {"xlsx", "xlsm"}


def _allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _cell_value(value):
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%d/%m/%Y %H:%M")
    return str(value)


def _pdf_text(value, max_chars=2000):
    text = _cell_value(value).replace("\x00", "").strip()
    if len(text) > max_chars:
        text = f"{text[:max_chars - 3]}..."
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")


def _organized_rows(sheet):
    source_rows = []
    for row in sheet.iter_rows(values_only=True):
        values = [_cell_value(value).strip() for value in row]
        if any(values):
            source_rows.append(values)
    if not source_rows:
        return []

    last_column = max(index for row in source_rows for index, value in enumerate(row) if value)
    rows = [row[:last_column + 1] for row in source_rows]
    used_columns = [index for index in range(last_column + 1) if any(row[index] for row in rows)]
    return [[row[index] for index in used_columns] for row in rows]


def _workbook_to_pdf(file_storage, selected_sheets=None):
    workbook = load_workbook(file_storage.stream, read_only=True, data_only=True)
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("SheetTitle", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=14, textColor=colors.HexColor("#19324d"), spaceAfter=5)
    cell_style = ParagraphStyle("Cell", parent=styles["BodyText"], fontName="Helvetica", fontSize=7, leading=9, textColor=colors.HexColor("#263746"), wordWrap="CJK")
    header_style = ParagraphStyle("Header", parent=cell_style, fontName="Helvetica-Bold", textColor=colors.white, alignment=TA_CENTER)
    document = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
    story = []

    sheets = [sheet for sheet in workbook.worksheets if selected_sheets is None or sheet.title in selected_sheets]
    if not sheets:
        workbook.close()
        raise ValueError("Selecciona al menos una hoja para continuar.")
    for sheet_index, sheet in enumerate(sheets):
        if sheet_index:
            story.append(PageBreak())
        story.append(Paragraph(sheet.title, title_style))
        rows = _organized_rows(sheet)
        if not rows:
            story.append(Paragraph("Esta hoja no contiene datos.", cell_style))
            continue
        column_count = len(rows[0])
        rows = [row + [""] * (column_count - len(row)) for row in rows]
        max_chars = max(60, min(500, 1800 // column_count))
        rows = [[_pdf_text(value, max_chars) for value in row] for row in rows]
        available_width = A4[1] - 24 * mm
        content_widths = [max(1, max(len(row[index]) for row in rows)) for index in range(column_count)]
        width_total = sum(content_widths)
        column_widths = [available_width * width / width_total for width in content_widths]
        table_data = []
        for row_index, row in enumerate(rows):
            style = header_style if row_index == 0 else cell_style
            table_data.append([Paragraph(value, style) for value in row])
        table = LongTable(table_data, colWidths=column_widths, repeatRows=1, splitByRow=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#167d8d")),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#c9d5dc")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f6f7")]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.extend([table, Spacer(1, 8)])
    document.build(story)
    workbook.close()
    return buffer.getvalue()


def _merge_pdfs(pdf_bytes):
    writer = PdfWriter()
    for pdf in pdf_bytes:
        reader = PdfReader(BytesIO(pdf))
        for page in reader.pages:
            writer.add_page(page)
    output = BytesIO()
    writer.write(output)
    output.seek(0)
    return output


@app.route("/")
def inicio():
    return render_template("index.html")


@app.post("/api/sheets")
def list_sheets():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify(error="No se recibió ningún archivo."), 400
    if not _allowed_file(file.filename):
        return jsonify(error="Solo se admiten archivos .xlsx o .xlsm."), 400
    try:
        workbook = load_workbook(file.stream, read_only=True, data_only=True)
        sheets = workbook.sheetnames
        workbook.close()
        return jsonify(sheets=sheets)
    except Exception as error:
        return jsonify(error=f"No se pudo leer el archivo: {error}"), 422


@app.post("/api/convert")
def convert_files():
    files = [file for file in request.files.getlist("files") if file.filename]
    if not files:
        return jsonify(error="Selecciona al menos un archivo Excel."), 400
    if any(not _allowed_file(file.filename) for file in files):
        return jsonify(error="Solo se admiten archivos .xlsx o .xlsm."), 400
    try:
        sheet_selection = request.form.get("sheet_selection", "[]")
        selected_by_file = json.loads(sheet_selection)
        if not isinstance(selected_by_file, list) or len(selected_by_file) != len(files):
            raise ValueError("La selección de hojas no coincide con los archivos.")
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return jsonify(error=f"Selección de hojas no válida: {error}"), 400
    try:
        converted_pdfs = [_workbook_to_pdf(file, selected_by_file[index]) for index, file in enumerate(files)]
        merged_pdf = _merge_pdfs(converted_pdfs) if len(files) >= 2 else BytesIO(converted_pdfs[0])
    except Exception as error:
        app.logger.exception("No se pudo convertir el archivo Excel")
        return jsonify(error=f"No se pudo procesar el archivo: {error}"), 422
    filename = "excel-consolidado.pdf" if len(files) >= 2 else "excel-convertido.pdf"
    return send_file(merged_pdf, mimetype="application/pdf", as_attachment=True, download_name=filename)


if __name__ == "__main__":
    app.run(debug=True)