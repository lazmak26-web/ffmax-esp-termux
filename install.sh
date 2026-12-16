#!/data/data/com.termux/files/usr/bin/bash
# تثبيت ff_esp فـTermux.
set -u

cd "$(dirname "$0")" || { echo "[!] ما قدرتش ندخل للمجلد" >&2; exit 1; }

die()  { echo "[!] $*" >&2; exit 1; }
step() { echo "[*] $*"; }

command -v pkg >/dev/null 2>&1 || die "خاصك Termux — pkg ما كاينش."

step "تحديث الـrepos"
pkg update -y >/dev/null 2>&1 || echo "[!] pkg update فشل، كملت"

step "تثبيت الحزم"
pkg install -y python chafa python-pillow git tsu >/dev/null 2>&1 \
  || pkg install -y python chafa python-pillow git tsu \
  || die "التثبيت فشل — عاود: pkg update && pkg install -y python chafa python-pillow git tsu"

python -c 'import PIL' >/dev/null 2>&1 \
  || pip install --quiet pillow >/dev/null 2>&1 \
  || die "pillow ما تثبتش — جرب: pkg install -y python-pillow"

step "صلاحيات التنفيذ"
chmod +x ff_esp.py run.sh install.sh || die "chmod فشل"

if [ ! -d "$HOME/storage" ]; then
    step "طلب صلاحية التخزين"
    termux-setup-storage >/dev/null 2>&1 || true
    sleep 2
fi

step "التحقق من root"
if su -c 'id -u' 2>/dev/null | grep -qx 0; then
    echo "[ok] root متوفر"
else
    echo "[!] su ما خدمش — تأكد من Magisk/KernelSU وسمح للـTermux"
fi

echo
echo "[ok] التثبيت كمل."
echo "    1) حل اللعبة ودخل للساحة"
echo "    2) bash $PWD/run.sh probe"
echo "    3) bash $PWD/run.sh esp"
