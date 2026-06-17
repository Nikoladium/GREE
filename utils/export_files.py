import csv
from datetime import datetime
from pathlib import Path


def _format_value(value):
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def write_csv(path, rows, columns):
    path = Path(path)
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow([label for _, label in columns])
        for row in rows:
            writer.writerow([_format_value(row.get(key)) for key, _ in columns])


def _pdf_escape(value):
    text = "" if value is None else str(value)
    text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _pdf_money(value):
    return f"{float(value or 0):.2f} EUR"


def _pdf_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y")
    except (TypeError, ValueError):
        return value or ""


def _truncate(value, max_chars):
    text = "" if value is None else str(value)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1] + "."


def _pdf_text(parts, x, y, text, size=9, font="F1"):
    parts.append(f"BT /{font} {size} Tf {x} {y} Td ({_pdf_escape(text)}) Tj ET")


def _pdf_line(parts, x1, y1, x2, y2):
    parts.append(f"{x1} {y1} m {x2} {y2} l S")


def _pdf_rect(parts, x, y, width, height):
    parts.append(f"{x} {y} {width} {height} re S")


def _row_height(row):
    return 38 if row.get("extras_detalle") else 24


def _paginate_rows(rows, max_height=390):
    pages = []
    current = []
    used = 0
    for row in rows:
        height = _row_height(row)
        if current and used + height > max_height:
            pages.append(current)
            current = []
            used = 0
        current.append(row)
        used += height
    pages.append(current)
    return pages or [[]]


def _pdf_page_content(report, rows, page_number, total_pages):
    filters = report["filters"]
    summary = report["summary"]
    parts = ["0.1 w"]

    _pdf_text(parts, 36, 555, "FACTURACION", size=18, font="F2")
    period = f"Periodo: {_pdf_date(filters['date_from'])} a {_pdf_date(filters['date_to'])}"
    generated = f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    _pdf_text(parts, 36, 535, period, size=10, font="F1")
    _pdf_text(parts, 36, 520, generated, size=9, font="F1")

    _pdf_rect(parts, 590, 520, 215, 36)
    _pdf_text(parts, 602, 542, "TOTAL A FACTURAR", size=9, font="F2")
    _pdf_text(parts, 602, 526, _pdf_money(summary["total_facturar"]), size=15, font="F2")

    columns = [
        ("Fecha", 36, 68),
        ("Departamento", 112, 190),
        ("Responsable", 310, 135),
        ("Evento", 452, 160),
        ("Total", 620, 90),
    ]
    header_y = 485
    _pdf_rect(parts, 36, header_y - 8, 774, 22)
    for label, x, _width in columns:
        _pdf_text(parts, x + 3, header_y, label, size=8, font="F2")

    y = 460
    if not rows and page_number == 1:
        _pdf_text(parts, 36, y, "Sin datos para los filtros seleccionados.", size=10, font="F1")

    for row in rows:
        height = _row_height(row)
        _pdf_rect(parts, 36, y - height + 8, 774, height)
        _pdf_text(parts, 39, y, _pdf_date(row["fecha"]), size=8)
        _pdf_text(parts, 115, y, _truncate(f"{row['departamento_codigo']} {row['departamento_nombre']}", 34), size=8)
        _pdf_text(parts, 313, y, _truncate(row["responsable_nombre"], 24), size=8)
        _pdf_text(parts, 455, y, _truncate(row["evento_nombre"], 29), size=8)
        _pdf_text(parts, 623, y, _pdf_money(row["total_facturar"]), size=8, font="F2")
        if row.get("extras_detalle"):
            _pdf_text(parts, 115, y - 14, _truncate(f"Extras: {row['extras_detalle']}", 88), size=7)
        y -= height

    if page_number == total_pages:
        _pdf_line(parts, 560, 62, 810, 62)
        _pdf_text(parts, 560, 44, "TOTAL A FACTURAR", size=10, font="F2")
        _pdf_text(parts, 690, 44, _pdf_money(summary["total_facturar"]), size=12, font="F2")

    _pdf_text(parts, 760, 20, f"Pagina {page_number} de {total_pages}", size=8)
    return "\n".join(parts).encode("latin-1", errors="replace")


def write_pdf(path, report):
    path = Path(path)
    pages = _paginate_rows(report["rows"])
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    ]
    page_object_numbers = []
    total_pages = len(pages)
    for page_index, page_rows in enumerate(pages, start=1):
        content = _pdf_page_content(report, page_rows, page_index, total_pages)
        content_object_number = len(objects) + 2
        page_object_number = len(objects) + 1
        page_object_numbers.append(page_object_number)
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                f"/Contents {content_object_number} 0 R >>"
            ).encode("latin-1")
        )
        objects.append(
            b"<< /Length " + str(len(content)).encode("ascii") + b" >>\nstream\n" + content + b"\nendstream"
        )
    kids = " ".join(f"{number} 0 R" for number in page_object_numbers)
    objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_object_numbers)} >>".encode("latin-1")

    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{number} 0 obj\n".encode("ascii"))
        output.extend(body)
        output.extend(b"\nendobj\n")
    xref_offset = len(output)
    output.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("ascii")
    )
    path.write_bytes(output)
