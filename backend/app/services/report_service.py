"""CSV and PDF reports generated from database records (PDF written by hand: text tables, no extra dependency)."""
import csv, io
from .pipeline_service import iso
from . import analytics_service as A
from .store import model_performance

KINDS = {"energy": "Energy consumption (baseline vs optimized)", "occupancy": "Occupancy statistics", "relays": "Relay state changes", "readings": "Sensor readings",
         "model": "AI model performance", "sustainability": "Sustainability (estimated)"}

def build(kind, store, now, hours=24, room_id=None):
    if kind == "energy": rows = A.energy_history(store, now, hours, 60); return KINDS[kind], rows, store.energy()
    if kind == "occupancy": return KINDS[kind], A.occupancy_history(store, now, hours, 60), {"hours": hours}
    if kind == "relays": return KINDS[kind], store.repo.select("appliance_logs", eq={"room_id": room_id} if room_id else None, order="ts", limit=1000), {"records": "latest 1000"}
    if kind == "readings": return KINDS[kind], store.readings(room_id, None, 1000), {"records": "latest 1000"}
    if kind == "model":
        p = model_performance() or {"results": [], "data_source": "none"}
        return KINDS[kind], [{k: v for k, v in r.items()} for r in p["results"]], {"data_source": p["data_source"], "selected": p.get("selected")}
    if kind == "sustainability":
        e = store.energy(); return KINDS[kind], [{"metric": "Energy saved (kWh)", "value": e["saved_kwh"]}, {"metric": "CO2 avoided (kg, estimate)", "value": e["co2_avoided_kg"]},
            {"metric": "Cost saved (estimate)", "value": e["cost_saved"]}, {"metric": "Equivalent trees (estimate, 21 kg CO2/tree/yr)", "value": round(e["co2_avoided_kg"] / 21, 2)}], {"emission_factor": store.settings()["emission_factor"]}
    raise KeyError(kind)

def to_csv(rows):
    if not rows: return b"no data\n"
    out = io.StringIO(); w = csv.DictWriter(out, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows); return out.getvalue().encode()

def _esc(t): return str(t).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").encode("latin-1", "replace").decode("latin-1")

def to_pdf(title, rows, summary, building="Demo Building", now=0):
    lines = ["Smart Building AI", title, f"Building: {building}   Generated: {iso(now)}", "Summary: " + ", ".join(f"{k}={v}" for k, v in summary.items()), ""]
    if rows:
        cols = list(rows[0])[:8]; lines.append(" | ".join(c[:14] for c in cols)); lines.append("-" * 100)
        lines += [" | ".join(str(r.get(c, ""))[:14] for c in cols) for r in rows[:300]]
        if len(rows) > 300: lines.append(f"... {len(rows) - 300} more rows (use CSV for the full data)")
    else: lines.append("No data for this period.")
    pages = [lines[i:i + 55] for i in range(0, len(lines), 55)]; objs = []
    n = len(pages); font_id = 3 + 2 * n
    objs.append("<< /Type /Catalog /Pages 2 0 R >>"); objs.append("<< /Type /Pages /Kids [" + " ".join(f"{3 + 2 * i} 0 R" for i in range(n)) + f"] /Count {n} >>")
    for i, pg in enumerate(pages):
        txt = "BT /F1 9 Tf 40 800 Td 13 TL\n" + "\n".join(f"({_esc(l)}) Tj T*" for l in pg) + "\nET"
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {4 + 2 * i} 0 R >>")
        objs.append(f"<< /Length {len(txt)} >>\nstream\n{txt}\nendstream")
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")
    out = bytearray(b"%PDF-1.4\n"); offs = []
    for i, o in enumerate(objs): offs.append(len(out)); out += f"{i + 1} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out); out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF".encode(); return bytes(out)
