"""Uzbek technician workflow: plain-language steps and evidence safeguards."""
from .core import DTC_DESCRIPTIONS
from .diagnosis import analyze, format_report

STEPS=(
    ("Ulanish", "Model/yilni tanlang, Scanmatik drayverini tekshiring va ulang."),
    ("Xatolarni o'qish", "DTC kodlarini o'qing. Javob bo'lmasa 'xato yo'q' deb xulosa qilmang."),
    ("Sababini tekshirish", "DTC bo'yicha ehtimoliy sabablar va o'lchash ketma-ketligini ko'ring."),
    ("Ta'mirdan avval", "DTC va sensor qiymatlarini birinchi holat sifatida saqlang."),
    ("Ta'mirdan keyin", "Nosozlikni bartaraf etgach ayni sharoitda qayta o'lchang."),
    ("Solishtirish", "Oldingi va keyingi holatni solishtiring; natijani servisga saqlang.")
)

def next_step(connected=False, codes_read=False, before=False, after=False, compared=False):
    if not connected:return 0
    if not codes_read:return 1
    if not before:return 3
    if not after:return 4
    if not compared:return 5
    return 5

def guidance_text(codes, readings=None, model="", year=None):
    if not codes:
        return ("DTC aniqlanmadi yoki javob yo'q. Bu nosozlik yo'q degani emas.\n"
                "Aloqa, sensorlar, kuzatilayotgan alomat va boshqa bloklarni tekshiring.")
    parts=[]
    for result in analyze(codes,readings or {},model,year):
        parts.append(format_report(result))
    return ("Ustaga yordam: bu avtomatik tashxis emas.\n"
            "Kuzatish va taxminni o'lchov bilan tasdiqlang.\n\n"
            + ("\n\n"+"-"*45+"\n\n").join(parts))

def connection_help(message):
    msg=(message or "").lower()
    if "dll" in msg or "32/64" in msg:
        return ("Scanmatik J2534 drayverini o'rnating, EXE arxitekturasi bilan DLL "
                "32/64-bit mosligini tekshiring va dasturni qayta ishga tushiring.")
    if "timeout" in msg or "no_response" in msg or "javob" in msg:
        return ("Kontakt holatini, avtomobil akkumulyatorini, OBD raz'yomini, "
                "CAN protokolini tekshiring. ECU javob bermaganini nosozlik yo'q deb qabul qilmang.")
    return ("USB kabel va drayverni tekshiring; adapter o'zini tekshirish bo'limini oching. "
            "ECUga yozish yoki xatolarni o'chirishga urinmang.")

def format_workflow(connected=False,codes_read=False,before=False,after=False,compared=False,demo=False):
    state={"connected":connected,"codes_read":codes_read,"before":before,
           "after":after,"compared":compared}
    step=next_step(**state)
    lines=["USTA UCHUN ODDIY DIAGNOSTIKA","="*46,
           "REJIM: "+("DEMO — sun'iy ma'lumot" if demo else "HAQIQIY — natijalarni tekshiring"),
           "", "1. Avtomobilni xavfsiz joyga qo'ying; ventilyatsiyani tekshiring.",
           "2. Dvigatel yurgan vaqtda harakatlanuvchi qismlardan ehtiyot bo'ling.",
           "3. Dastur xatolarni avtomatik tuzatmaydi va ECUga yozmaydi.",""]
    for i,(title,description) in enumerate(STEPS):
        status="HOZIRGI BOSQICH" if i==step else ("Bajarilishi kerak" if i>step else "Keyingi tekshiruvga o'tilgan")
        lines.append(f"{i+1}. {title} — {status}")
        lines.append("   "+description)
    lines.extend(["","Muhim: xatolar o'chishi ta'mir muvaffaqiyatini isbotlamaydi.",
                  "ABS/SRS/BCM/TCM to'liq skaneri hozircha tasdiqlanmagan."])
    return "\n".join(lines)
