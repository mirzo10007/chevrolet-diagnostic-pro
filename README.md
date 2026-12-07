# Chevrolet Diagnostic Pro — Offline v0.4 (experimental)

**Avtomobillar:** Chevrolet Cobalt, Gentra, Spark va Lacetti. Windows EXE GitHub Actions orqali x64 va x86 uchun yig'iladi.

## Hozir ishlaydigan qismlar

- DEMO sensorlar va to'rtta test xatosi
- Offline OBD-II DTC bilimlar bazasi va nosozlik sabablarini tekshirish yo'riqnomasi
- VIN, yil, model va DTC diagnostika tashrifini SQLite orqali saqlash
- CSV sensor jurnalini eksport qilish
- Scanmatik 2 Pro drayverini Windows registridan aniqlash
- Tajribaviy J2534 ISO15765 11-bit 500 kbit/s **faqat o'qish**: Mode 01 PID va Mode 03 saqlangan DTC

## Muhim texnik cheklovlar

Bu professional servisga mo'ljallangan **rivojlanayotgan dastur**; to'liq avtomobil qamrovi va real qurilmada moslik hali tasdiqlanmagan.

- Hozircha barcha Chevrolet ECU/ABS/SRS/TCM/BCM bloklari qo'llab-quvvatlanmaydi; avtomobilga xos GM protokollari keyin alohida tekshiriladi.
- Freeze Frame, Mode 07/0A, readiness, aktuator testlari, xatolarni o'chirish va ECU/BCM dasturlash hozircha mavjud emas.
- Xatoni o'chirish nosozlikni mexanik/elektr tuzatmaydi. DTC tavsiyalar ehtimoliy sabablar, aniq tashxis emas.
- Cobalt AutoStart 2013–2026 zavod pulti funksiyasi hali moslik tekshiruvida; avtozavod faollashtirish yo'q.
- Scanmatik 2 Pro uchun rasmiy drayverni alohida o'rnating. Dastur va DLL arxitekturasi 32/64-bit mos bo'lishi kerak.
- J2534 ISO15765 qurilma va avtomobilda sinovdan o'tmaguncha faqat xavfsiz ustaxona sharoitida foydalaning.

## Windows EXE yuklab olish
[GitHub Actions](https://github.com/mirzo10007/chevrolet-diagnostic-pro/actions) bo'limidan **Build Windows EXE** ni oching. Muvaffaqiyatli run ostidagi *Artifacts* dan x64 yoki x86 paketni yuklang. Python o'rnatish shart emas, adapter drayveri kerak.

## Manba koddan

```powershell
py -3.14 -m unittest discover -s tests -v
py -3.14 run.py
```

## Windows lokal EXE build
`BUILD_EXE.bat` ni ishga tushiring. GitHub Actions build internet orqali PyInstaller o'rnatadi; **yig'ilgan dastur** foydalanishda internetsiz ishlashi mumkin.

## Ish tartibi
1. Avval DEMO sensorlarni sinang.
2. Windows'da Scanmatik 2 Pro drayverini o'rnating.
3. J2534 USB rejimida DTC va sensorlarni **faqat o'qing**.
4. "Nosozlikni bartaraf etish" bo'limida DTC kodini kiriting yoki o'qilgan kodlar bo'yicha tekshirish yo'riqnomasini oching.
5. Tashrifni SQLite bazasiga saqlang; ta'mirdan keyin qayta diagnostika qiling.

Mijoz avtomobili harakatlanayotgan paytda diagnostika o'tkazmang. Issiq dvigatel/sovutish tizimi, yuqori kuchlanish va aylanayotgan qismlardan ehtiyot bo'ling. Havo aylanishi yetarli bo'lmagan xonada dvigatelni ishlatmang.
