#!/data/data/com.termux/files/usr/bin/bash
set -e

pkg install -y python chafa root-repo
pip install --quiet --upgrade pillow || pkg install -y python-pillow

chmod +x ff_esp.py run.sh
termux-setup-storage || echo "[!] الصلاحية ماشي معطية — عاود termux-setup-storage بيدك"

echo
echo "[ok] التثبيت كمل."
echo 'شغل:  su -c "$HOME/ffmax-esp-termux/run.sh probe"'
