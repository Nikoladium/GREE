from collections import defaultdict
from datetime import date, datetime
import os
from pathlib import Path
import subprocess
import sys

from models import export_repository
from utils import export_files


DETAIL_COLUMNS = [
    ("reserva_id", "ID reserva"),
    ("fecha", "Fecha"),
    ("departamento_codigo", "Codigo departamento"),
    ("responsable_nombre", "Responsable"),
    ("solicitante_nombre", "Solicitante"),
    ("evento_nombre", "Tipo de evento"),
    ("pax", "Comensales"),
    ("precio_unitario_servicio", "Precio unitario servicio"),
    ("total_servicio", "Total servicio"),
    ("extras_detalle", "Extras"),
    ("total_extras", "Total extras"),
    ("total_facturar", "Total a facturar"),
    ("comentarios_excepcion", "Comentarios"),
]


def default_date_range(today=None):
    today = today or date.today()
    return today.replace(day=1).isoformat(), today.isoformat()


def _parse_date(value, field_name):
    """Convierte el valor a date sin depender de zona horaria del sistema."""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value, None
    if isinstance(value, datetime):
        return value.date(), None
    if not value or not str(value).strip():
        return None, f"{field_name} es obligatorio."

    raw_value = str(value).strip().split("T", 1)[0]
    try:
        return datetime.strptime(raw_value, "%Y-%m-%d").date(), None
    except ValueError:
        return None, f"{field_name} debe tener formato AAAA-MM-DD."


def _clean_filter(value):
    if value in (None, "", "todos"):
        return None
    return value


def normalize_filters(raw_filters):
    start_date, error = _parse_date(raw_filters.get("date_from"), "Fecha desde")
    if error:
        return None, error
    end_date, error = _parse_date(raw_filters.get("date_to"), "Fecha hasta")
    if error:
        return None, error
    if start_date > end_date:
        return None, "La fecha desde no puede ser posterior a la fecha hasta."

    return {
        "date_from": start_date.isoformat(),
        "date_to": end_date.isoformat(),
        "department_code": _clean_filter(raw_filters.get("department_code")),
        "responsible_code": _clean_filter(raw_filters.get("responsible_code")),
        "requester_id": _clean_filter(raw_filters.get("requester_id")),
        "event_id": _clean_filter(raw_filters.get("event_id")),
        "category": _clean_filter(raw_filters.get("category")),
        "space_id": _clean_filter(raw_filters.get("space_id")),
        "only_with_extras": bool(raw_filters.get("only_with_extras")),
    }, None


def get_filter_options():
    return export_repository.fetch_export_filter_options()


def _sum_rows(rows, key):
    return round(sum(float(row.get(key) or 0) for row in rows), 2)


def _group_totals(rows, key, label_key):
    grouped = defaultdict(lambda: {"reservas": 0, "comensales": 0, "total_servicio": 0.0, "total_extras": 0.0, "total_facturar": 0.0})
    labels = {}
    for row in rows:
        group_key = row.get(key) or ""
        labels[group_key] = row.get(label_key) or group_key or "Sin dato"
        item = grouped[group_key]
        item["reservas"] += 1
        item["comensales"] += int(row.get("pax") or 0)
        item["total_servicio"] += float(row.get("total_servicio") or 0)
        item["total_extras"] += float(row.get("total_extras") or 0)
        item["total_facturar"] += float(row.get("total_facturar") or 0)
    result = []
    for group_key, values in grouped.items():
        result.append(
            {
                "codigo": group_key,
                "nombre": labels[group_key],
                "reservas": values["reservas"],
                "comensales": values["comensales"],
                "total_servicio": round(values["total_servicio"], 2),
                "total_extras": round(values["total_extras"], 2),
                "total_facturar": round(values["total_facturar"], 2),
            }
        )
    return sorted(result, key=lambda item: item["total_facturar"], reverse=True)


def build_report(raw_filters):
    filters, error = normalize_filters(raw_filters)
    if error:
        return {"ok": False, "message": error}

    rows = export_repository.fetch_billing_rows(filters)
    pending_count = export_repository.fetch_pending_count_for_period(
        filters["date_from"], filters["date_to"]
    )
    total_facturar = _sum_rows(rows, "total_facturar")
    total_reservas = len(rows)
    total_comensales = sum(int(row.get("pax") or 0) for row in rows)
    summary = {
        "reservas": total_reservas,
        "comensales": total_comensales,
        "total_servicio": _sum_rows(rows, "total_servicio"),
        "total_extras": _sum_rows(rows, "total_extras"),
        "total_facturar": total_facturar,
    }
    return {
        "ok": True,
        "filters": filters,
        "rows": rows,
        "columns": DETAIL_COLUMNS,
        "summary": summary,
        "pending_approval_count": pending_count,
        "by_department": _group_totals(rows, "departamento_codigo", "departamento_nombre"),
        "by_event": _group_totals(rows, "evento_id", "evento_nombre"),
        "by_responsible": _group_totals(rows, "responsable_codigo", "responsable_nombre"),
    }


def _report_basename(filters):
    return f"facturacion_{filters['date_from']}_{filters['date_to']}"


def _default_export_dir():
    downloads = Path.home() / "Downloads"
    if downloads.exists():
        return downloads
    return Path.home()


def _open_file(path):
    if sys.platform.startswith("win"):
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def _available_path(path):
    if not path.exists():
        return path
    for index in range(2, 1000):
        candidate = path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    return path.with_name(f"{path.stem}_{datetime.now().strftime('%H%M%S')}{path.suffix}")


def export_report(raw_filters, file_type, open_after=True):
    report = build_report(raw_filters)
    if not report["ok"]:
        return report

    export_dir = _default_export_dir()
    export_dir.mkdir(exist_ok=True)
    basename = _report_basename(report["filters"])
    if file_type == "csv":
        path = _available_path(export_dir / f"{basename}.csv")
        export_files.write_csv(path, report["rows"], DETAIL_COLUMNS)
    elif file_type == "pdf":
        path = _available_path(export_dir / f"{basename}.pdf")
        export_files.write_pdf(path, report)
    else:
        return {"ok": False, "message": "Formato de exportacion no soportado."}

    if open_after:
        _open_file(str(path))

    return {"ok": True, "path": str(path), "report": report}
