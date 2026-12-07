# Chevrolet Diagnostic Pro — Offline v0.3

Chevrolet Cobalt, Gentra, Spark, Lacetti uchun eksperimental offline Windows diagnostika.

## Xususiyatlar
- Tkinter grafik interfeysi va jonli sensor simulyatori
- RPM, antifriz, MAP, drossel, tezlik, IAT, yonilg'i korreksiyasi
- DEMO xatolar: P0300, P0171, P0106, P0117
- CSV hisobot
- Scanmatik 2 Pro J2534 USB orqali tajribaviy **read-only** OBD-II (ISO15765, 11-bit, 500 kbit/s)
- Cobalt AutoStart: faqat moslik haqida ma'lumot, **faollashtirish mavjud emas**

## Windows dasturi (.exe)
GitHub Actions -> Build Windows EXE -> Artifacts orqali x64/x86 dasturlarni oling.
Yoki Windows kompyuterda `BUILD_EXE.bat` faylini ishga tushiring.

## Python orqali
```powershell
py -3.14 run.py
py -3.14 -m unittest discover -s tests -v
```

## Xavfsizlik
J2534 komponentini haqiqiy Scanmatik 2 Pro va avtomobilda hali tekshirmaganmiz. Scanmatik rasmiy USB/J2534 drayverini o'rnating; avtomobil P holatida va xavfsiz, shamollatiladigan joyda bo'lsin.

Faqat OBD-II Mode 01 va Mode 03 so'rovlari yuboriladi. Kodlarni o'chirish, aktuatorlarni boshqarish, BCM/ECU sozlamalarini yozish, immobilayzerni chetlab o'tish yoki avtozavodni faollashtirish mavjud emas.

GitHub Actions EXE yaratishda internet ishlatadi; tayyor EXE offline ishlaydi, lekin Scanmatik drayveri alohida o'rnatilishi kerak.
