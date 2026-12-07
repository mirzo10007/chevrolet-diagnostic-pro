"""Safe, explainable workflow for addressing vehicle software faults.

This module deliberately has NO programming/flash interface. A technician may
prepare an OEM work order and verify results, but a J2534 DLL alone is not a
license or source of compatible manufacturer calibration files.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from .software_diagnostics import inspect_software

SUPPORTED_MODELS = ("Cobalt", "Gentra", "Spark", "Lacetti")
SUPPORTED_MODULES = ("ECM", "TCM", "BCM", "ABS", "SRS")

COMMON_CHECKS = (
    "Avtomobilni xavfsiz holatda joylashtiring; dvigatel va elektronikani himoyalang.",
    "Dastlabki stored/pending/permanent DTC, Freeze Frame va sensorlarni imkon qadar saqlang.",
    "Akkumulyator, massa, sug'urta va CAN/K-Line ulanishlarini ishlab chiqaruvchi sxemasi bilan tekshiring.",
    "Kuzovdagi VIN, ECU o'qigan VIN va servis hujjatlarini birma-bir solishtiring.",
    "ECU part number va calibration ID ni to'liq va tasdiqlangan ko'rinishda aniqlang.",
)
VERIFY_CHECKS = (
    "Ta'mirdan keyin elektron blok bilan aloqani qayta tekshiring.",
    "DTC kodlari va oldingi/kеyingi sensor yozuvlarini solishtiring.",
    "OEM servis jarayonida talab qilingan relearn/adaptatsiya va readiness tekshirishlarini bajaring.",
    "Nosozlik yuzaga kelgan ish sharoitini xavfsiz usulda qayta sinang.",
)

def valid_vin(value: str) -> bool:
    v = (value or "").strip().upper()
    return bool(re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", v))

def correction_strategy(codes):
    found = set(str(c).upper().strip() for c in codes)
    if "P0630" in found:
        return (
            "VIN/konfiguratsiya mosligini aniqlash",
            "Birinchi navbatda ECU o'qigan VIN va avtomobilning asl VINini tekshiring. "
            "VIN yozish yoki immobilayzer moslashini bu dastur bajarmaydi.",
        )
    if {"U0100","U0101"} & found or any(c.startswith("U") for c in found):
        return (
            "Aloqa va elektr ta'minotini tuzatish",
            "Quvvat, massa va aloqa simlari tekshirilib, fizik sabab bartaraf etilmaguncha "
            "proshivkani o'zgartirmang.",
        )
    if {"P0601","P0602","P0606"} & found:
        return (
            "ECU ichki xato va kalibrovkani tekshirish",
            "Haqiqiy ECU identifikatori va OEM byulleteniga mosligi tasdiqlansa, "
            "vakolatli servisda OEM dasturlash/replacement tartibini tanlang.",
        )
    return (
        "Sababni o'lchov bilan tasdiqlash",
        "DTCning o'zi dasturiy ta'mir zarurligini isbotlamaydi. "
        "Elektr/mexanik sabablarni tekshiring.",
    )

def create_repair_plan(model, year, module, codes=(), vin="", ecu_part="",
                       calibration="", technician_note="", identity=None):
    if model not in SUPPORTED_MODELS:
        raise ValueError("Qo'llab-quvvatlanmaydigan model")
    if module not in SUPPORTED_MODULES:
        raise ValueError("Noma'lum elektron blok")
    y = int(year)
    if y < 2013 or y > 2026:
        raise ValueError("Yil 2013-2026 oralig'ida bo'lishi kerak")
    vin = (vin or "").upper().strip()
    if vin and not valid_vin(vin):
        raise ValueError("VIN noto'g'ri: 17 ta belgi, I/O/Q ishlatilmaydi")
    dtcs = sorted(set(str(x).strip().upper() for x in codes if str(x).strip()))
    topic, recommendation = correction_strategy(dtcs)
    review = inspect_software(dtcs, identity or {})
    return {
        "schema_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "vehicle": {"model": model, "year": y, "vin": vin},
        "module": module,
        "ecu_part": str(ecu_part).strip(),
        "current_calibration": str(calibration).strip(),
        "codes": dtcs,
        "technician_note": str(technician_note).strip(),
        "repair_topic": topic,
        "recommendation": recommendation,
        "prechecks": list(COMMON_CHECKS),
        "fault_analysis": review["findings"],
        "verification": list(VERIFY_CHECKS),
        "evidence_type": "technician-supplied/unverified",
        "oem_calibration_verified": False,
        "ecu_write_enabled": False,
        "repair_confirmed": False,
        "status": "REJA: dasturlashga ruxsat berilmagan",
    }

def check_oem_handoff(plan, checks=None, reference_vin="", oem_reference="", scanned_vin=None):
    """Evaluate checklist for an EXTERNAL OEM process; never authorize ECU writes.

    All flags are technician declarations, NOT independently measured values.
    """
    checks = checks or {}
    required = {
        "recorded_baseline": "Dastlabki xatolar/sensorlar saqlanmagan",
        "power_supply": "Dasturlash uchun alohida barqaror quvvat manbai tasdiqlanmagan",
        "vehicle_secure": "Avtomobil xavfsiz holatga keltirilmagan",
        "authorized_tool": "Rasmiy litsenziyalangan OEM vosita/subscription tasdiqlanmagan",
        "matching_calibration": "Aniq ECU/VIN uchun mos OEM kalibrovka mustaqil tasdiqlanmagan",
        "recovery_procedure": "OEM qayta tiklash tartibi aniqlanmagan",
    }
    blockers = [reason for key, reason in required.items() if checks.get(key) is not True]
    current_vin = plan.get("vehicle", {}).get("vin", "")
    reference_vin = (reference_vin or "").strip().upper()
    if not current_vin or not valid_vin(current_vin):
        blockers.append("Avtomobilning asl VINi hujjatlashtirilmagan")
    if not reference_vin or not valid_vin(reference_vin):
        blockers.append("OEMga kiritilgan VIN tasdiqlanmagan")
    elif current_vin and current_vin != reference_vin:
        blockers.append("VIN MOS EMAS: dasturlashga urinmang")
    # VIN read from emissions OBD is a separate source.  Do not treat a
    # manually entered OEM VIN as an independently scanned VIN.
    from .vin_programming import compare_vins
    observed = compare_vins(current_vin, scanned_vin, reference_vin)
    for finding in observed["blockers"]:
        if finding not in blockers:
            blockers.append("VIN tekshiruv: " + finding)
    if not plan.get("ecu_part") or not plan.get("current_calibration"):
        blockers.append("ECU part number yoki joriy kalibrovka to'liq yozilmagan")
    if not oem_reference.strip():
        blockers.append("OEM servis protsedurasi/byulleteni ko'rsatilmagan")
    return {
        "all_operator_checks_documented": not blockers,
        "blockers": blockers,
        "status": "Tashqi rasmiy dasturlash jarayoni uchun hujjatlar tayyor, "
                  "moslik faqat OEM vositasida qayta tasdiqlanadi" if not blockers
                  else "To'xtatildi: dasturlashga tayyorgarlik to'liq emas",
        "next_action": "Rasmiy Techline Connect / SPS2 yoki mahalliy OEM mos dasturlash vositasida "
                       "kalibrovkani tekshiring; ushbu dasturda yozish mavjud emas.",
        "ecu_write_enabled": False,
        "repair_confirmed": False,
    }

def format_repair_plan(plan, handoff=None):
    v=plan["vehicle"]
    lines=[
        "DASTURIY NOSOZLIKNI BARTARAF ETISH — USTA REJASI",
        "=" * 58,
        f"Avtomobil: {v['model']} {v['year']} | Modul: {plan['module']}",
        f"VIN: {v['vin'] or 'Hali tasdiqlanmagan'}",
        f"ECU raqami: {plan['ecu_part'] or 'Aniqlanmagan'}",
        f"Kalibrovka: {plan['current_calibration'] or 'Aniqlanmagan'}",
        f"DTC: {', '.join(plan['codes']) if plan['codes'] else 'Kiritilmagan'}",
        "",
        "Yo'nalish: " + plan["repair_topic"],
        plan["recommendation"],"",
        "1. DASTLABKI TEKSHIRUV",
    ]
    lines.extend(f"   {i}. {item}" for i,item in enumerate(plan["prechecks"],1))
    lines += ["", "2. DASTURIY TUZATISH/TA'MIRLASHGA QAROR"]
    lines += [
        "   DTC va ayniqsa aloqa kodlari proshivka xatosi ekanini isbotlamaydi.",
        "   Rasmiy OEM kalibrovka, VIN va ECU raqami mosligi tekshirilmaguncha yozmang.",
        "   Zarur va tasdiqlangan holatda OEM vositasi bilan mutaxassis bajaradi.",
        "   Mahalliy dastur ECU/BCM/TCM ga flash, kodlash yoki adaptatsiya yubormaydi.",
        "", "3. TA'MIRDAN KEYINGI TEKSHIRISH"
    ]
    lines.extend(f"   {i}. {item}" for i,item in enumerate(plan["verification"],1))
    if handoff is not None:
        lines+=["", "OEMGA TAYYORLIK: " + handoff["status"]]
        lines.extend("   - " + item for item in handoff["blockers"])
    lines+=["", "HOLAT: " + plan["status"], "DTC o'chishi nosozlik bartaraf etildi degani emas."]
    return "\n".join(lines)
