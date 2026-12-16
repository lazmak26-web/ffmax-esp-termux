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
