# FF MAX ESP — Termux (root)

ESP خارجي لـFree Fire MAX على Termux بالـroot. بلا Frida، بلا hook، بلا تعديل فـlibil2cpp.
كيقرى `/proc/<pid>/mem` ويحسب world→screen من matrix الكاميرا.

## Builds مدعومة

| Build | ABI | الحالة |
|-------|-----|--------|
| 2.136.1 (2019118645) | arm64-v8a | ✅ مختبَر |

## التثبيت

```bash
pkg install git
git clone https://github.com/lazmak26-web/ffmax-esp-termux
cd ffmax-esp-termux
bash install.sh
termux-setup-storage
```

## الاستعمال

```bash
# تأكد من السلسلة والـoffsets (اللعبة خدامة + نتا فاللوبي/الساحة)
su -c "$HOME/ffmax-esp-termux/run.sh probe"

# شغل الـESP
su -c "$HOME/ffmax-esp-termux/run.sh esp"

# لائحة الـbuilds المتوفرة
su -c "$HOME/ffmax-esp-termux/run.sh builds"

# build آخر
su -c "$HOME/ffmax-esp-termux/run.sh --build ffmax_2_136_1 probe"
```

## ملاحظات

- خاصك root حقيقي (`su`). بلا root ما كاين والو.
- الصورة كتنسجل فـ`/sdcard/ff_esp.png` وكتعرض بـ`chafa`.
- إلا `probe` طلع `slot = 0x20011a9b` يعني Assembly-CSharp مازال ما تحملش — عاود من بعد ما تدخل للساحة.
- كل تحديث ديال اللعبة = ملف offsets جديد فـ`offsets/`، ما تمسش القديم.
