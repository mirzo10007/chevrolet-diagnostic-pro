"""Capability-aware, read-only diagnostics and before/after analysis."""
from datetime import datetime
from statistics import median
from .core import PIDS
from .diagnosis import analyze

BLOCKS = {
    "ECM (generic OBD-II)": "generic_obd",
    "TCM": "manufacturer_protocol_needed",
    "ABS": "manufacturer_protocol_needed",
    "SRS": "manufacturer_protocol_needed",
    "BCM": "manufacturer_protocol_needed",
}

def scan_blocks(adapter, demo=False):
    """Never claim that unqueried manufacturer-specific ECUs were scanned."""
    if demo:
        return {name: {"status": "DEMO" if name.startswith("ECM") else "not_tested",
                       "detail": "Simulyatsiya" if name.startswith("ECM") else "Maxsus GM diagnostikasi kerak"}
                for name in BLOCKS}
    if adapter is None:
        return {name: {"status":"not_connected","detail":"Adapter ulanmagan"} for name in BLOCKS}
    try:
        found = adapter.query(0x01, 0x00, timeout=1.0)
        ecustatus = ("responded" if found is not None else "no_response")
    except Exception as exc:
        ecustatus = "error: " + str(exc)
    out = {name: {"status":"unsupported", "detail":"GM moduliga xos protokol hali tasdiqlanmagan"} for name in BLOCKS}
    out["ECM (generic OBD-II)"] = {
        "status":ecustatus,
        "detail":"Standart emission OBD javobi; ECM fizik identifikatori hali tasdiqlanmagan"
    }
    return out

def snapshot(model, year, mode, values=None, dtcs=None, vin="", phase="before", source="manual"):
    if phase not in ("before","after"): raise ValueError("phase must be before or after")
    if mode not in ("DEMO","J2534 USB","MANUAL"): raise ValueError("unknown source mode")
    return {
        "timestamp":datetime.now().isoformat(timespec="seconds"),
        "model":model, "year":int(year), "mode":mode, "vin":vin,
        "phase":phase, "source":source, "dtcs":sorted(set(dtcs or [])),
        "values":dict(values or {})
    }

def compare_snapshots(before, after):
    """Only compare compatible evidence; DTC disappearance is not proof of repair."""
    if before["model"] != after["model"] or before["year"] != after["year"]:
        raise ValueError("Turli model yoki yillarni solishtirib bo'lmaydi")
    if before.get("vin") and after.get("vin") and before["vin"] != after["vin"]:
        raise ValueError("VIN mos kelmaydi")
    old=set(before.get("dtcs",[]))
    new=set(after.get("dtcs",[]))
    readings={}
    for key in PIDS:
        v1=before.get("values",{}).get(key)
        v2=after.get("values",{}).get(key)
        if isinstance(v1,(int,float)) and isinstance(v2,(int,float)):
            readings[key]={"before":v1,"after":v2,"change":round(v2-v1,3)}
    return {
        "cleared_from_list":sorted(old-new),
        "new_codes":sorted(new-old),
        "persistent_codes":sorted(old&new),
        "sensor_changes":readings,
        "verified_repaired":False,
        "warning":"Kod yo'qolishi ta'mir tasdiqlandi degani emas. Readiness, haydash sharoiti va sababni qayta tekshiring."
    }

def explain_snapshot(codes, values):
    """Offline explainable rules engine, not a trained AI/LLM."""
    return analyze(codes, values)

def summarize_series(samples, keys=("rpm","coolant","map","stft")):
    out={}
    for key in keys:
        v=[s.get(key) for s in samples if isinstance(s.get(key),(int,float))]
        if v:out[key]={"min":min(v),"max":max(v),"median":round(median(v),2),"samples":len(v)}
    return out

def decode_vin_payload(data):
    """OBD-II Mode 09 PID 02: data can include a leading item count byte."""
    raw=bytes(data or b"")
    if raw and raw[0] <= 4 and len(raw)>17:
        raw=raw[1:]
    txt=raw.decode("ascii","ignore").strip("\x00 ")
    if len(txt)==17 and txt.isalnum() and not set(txt)&set("IOQ"):
        return txt
    return None

def system_capabilities():
    return {
        "generic_obd_engine":"read-only experimental",
        "scan_all_modules":"only generic emissions OBD tested; GM modules unsupported",
        "freeze_frame":"demo or pending vehicle verification",
        "dtc_pending_permanent":"pending vehicle verification",
        "vin_mode09":"pending vehicle verification",
        "ecu_calibration":"unsupported until validated",
        "offline_ai":"explainable rules, not generative AI",
        "write_actions":"disabled"
    }
