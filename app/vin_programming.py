"""VIN readout validation and OEM programming handoff.

VIN reading uses standard emissions OBD Mode 09 PID 02 (if supported).
No OEM data, calibration files, ECU write APIs or immobilizer procedures
are implemented here. Matching documented VINs is a necessary condition,
NOT proof of authorization or a promise that programming will work.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

VIN_PATTERN = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")
MODULES = ("ECM", "TCM", "BCM", "ABS", "SRS")


def normalize_vin(value):
    return str(value or "").strip().upper()


def valid_vin(value):
    return bool(VIN_PATTERN.fullmatch(normalize_vin(value)))


def compare_vins(plate_vin, obd_vin, oem_vin):
    """Require three distinct documented sources to be equal.

    plate_vin must come from technician physical inspection, obd_vin is
    a *read only* OBD response, oem_vin is the selected VIN in the OEM tool.
    These sources cannot be copied automatically to one another.
    """
    vins = {
        "physical_plate": normalize_vin(plate_vin),
        "obd_mode09": normalize_vin(obd_vin),
        "oem_selected": normalize_vin(oem_vin),
    }
    reasons = []
    for label, val in vins.items():
        if not valid_vin(val):
            reasons.append(label + ": 17 belgili haqiqiy VIN kiritilmagan/o'qilmagan")
    if not reasons and len(set(vins.values())) != 1:
        reasons.append("VINlar o'zaro mos emas: yozish bo'yicha ishni to'xtating")
    return {
        "status": "MATCHED_FOR_REVIEW" if not reasons else "BLOCKED",
        "vins": vins,
        "match": not reasons,
        "blockers": reasons,
        "vehicle_physical_vin_independently_verified": False,
        "obd_ecu_identity_verified": False,
        "programming_authorized": False,
    }


def make_vin_programming_job(
    model, year, module, plate_vin, obd_vin, oem_vin,
    ecu_part_number="", current_calibration="", target_calibration="",
    oem_procedure="", authorized_service=False, note=""
):
    if module not in MODULES:
        raise ValueError("Elektron blok (ECM/TCM/BCM/ABS/SRS) noma'lum")
    year = int(year)
    if not 2013 <= year <= 2026:
        raise ValueError("2013-2026 dan tashqari yil")
    if model not in ("Cobalt", "Gentra", "Spark", "Lacetti"):
        raise ValueError("Avtomobil modeli qo'llab-quvvatlanmaydi")
    vin_result = compare_vins(plate_vin, obd_vin, oem_vin)
    blockers = list(vin_result["blockers"])
    if not authorized_service:
        blockers.append("Egasi/vakolatli servis ruxsati hujjatlashtirilmagan")
    if not str(ecu_part_number).strip():
        blockers.append("ECU part number yo'q")
    if not str(current_calibration).strip():
        blockers.append("ECU joriy kalibrovkasi tekshirilmagan")
    if not str(target_calibration).strip():
        blockers.append("VIN/ECU uchun OEM maqsad kalibrovkasi tekshirilmagan")
    if not str(oem_procedure).strip():
        blockers.append("Mos OEM dasturlash protsedurasi/byulleteni yo'q")
    return {
        "schema": "chevrolet-vin-programming-handoff/1",
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "vehicle": {"model": model, "year": year},
        "module": module,
        "vin_comparison": vin_result,
        "ecu_part_number": str(ecu_part_number).strip(),
        "current_calibration": str(current_calibration).strip(),
        "target_calibration": str(target_calibration).strip(),
        "oem_procedure": str(oem_procedure).strip(),
        "technician_authorization_declared": bool(authorized_service),
        "notes": str(note).strip(),
        "blockers": blockers,
        "work_order_ready_for_external_oem_review": not blockers,
        "next_step": "VIN va kalibrovkani rasmiy OEM dasturida qayta tasdiqlash; "
                     "mos model/yil/bozor qo'llab-quvvatlanishini tekshirish",
        "actual_ecu_programming": "NOT_IMPLEMENTED",
        "ecu_write_enabled": False,
        "calibration_files_supplied": False,
        "repair_verified": False,
    }


def format_vin_job(job):
    matched = job["vin_comparison"]["match"]
    vehicle = job["vehicle"]
    lines = [
        "VIN BO'YICHA DASTURLASH ISH VARAQASI — OEMGA TOPSHIRIQ",
        "=" * 60,
        f"Avtomobil: {vehicle['model']} {vehicle['year']}",
        f"Blok: {job['module']}",
        "Kuzovdagi VIN: " + (job["vin_comparison"]["vins"]["physical_plate"] or "YO'Q"),
        "OBD orqali o'qilgan VIN: " + (job["vin_comparison"]["vins"]["obd_mode09"] or "YO'Q"),
        "OEMda tanlangan VIN: " + (job["vin_comparison"]["vins"]["oem_selected"] or "YO'Q"),
        "VIN mosligi: " + ("HUJJAT BO'YICHA MOS" if matched else "MOS EMAS / TAYYOR EMAS"),
        "ECU part number: " + (job["ecu_part_number"] or "YO'Q"),
        "Joriy kalibrovka: " + (job["current_calibration"] or "YO'Q"),
        "OEM maqsad kalibrovkasi: " + (job["target_calibration"] or "YO'Q"),
        "OEM protsedura: " + (job["oem_procedure"] or "YO'Q"),
        "",
        "Yozishga tayyorgarlik: "
        + ("FAQAT OEMDA QAYTA TEKSHIRISH UCHUN" if not job["blockers"] else "TO'XTATILGAN"),
    ]
    lines += ["- " + text for text in job["blockers"]]
    lines += [
        "",
        "Eslatma: OBD orqali VIN o'qish boshqa GM bloklarning haqiqiy "
        "identifikatori yoki to'liq kalibrovka mosligini tasdiqlamaydi.",
        "OEM qo'llab-quvvatlashi va kerakli litsenziya aniqlanmagan.",
        "Ushbu dastur ECUga VIN, proshivka yoki konfiguratsiya YOZMAYDI.",
        "Rasmiy OEM dasturida alohida VIN/ECU/kalibrovka nazorati zarur.",
    ]
    return "\n".join(lines)
