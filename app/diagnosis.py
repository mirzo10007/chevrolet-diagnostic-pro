"""Offline troubleshooting knowledge base: guidance, not automatic repair."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Guidance:
    title: str
    severity: str
    possible_causes: tuple
    checks: tuple
    verification: tuple
    stop_driving: bool = False

RULES = {
'P0300': Guidance(
    "Tasodifiy yoki ko'p silindrli yonish uzilishi", "Yuqori",
    ("Sham yoki g'altak muammosi", "Havo sizishi", "Yonilg'i bosimi/injektor", "Mexanik kompressiya"),
    ("Freeze Frame va yonish uzilishi sharoitini yozib oling",
     "Sham, g'altak va raz'yomlarni tashqi ko'rikdan o'tkazing",
     "Yonilg'i bosimi va havo sizishini ishlab chiqaruvchi usuli bilan tekshiring",
     "Zarur bo'lsa kompressiyani o'lchang"),
    ("Ta'mirdan so'ng xato qaytmasligini va misfire belgisi yo'qolganini tekshiring",),
    True
),
'P0171': Guidance(
    "Yonilg'i-havo aralashmasi kambag'al, Bank 1", "O'rta",
    ("Vakuum/havo sizishi", "MAF/MAP noto'g'ri o'lchovi", "Yonilg'i bosimi past", "Chiqarish tizimida sizish"),
    ("STFT va LTFT ko'rsatkichlarini ish sharoitlari bo'yicha solishtiring",
     "Kirish traktida havo sizishini xavfsiz usulda tekshiring",
     "MAP va yonilg'i bosimini mos servis ma'lumotlari bilan solishtiring"),
    ("Yuklama va bo'sh yurishda korreksiyalar me'yorlashganini tekshiring",)
),
'P0106': Guidance(
    "MAP/barometrik bosim signalining diapazoni", "O'rta",
    ("MAP sensori", "Sensor quvvat ta'minoti yoki massa", "Sim/raz'yom", "Kirish bosimining real buzilishi"),
    ("Kontakt o'chirilgan va yoqilgan holatlardagi MAP o'zgarishini solishtiring",
     "5V ma'lumotnoma, massa va signal simlarini elektr sxemaga muvofiq tekshiring",
     "Kirish traktini va vakuum shlanglarini ko'ring"),
    ("MAP qiymati ish sharoitiga mantiqan mosligini qayta tekshiring",)
),
'P0117': Guidance(
    "Sovutish suyuqligi harorati sensori signali past", "Yuqori",
    ("ECT sensor zanjiridagi qisqa tutashuv", "Sensor nosozligi", "Raz'yom/namlik"),
    ("Sovuq dvigatelda ECT va IAT qiymatlarini solishtiring",
     "Sensor raz'yomi va simlarda mexanik zarar yoki korroziyani tekshiring",
     "Servis sxemasi bo'yicha zanjirni multimetr bilan tekshiring"),
    ("Dvigatel sovuq/issiq holatda ECT mantiqiy o'zgarishini tasdiqlang",)
),
'P0128': Guidance(
    "Sovutish tizimi belgilangan haroratga yetmayapti", "O'rta",
    ("Termostat ochiq qolishi", "ECT sensori xatosi", "Sovutish tizimining boshqa nosozligi"),
    ("Sovuq ishga tushirishdan isitish grafigini yozing",
     "Termostat va sovutish tizimini servis qo'llanmasiga muvofiq tekshiring"),
    ("Dvigatel isishi zavod talablariga qaytganini tasdiqlang",)
),
'P0420': Guidance(
    "Katalizator samaradorligi past (Bank 1)", "O'rta",
    ("Chiqarish traktida sizish", "Yonilg'i aralashmasi yoki misfire muammosi", "Lambda sensori", "Katalizator eskirishi"),
    ("Avval misfire va aralashma kodlarini tekshiring",
     "Chiqarish traktida sizish va lambda sensor signallarini tekshiring",
     "Katalizatorni almashtirishdan oldin boshqa sabablarni istisno qiling"),
    ("Ta'mirdan so'ng readiness monitoring va qayta DTC o'qishni bajaring",)
)
}

def analyze(codes, sensor_values=None, model=None, year=None):
    """Return conservative, explainable offline repair guidance."""
    sensor_values = sensor_values or {}
    reports=[]
    for code in dict.fromkeys(c.upper().strip() for c in codes if c):
        rule=RULES.get(code)
        if rule is None:
            reports.append({
                'code':code,'title':'Bu kod uchun tasdiqlangan lokal yo‘riqnoma topilmadi',
                'severity':'Noma’lum','causes':[],
                'checks':['Kodning avtomobilga xos ta’rifini zavod servis hujjatidan tekshiring',
                          'Freeze Frame va simptomlarni saqlang'],
                'verification':['Tegishli tizim qayta tekshirilsin'],'caution':True,
                'confirmed':False
            })
            continue
        notes=[]
        coolant=sensor_values.get('coolant')
        if coolant is not None and coolant > 110:
            notes.append('Ogohlantirish: antifriz harorati yuqori; xavfsiz joyda to‘xtab, dvigatelni tekshiring.')
        if code=='P0171' and sensor_values.get('stft') is not None and sensor_values['stft']>15:
            notes.append('STFT musbat va yuqori — qo‘shimcha havo yoki yonilg‘i ta’minotini tekshirish kerak.')
        reports.append({'code':code,'title':rule.title,'severity':rule.severity,
            'causes':list(rule.possible_causes),'checks':list(rule.checks),
            'verification':list(rule.verification),'notes':notes,
            'caution':rule.stop_driving,'confirmed':False})
    return reports

def format_report(report):
    lines=[f"{report['code']} — {report['title']}",
           f"Ustuvorlik: {report['severity']}",
           "Ehtimoliy sabablar (tasdiqlanmagan):"]
    lines.extend('  • '+x for x in report['causes'])
    lines.append('Tekshirish tartibi:')
    lines.extend(f'  {i}. {x}' for i,x in enumerate(report['checks'],1))
    lines.append('Ta’mirdan keyin:')
    lines.extend('  • '+x for x in report['verification'])
    for note in report.get('notes',[]): lines.append('DIQQAT: '+note)
    if report.get('caution'):
        lines.append('Ogohlantirish: nosozlik og‘ir bo‘lishi mumkin. Harakatni davom ettirishdan oldin tekshiring.')
    lines.append('Bu tavsiyalar yakuniy tashxis emas; model/yil/ECU servis hujjati bilan tasdiqlang.')
    return '\n'.join(lines)
