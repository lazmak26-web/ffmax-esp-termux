#!/data/data/com.termux/files/usr/bin/bash
# غلاف باش su -c يلقى python/chafa: Magisk كيستعمل /system/bin/sh بلا PATH ديال Termux.
set -e
export PATH="/data/data/com.termux/files/usr/bin:$PATH"
export HOME="/data/data/com.termux/files/home"
exec /data/data/com.termux/files/usr/bin/python \
     "$HOME/ffmax-esp-termux/ff_esp.py" "$@"
