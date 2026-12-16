#!/data/data/com.termux/files/usr/bin/bash
set -e
pkg install -y python chafa root-repo
pip install --quiet --upgrade pillow
chmod +x ff_esp.py
echo "[ok] جاهز:  su -c \"python ~/ffmax-esp-termux/ff_esp.py probe\""
