# Chevrolet Diagnostic Pro — Offline v0.9 (experimental)

Mustaqil Windows diagnostika dasturi: Chevrolet Cobalt, Gentra, Spark, Lacetti, Scanmatik 2 Pro (J2534), DEMO.

## Tayyor modullar

| Modul | Holat |
|---|---|
| Jonli sensorlar va 2 sensor grafigi | DEMO tayyor; J2534 eksperimental |
| Elektron bloklarni skanerlash | Faqat generic OBD javobini tekshiradi; TCM/ABS/SRS/BCM qo‘llab-quvvatlanmaydi |
| Freeze Frame Mode 02 | Eksperimental, qurilmada tasdiqlanmagan |
| DTC 03/07/0A (stored/pending/permanent) | Eksperimental, qurilmada tasdiqlanmagan |
| VIN va calibration Mode 09 | Eksperimental, noto‘g‘ri javobda unverified deb belgilaydi |
| Offline diagnostika yordamchisi | Mahalliy tushuntiriladigan qoidalar; generativ AI emas |
| 6 ta DTC uchun batafsil tekshirish algoritmi | Tayyor, servis hujjati bilan tekshiring |
| Oldin/keyin snapshot va taqqoslash | Tayyor, ta’mirni avtomatik tasdiqlamaydi |
| Mijoz, avtomobil, tashrif, kilometr, VIN, davlat raqami | Lokal SQLite baza |
| Driver/OS/32-64-bit self-test | Tayyor; transport sinovi emas |
| CSV sensor jurnali | Tayyor |
| Offline dasturiy xato tahlili | P0601/P0602/P0606/P0630 va U-kodlar bo‘yicha konservativ yo‘riqnomalar; qayta proshivka yo‘q |
| VIN o'qish / VIN asosida OEM topshiriq | Read-only Mode 09 PID 02, uch VINni solishtirish, JSON ish varaqasi; ECU yozish yo'q |
| ECU yozish / xatoni o‘chirish / AutoStart faollashtirish | **Mavjud emas** |

## Yangi professional interfeys (v0.9)

Dastur asosiy oynasi ustalar uchun qayta ishlangan (tkinter/ttk; hech qanday onlayn tema yoki yangi paket talab qilmaydi):

- **Qora-ko'k va turkuaz** professional tema, istalgan payt **kunduzgi rejim**ga almashtirish tugmasi.
- Chap tomonda 8 ta bo'limdan iborat **doimiy navigatsiya**: Bosh sahifa, Jonli sensorlar, DTC, AutoStart mosligi, Mijozlar, Nosozlik tahlili, Kengaytirilgan, VIN/Dasturiy ta'mir.
- Birinchi sahifada **avtomobil, ulanish va xatolar holati** bo'yicha 3 ta ma'lumot kartasi.
- Usta uchun oltita diagnostika bosqichi va VIN/ECU tuzatish rejasiga yo'llovchi katta tugmalar.
- VIN/ECU shakllari uchun **vertikal skroll**; kichik Windows ekranlarida ishchi tugmalar ikki ustunga joylashtirilgan.
- Standart Windows **Segoe UI** shriftlari, ranglar va sensor grafiklari; Windows x64/x86 build dastlabki testlari.
- Dizayn ham, demo ham **offline**; yangi font, onlayn ikonka yoki tashqi grafik kutubxona talab etilmaydi.

Usta ko'rsatmalarni bosqichma-bosqich bajaradi. Xatolarni o'qish va diagnostika tushuntirishlari funksional jihatdan avvalgidek read-only; interfeys yangilangani ECU/BCM yozishni faollashtirmaydi. Windows build haqiqiy Scanmatik qurilmasiga ulanishni to'liq tasdiqlamaydi.

## Usta rejimi — oddiy ishlash

Dasturni ochganda **USTA REJIMI** birinchi bo‘lib chiqadi. Olti katta tugma: **Avtomobilni ulash**, **Xatolarni o‘qish**, **Nosozlik sababini ko‘rish**, **Ta’mirdan oldin**, **Ta’mirdan keyin**, **Solishtirish**. Usta ekran ko‘rsatmalariga amal qilishi mumkin. Xato javob yoki DLL arxitekturasi muammosida oddiy o‘zbekcha maslahat beriladi. Bu yordam haqiqiy Chevrolet avtomobilida J2534 mosligini avtomatik tasdiqlamaydi.

Bosqichli dasturdan foydalanish uchun xatolarni faqat o‘qish yetarli emas: fizik tekshiruv va ta’mirdan keyin qayta diagnostika talab qilinadi. DTCni o‘chirish, ECU flash, remote start yoqish mavjud emas.

## Ishlash tartibi
1. Windows x64 yoki x86 EXE ni GitHub Actions artifact’dan yuklab oling.
2. Scanmatik 2 Pro rasmiy J2534 drayverini o‘rnating; EXE va DLL 32/64-bit mos bo‘lsin.
3. Avval DEMO va **Adapter o‘zini tekshirish** bo‘limlarini sinang.
4. Avtomobil xavfsiz va shamollatilgan joyda, harakatlanmayotgan holatda bo‘lsin.
5. USB/J2534 orqali ulanganidan keyin standard emission OBD parametrlarini o‘qing.
6. DTC ni tekshirish yo‘riqnomasi bilan tahlil qiling; alohida mexanik/elektr o‘lchovlari bilan tasdiqlang.
7. Ta’mirdan avvalgi va keyingi snapshotlarni solishtiring, servis tarixini saqlang.

