"""Conservative offline vehicle software issue triage; does NOT reprogram any ECU.

OEM-specific calibration interpretation requires a trusted match against exact
VIN / ECU identity / calibration references. No online OEM lookup is claimed.
"""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class SoftwareIssue:
    topic: str
    evidence: str
    checks: tuple
    action: str = "Only verified manufacturer service procedures may be applied."

_PATTERNS={
    "U0100":SoftwareIssue(
        "ECM/PCM bilan aloqa uzilishi",
        "U0100 kommunikatsiya DTC",
        ("DTC qaysi blokda qayd etilganini aniqlang",
         "Akkumulyator, massa va CAN tarmog'ini servis sxemasi asosida tekshiring",
         "Aloqa uzilishi qachon yuz berganini va boshqa U-kodlarni tekshiring",
         "Elektr tarmog'i sog'lomligi tasdiqlanmasdan blokni qayta dasturlamang")
    ),
    "U0101":SoftwareIssue(
        "TCM bilan aloqa uzilishi",
        "U0101 kommunikatsiya DTC",
        ("Avval transmissiya bloki quvvati, massa va aloqa liniyasini tekshiring",
         "Blok identifikatorini va boshqa U-kodlarni o'qing",
         "ECU firmware nosoz deb xulosa qilishga shoshilmang")
    ),
    "P0601":SoftwareIssue(
        "ECU ichki xotira checksum xatosi",
        "P0601 boshqaruv bloki xatosi",
        ("Barqaror akkumulyator va quvvat uzatilishini tekshiring",
         "DTC ni ishlab chiqaruvchining texnik hujjati bilan tasdiqlang",
         "ECU raqami va kalibrovka identifikatorini qayd eting",
         "Tasdiqlangan OEM protsedurasi bo'lmasa qayta dasturlamang")
    ),
    "P0602":SoftwareIssue(
        "ECU dasturlash yoki konfiguratsiya ehtimoliy xatosi",
        "P0602 boshqaruv bloki xatosi",
        ("ECU part number va calibration ID ni o'qing",
         "Ishlab chiqaruvchi servis byulletenlari bilan mosligini tekshiring",
         "Quvvat, massa va aloqa sharoitini tekshiring",
         "Ruxsatsiz proshivka bilan kodlash yoki yozish amalga oshirilmasin")
    ),
    "P0606":SoftwareIssue(
        "ECU protsessor ishlashi bilan bog'liq xato",
        "P0606 boshqaruv bloki xatosi",
        ("Akkumulyator va blok massa/ta'minotini tekshiring",
         "Harorat, namlik va aloqa uzilishlarini tekshiring",
         "Ishlab chiqaruvchi usuli bo'yicha diagnostika qiling")
    ),
    "P0630":SoftwareIssue(
        "VIN ECUda yo'q yoki mos emas bo'lishi mumkin",
        "P0630 identifikatsiya DTC",
        ("Joriy VIN va ECU identifikatorlarini read-only saqlang",
         "VINni kuzovdagi haqiqiy identifikator va hujjatlar bilan solishtiring",
         "Blok almashtirilganmi va mos konfiguratsiya bormi, tekshiring",
         "VIN yozish yoki immobilayzer konfiguratsiyasini avtomatik bajarmang")
    ),
}

def inspect_software(dtcs=(), identity=None, communication=None):
    """Returns verified observations separate from *hypotheses* and next checks."""
    identity=identity or {}
    communication=communication or {}
    result={
        "status":"needs_verification",
        "confirmed_software_defect":False,
        "findings":[],
        "identity":{},
        "warnings":[
            "DTC yoki calibration raqami proshivka buzilganini mustaqil isbotlamaydi.",
            "Tasdiqlangan OEM kalibrovka bazasisiz yangilash kerakligini aniqlab bo'lmaydi.",
            "Ushbu dastur hech qanday blokka yozmaydi, xavfsizlikni chetlab o'tmaydi."
        ]
    }
    for key in ("vin","vin_status","calibration_raw_hex","calibration_status"):
        result["identity"][key]=identity.get(key)
    for raw in dict.fromkeys(str(x).upper().strip() for x in dtcs):
        if raw in _PATTERNS:
            issue=_PATTERNS[raw]
            result["findings"].append({
                "dtc":raw,"topic":issue.topic,
                "evidence":issue.evidence,
                "checks":list(issue.checks),
                "repair_confirmed":False,
                "automatic_programming_allowed":False
            })
        elif re.fullmatch(r"U[0-3][0-9A-F]{3}",raw):
            result["findings"].append({
                "dtc":raw,"topic":"Tarmoq/aloqa kodi: sabab hali aniqlanmagan",
                "evidence":"U-kod faqat aloqa holati haqida signal beradi",
                "checks":["Quvvat va massani tekshiring",
                          "CAN/K-Line tarmog'ini tegishli sxema bilan tekshiring",
                          "Qaysi blok javob bermayotganini tasdiqlang"],
                "repair_confirmed":False,"automatic_programming_allowed":False
            })
    if identity.get("calibration_status")=="raw_unverified":
        result["warnings"].append("O'qilgan calibration baytlari dekodlanmagan; part number va OEM mosligi tasdiqlanmagan.")
    if communication.get("status") in ("no_response","not_connected"):
        result["warnings"].append("Avval adapter, protokol, akkumulyator va aloqa liniyasini tekshiring.")
    if not result["findings"]:
        result["findings"].append({
            "dtc":None,
            "topic":"Dasturiy nosozlik uchun ishonchli dalil hozircha yo'q",
            "checks":["Model/yil/ECU raqamini o'qing","DTC va Freeze Frame holatini saqlang",
                      "Agar servis byulleteni mavjud bo'lsa, aynan shu kalibrovka bilan solishtiring"],
            "repair_confirmed":False,"automatic_programming_allowed":False
        })
    return result
