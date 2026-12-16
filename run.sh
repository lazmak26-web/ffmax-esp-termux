#!/data/data/com.termux/files/usr/bin/bash
# مشغل ff_esp — كيطلع root بوحدو إلا كان su متوفر.
set -u

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
PY="/data/data/com.termux/files/usr/bin/python"
SCRIPT="$SELF_DIR/ff_esp.py"

[ -f "$SCRIPT" ] || { echo "[!] ff_esp.py ما كاينش فـ$SELF_DIR" >&2; exit 1; }
[ -x "$PY" ]     || { echo "[!] python ما كاينش — شغل bash install.sh" >&2; exit 1; }

export PATH="/data/data/com.termux/files/usr/bin:/system/bin:/system/xbin:/vendor/bin:/product/bin:/apex/com.android.runtime/bin:/sbin"
export HOME="${HOME:-/data/data/com.termux/files/home}"

if [ "$#" -eq 0 ]; then
    set -- probe
fi

if [ "$(id -u)" -ne 0 ]; then
    if ! command -v su >/dev/null 2>&1; then
        echo "[!] هاد السكريبت خاصو root و su ما كاينش." >&2
        exit 1
    fi
    exec su -c "PATH='$PATH' HOME='$HOME' '$PY' '$SCRIPT' $*"
fi

exec "$PY" "$SCRIPT" "$@"