## Usta uchun dasturiy tuzatish ish tartibi

**USTA REJIMI → ECU DASTURIY XATOSINI TUZATISH REJASI** yoki **Dasturiy ta’mir**:

- VIN, blok raqami, joriy/maqsad kalibrovka va DTC kodlarini hujjatlashtirish.
- VIN/ECU/kalibrovka OEM mosligini, quvvat holatini va xavfsiz tiklash tartibini tekshirish.
- Xato kodi bo'yicha xavfsiz tuzatish rejasi va OEMga beriladigan JSON hisobot tayyorlash.
- Ta'mirdan oldingi/keyingi sensor va DTC ma'lumotlarini solishtirish.

**VINni avtomatik o'qish va VIN bo'yicha OEM dasturlashga topshiriq (v0.8)**

1. Scanmatik 2 Pro **J2534 USB** rejimida ulansin. **Dasturiy ta’mir → VINni avtomobildan o'qish** tugmasi OBD-II Mode 09 PID 02 orqali VINni o'qishga urinadi. Hamma model/ECUda javob kelishi kafolatlanmaydi; bu javob asosan standart emission ECUdan.
2. Usta **kuzovdagi haqiqiy VIN**ni mustaqil kiritadi. OEM vositasida tanlangan VIN ham alohida yoziladi; avtomatik nusxalanmaydi.
3. **VINlarni solishtirish** uchalasini tekshiradi; bittasi bo'sh yoki farqli bo'lsa ish varaqasi bloklanadi.
4. ECU raqami, joriy kalibrovka, OEM maqsad kalibrovkasi, servis byulleteni va egasi/vakolatli servis tasdig'i kiritiladi.
5. **VIN bo'yicha OEM ish varaqasi** tuziladi va lokal **JSON** qilib saqlanadi. Bu importi/ishlashi kafolatlangan SPS2 fayli emas — faqat ustaning tekshiriladigan ma'lumotlari.
6. Haqiqiy VIN/ECU kalibrovka yozuvi dasturda hali **mavjud emas**. Kalibrovka fayli, litsenziya va ishlab chiqaruvchi dasturlash jarayoni rasmiy OEM vositasida alohida tekshiriladi.

VIN mos chiqsa ham avtomatik ECU yozish boshlanmaydi. OBD'dan o'qilgan VIN kuzov identifikatsiyasini mustaqil tasdiqlamaydi. Mavjud Scanmatik J2534 drayveri proshivka fayllarini yoki OEM ruxsatini ta'minlamaydi. Har bir model/yil/bozor uchun dasturlash imkoniyati alohida tekshiriladi.

## Dasturiy nosozliklarni tekshirish

**Kengaytirilgan tekshiruv → Dasturiy xato tahlili**: dastur mahalliy qoidalar asosida ECU xotira, kalibrovka yoki kommunikatsiya bilan bog‘liq ehtimoliy muammolarni ko‘rsatadi; original OEM proshivka va calibration verification bazasiga ulanmagan, shuning uchun ECU dasturi buzilganini yoki yangilash zarurligini tasdiqlamaydi. Dasturda BCM/ECM/TCM yozish, flashing, VIN programming, immobilayzerni chetlab o‘tish, adaptation reset mavjud emas. Noaniq kalibrovkani avtomatik o‘zgartirmang.

## Muhim cheklov
Ayni paytda ishlab chiqaruvchi GM moduliga xos UDS/KWP va BCM/TCM/ABS/SRS protokollari, xavfsizlik access va kalibrovka ma’lumotlari to‘liq tasdiqlanmagan. Standart OBD javobi barcha ECU topildi degani emas. Freeze Frame, Mode 07/0A va Mode 09 J2534 yo‘li real qurilmada sinovdan o'tmaguncha eksperimental hisoblanadi. Offline AI deb atalgan modul hozir qoidalarga asoslangan ekspert yordamchi, neyron model emas. Xatolarni o‘chirish yoki avtomatik ta’mirlash mavjud emas.

Dastur internet talab qilmaydi, ammo EXE build qilish paytida GitHub Actions internetdan paketlar oladi. EXE va adapter o‘rtasidagi haqiqiy aloqa hali tasdiqlanmagan.

## Windows EXE
[GitHub Actions](https://github.com/mirzo10007/chevrolet-diagnostic-pro/actions) → **Build Windows EXE** → oxirgi muvaffaqiyatli run → **Artifacts**.

## Ishlab chiqish va testlar
```powershell
py -3.14 -m compileall -q app tests run.py
py -3.14 -m unittest discover -s tests -v
py -3.14 run.py
```

## Xavfsizlik
J2534 Mode 04 (clear DTC), Mode 08 va boshqa ECU/BCM konfiguratsiya yozish buyruqlari bloklangan. Bu dastur mutaxassis diagnostikasini almashtirmaydi.
