#!/data/data/com.termux/files/usr/bin/bash
set -e
export PATH="/data/data/com.termux/files/usr/bin:/system/bin:/system/xbin:/vendor/bin:/sbin"
export HOME="/data/data/com.termux/files/home"
exec /data/data/com.termux/files/usr/bin/python "$HOME/ffmax-esp-termux/ff_esp.py" "$@"
