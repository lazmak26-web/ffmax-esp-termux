#!/data/data/com.termux/files/usr/bin/python3
"""ff_esp — ESP خارجي لـFree Fire Max على Termux (root).

الشغل:
  bash run.sh probe                 # فاللوبي/الساحة: كيتحقق من السلسلة
  bash run.sh scan                  # كيقلب على slot ديال GameFacade
  bash run.sh esp                   # ESP مباشر
  bash run.sh builds                # لائحة الـbuilds

Ctrl+C للخروج.
"""
from __future__ import annotations

import argparse
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time

from offsets import available, load

PKG = "com.dts.freefiremax"
SO = "libil2cpp.so"

MAX_DRAW = 25

O = {}
OV = {}

BIN_DIRS = ("/system/bin", "/system/xbin", "/vendor/bin", "/product/bin",
            "/apex/com.android.runtime/bin", "/data/data/com.termux/files/usr/bin")


def sysbin(name):
    p = shutil.which(name)
    if p:
        return p
    for d in BIN_DIRS:
        c = os.path.join(d, name)
        if os.access(c, os.X_OK):
            return c
    raise SystemExit("[!] الأمر %r ما لقيتوش" % name)


def okp(v):
    return bool(v) and 0x10000 < v < 0x800000000000


def ranges(m, perms=None, so=None):
    so = so or O.SO
    out = []
    try:
        with open("/proc/%d/maps" % m.pid) as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        raise SystemExit("[!] العملية %d ماتت" % m.pid)
    for ln in lines:
        parts = ln.split()
        if len(parts) < 5:
            continue
        if so not in parts[-1]:
            continue
        if perms and perms not in parts[1]:
            continue
        try:
            lo, hi = parts[0].split("-")
            out.append((int(lo, 16), int(hi, 16)))
        except ValueError:
            continue
    return out


class Mem:
    def __init__(self, pid):
        self.pid = pid
        self.fd = -1
        self.base = 0
        try:
            with open("/proc/%d/maps" % pid) as f:
                lines = f.read().splitlines()
        except FileNotFoundError:
            raise SystemExit("[!] العملية %d ماتت" % pid)
        for ln in lines:
            if O.SO not in ln:
                continue
            try:
                lo = int(ln.split("-", 1)[0], 16)
            except ValueError:
                continue
            if not self.base or lo < self.base:
                self.base = lo
        if not self.base:
            raise SystemExit("[!] %s ماشي محملة فـالعملية %d" % (O.SO, pid))
        try:
            self.fd = os.open("/proc/%d/mem" % pid, os.O_RDONLY)
        except OSError as e:
            raise SystemExit("[!] ما قدرتش نفتح /proc/%d/mem: %s" % (pid, e))

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def close(self):
        if self.fd >= 0:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = -1

    def raw(self, a, n):
        if not a or self.fd < 0:
            return None
        try:
            b = os.pread(self.fd, n, a)
        except OSError:
            return None
        return b if len(b) == n else None

    def u32(self, a):
        b = self.raw(a, 4)
        return struct.unpack("<I", b)[0] if b else 0

    def u64(self, a):
        b = self.raw(a, 8)
        return struct.unpack("<Q", b)[0] if b else 0

    def f32(self, a):
        b = self.raw(a, 4)
        return struct.unpack("<f", b)[0] if b else 0.0

    def vec3(self, a):
        b = self.raw(a, 12)
        return struct.unpack("<3f", b) if b else None

    def utf16(self, p, cap=28):
        n = self.u32(p + O.STR_LEN)
        if not 0 < n <= 64:
            return ""
        b = self.raw(p + O.STR_CHARS, min(n, cap) * 2)
        return b.decode("utf-16-le", "replace") if b else ""


def find_bytes(m, rs, needle, limit=32):
    hits = []
    for lo, hi in rs:
        off = lo
        while off < hi and len(hits) < limit:
            n = min(1 << 20, hi - off)
            b = m.raw(off, n)
            if b:
                i = b.find(needle)
                while i >= 0 and len(hits) < limit:
                    hits.append(off + i)
                    i = b.find(needle, i + 1)
            off += max(n - len(needle), 1)
    return sorted(set(hits))[:limit]


def scan_qwords(m, rs, pred, limit=0):
    n_hit = 0
    for lo, hi in rs:
        off = lo
        while off < hi:
            n = min(1 << 20, hi - off)
            b = m.raw(off, n)
            if b:
                for i in range(0, len(b) - 7, 8):
                    v = struct.unpack_from("<Q", b, i)[0]
                    if pred(v):
                        yield off + i, v
                        n_hit += 1
                        if limit and n_hit >= limit:
                            return
            off += n


def cls_name(m, cls):
    return m.utf16(m.u64(cls + O.CLS_NAME), 48)


def game_pid():
    for name in (PKG, PKG + ":unity"):
        try:
            r = subprocess.run([sysbin("pidof"), name], capture_output=True)
        except OSError:
            continue
        out = r.stdout.split()
        if out:
            try:
                return int(out[0])
            except ValueError:
                continue
    raise SystemExit("[!] اللعبة ماشي خدامة — حلّها ودخل للساحة")


def pkg_version():
    try:
        out = subprocess.run([sysbin("dumpsys"), "package", PKG],
                             capture_output=True, timeout=15).stdout.decode("utf-8", "replace")
        m = re.search(r"versionName=([^\s]+)", out)
        return m.group(1) if m else "?"
    except Exception:
        return "?"


def screen_size():
    try:
        out = subprocess.run([sysbin("wm"), "size"], capture_output=True, timeout=5).stdout.decode()
        m = re.search(r"(\d+)x(\d+)", out)
        if m:
            w, h = int(m.group(1)), int(m.group(2))
            return (h, w) if h > w else (w, h)
    except Exception:
        pass
    return 1080, 2400


def pick_tmp():
    for d in ("/sdcard", os.environ.get("TMPDIR", ""), "/data/local/tmp"):
        if d and os.path.isdir(d) and os.access(d, os.W_OK):
            return os.path.join(d, "ff_esp_%d.png" % os.getpid())
    return "/data/local/tmp/ff_esp_%d.png" % os.getpid()


def chain(m):
    gf_slot = OV["gf"] if "gf" in OV else m.base + O.GAMEFACADE
    gf = m.u64(gf_slot)
    if not okp(gf):
        return None, 0
    cls = m.u64(gf)
    if not okp(cls):
        return None, 0
    sf = m.u64(cls + O.SF)
    if not okp(sf):
        return None, 0
    mg_field = m.u64(sf + O.FACADE_MATCHGAME)      # 0x8 -> MatchGame*
    if not okp(mg_field):
        return None, 0
    mgr = m.u64(mg_field + O.BASEGAME_MATCH)       # 0x90 -> HGLGCJPLLHH*
    if not okp(mgr):
        return None, 0
    loc = m.u64(mgr + O.MATCH_LOCAL)               # 0xD8
    if not okp(loc):
        loc = m.u64(mgr + O.MATCH_LOCAL_B)         # 0x680 fallback
        if not okp(loc):
            return None, 0
    return mgr, loc


def view_matrix(m, mgr):
    """worldToCameraMatrix من native Camera. mgr = HGLGCJPLLHH*."""
    ccm = m.u64(mgr + O.MATCH_CAMERAMGR)
    if not okp(ccm):
        return None
    cam = m.u64(ccm + O.CCM_CAMERA_A)
    if not okp(cam):
        cam = m.u64(ccm + O.CCM_CAMERA_A + 8)      # CameraB
        if not okp(cam):
            return None
    cached = m.u64(cam + O.CAMERA_INTPTR)
    if not okp(cached):
        return None
    b = m.raw(cached + O.CAMERA_MATRIX, 64)
    if not b:
        return None
    mx = struct.unpack("<16f", b)
    if not all(math.isfinite(x) for x in mx):
        return None
    if not any(abs(x) > 1e-6 for x in mx):
        return None
    return mx


def w2s(mx, pos, sw, sh):
    x, y, z = pos
    cx = mx[0] * x + mx[4] * y + mx[8] * z + mx[12]
    cy = mx[1] * x + mx[5] * y + mx[9] * z + mx[13]
    cw = mx[3] * x + mx[7] * y + mx[11] * z + mx[15]
    if cw < 1e-4:
        return None
    return (sw * 0.5 + (cx / cw) * sw * 0.5, sh * 0.5 - (cy / cw) * sh * 0.5)


def bone_positions(m, p):
    """كيرجع المواقع ديال العظام مرتبة بـY تنازلي. كيعتمد على محور Y فـالطول."""
    out = []
    for off in O.BONE_OFFS:
        v = m.u64(p + off)
        if not okp(v):
            continue
        if off in O.BONE_DIRECT:
            tf = v
        else:
            tf = m.u64(v + O.NODE_TF)
            if not okp(tf):
                tf = v
        cp = m.u64(tf + O.CACHED)
        if not okp(cp):
            continue
        pos = m.vec3(cp + O.TF_POS)
        if not pos:
            continue
        if any(not math.isfinite(c) or abs(c) > 1e5 for c in pos):
            continue
        out.append(pos)
    out.sort(key=lambda v: v[1], reverse=True)
    return out


def attr(m, o, key):
    a = m.u64(o + O.ATTRS)
    if not okp(a):
        return None
    d = m.u64(a + O.ATTR_DICT)
    if not okp(d):
        return None
    cnt = min(m.u32(d + O.DICT_COUNT), 0x200)
    ent = m.u64(d + O.DICT_ENTRIES)
    if not okp(ent):
        return None
    for i in range(cnt):
        e = ent + O.DICT_DATA + i * O.ATTR_STRIDE
        if m.u32(e + O.ATTR_KEY) != key:
            continue
        return m.f32(e + O.ATTR_VAL)
    return None


def dict_vals(m, d):
    if not okp(d):
        return
    cnt = min(m.u32(d + O.DICT_COUNT), 0x800)
    ent = m.u64(d + O.DICT_ENTRIES)
    if not okp(ent):
        return
    for i in range(cnt):
        v = m.u64(ent + O.DICT_DATA + i * O.DICT_STRIDE + O.DICT_VAL)
        if okp(v):
            yield v


def list_items(m, lst):
    if not okp(lst):
        return
    arr = m.u64(lst + O.LIST_ITEMS)
    n = m.u32(lst + O.LIST_SIZE)
    if not okp(arr) or not 0 < n < 0x4000:
        return
    base = arr + O.ARR_DATA
    for i in range(n):
        v = m.u64(base + i * 8)
        if okp(v):
            yield v


def players(m, mgr, loc):
    out, seen = [], {loc}
    for d in O.DICTS:
        for p in dict_vals(m, m.u64(mgr + d)):
            if p in seen:
                continue
            seen.add(p)
            if not okp(m.u64(p + O.CACHED)):
                continue
            out.append(p)
    return out


def scan():
    pid = game_pid()
    with Mem(pid) as m:
        print("[*] pid=%d base=%#x build=%s (%s)" % (pid, m.base, O.BUILD, O.VERSION))
        rs = ranges(m)
        hits = find_bytes(m, rs, b"GameFacade\0", 16)
        if not hits:
            print("[!] GameFacade ما لقيتوش — الـbuild غالباً ماشي هو")
            return
        names = [("GameFacade", hits[0])]
        for n in (b"Player", b"Entity", b"Match"):
            for h in find_bytes(m, rs, n + b"\0", 8):
                names.append((n.decode(), h))
        print("[*] %d مرشح" % len(names))

        wo = ranges(m, perms="w")
        found, seen = [], set()
        for label, na in names[:6]:
            for a, _v in scan_qwords(m, wo, lambda q, na=na: q == na):
                cls = a - O.CLS_NAME
                if cls in seen:
                    continue
                seen.add(cls)
                if cls_name(m, cls) != label:
                    continue
                ns = m.utf16(m.u64(cls + O.CLS_NS), 48)
                if ns not in ("", "COW", "COW.Gameplay"):
                    continue
                sf = m.u64(cls + O.SF)
                if not okp(sf):
                    continue
                mg = m.u64(sf + O.SF_MG)
                if not okp(mg):
                    continue
                found.append((a, mg))
                print("  %s  slot=%#x  mgr=%#x" % (label, a, mg))
                break

        if not found:
            print("[!] ما لقيت حتى slot صالح")
            return
        best = found[0]
        print("\nالـslot ديال GameFacade = %#x" % best[0])
        print("شغل:  bash run.sh probe --build %s --gf %#x --mo %#x"
              % (O.BUILD, best[0], best[1]))


def probe():
    pid = game_pid()
    print("[*] pid=%d" % pid)
    print("[*] نسخة اللعبة = %s" % pkg_version())
    with Mem(pid) as m:
        print("[*] base=%#x build=%s (%s)" % (m.base, O.BUILD, O.VERSION))
        if OV:
            print("[*] overrides:", {k: hex(v) for k, v in OV.items()})
        slot = OV["gf"] if "gf" in OV else m.base + O.GAMEFACADE
        gf = m.u64(slot)
        print("slot=%#x -> gf=%#x" % (slot, gf))
        if not okp(gf):
            print("[!] الـslot خاوي — غالباً فاللوبي، دخول للساحة ولا دير scan")
            return
        cls = m.u64(gf)
        print("klass = %#x" % cls)
        if not okp(cls):
            print("[!] klass ماشي صالح")
            return
        print("name =", repr(cls_name(m, cls)),
              " ns =", repr(m.utf16(m.u64(cls + O.CLS_NS), 48)))
        sf = m.u64(cls + O.SF)
        print("static_fields = %#x" % sf)
        if not okp(sf):
            print("[!] static_fields ماشي صالح")
            return
        mg_field = m.u64(sf + O.FACADE_MATCHGAME)
        print("MatchGame = %#x" % mg_field)
        if not okp(mg_field):
            print("[!] MatchGame ماشي صالح")
            return
        mgr = m.u64(mg_field + O.BASEGAME_MATCH)
        print("mgr = %#x" % mgr)
        if not okp(mgr):
            print("[!] manager ماشي صالح")
            return
        loc = m.u64(mgr + O.MATCH_LOCAL)
        if not okp(loc):
            loc = m.u64(mgr + O.MATCH_LOCAL_B)
        print("local = %#x" % loc)
        if not okp(loc):
            print("[!] local ماشي صالح")
            return
        print("name =", repr(m.utf16(m.u64(loc + O.NAME))))
        print("team =", m.u32(loc + O.TEAM),
              " dead =", m.u32(loc + O.DEAD) & 0xFF,
              " uid =", m.u32(loc + O.UID))
        a = m.u64(loc + O.ATTRS)
        d = m.u64(a + O.ATTR_DICT) if okp(a) else 0
        print("attrs =", hex(a), " dict =", hex(d),
              " count =", m.u32(d + O.DICT_COUNT) if okp(d) else 0)
        print("hp(attr %d) =" % O.HP_KEY, attr(m, loc, O.HP_KEY))
        tfo = m.u64(loc + O.ROOT_TF)
        if okp(tfo):
            cp = m.u64(tfo + O.CACHED)
            for o in (O.TF_POS, 0x38, 0x24):
                print("root+%#x =" % o, m.vec3(cp + o) if okp(cp) else None)
        bp = bone_positions(m, loc)
        print("bones =", len(bp))
        for v in bp[:4]:
            print("   ", v)
        mx = view_matrix(m, mgr)
        print("matrix =", "ok" if mx else "FAIL")
        print("players =", len(players(m, mgr, loc)))


def esp():
    from PIL import Image, ImageDraw, ImageFont

    pid = game_pid()
    tmp = pick_tmp()
    font_path = "/system/fonts/Roboto-Regular.ttf"
    try:
        font = ImageFont.truetype(font_path, 30) if os.path.exists(font_path) else ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()

    sw, sh = screen_size()
    aspect = max(0.6, min(1.8, (sw / max(sh, 1)) / (16 / 9)))
    screencap = sysbin("screencap")
    chafa = sysbin("chafa")

    print("[*] pid=%d screen=%dx%d tmp=%s" % (pid, sw, sh, tmp))
    time.sleep(1)
    sys.stdout.write("\033[?25l\033[2J\033[H")
    sys.stdout.flush()

    with Mem(pid) as m:
        try:
            while True:
                t0 = time.time()
                try:
                    mgr, loc = chain(m)
                    if not mgr or not loc:
                        sys.stdout.write("\033[H[!] السلسلة ماشي صالحة — دخول للساحة\033[K\n")
                        sys.stdout.flush()
                        time.sleep(0.4)
                        continue

                    mx = view_matrix(m, mgr)
                    if not mx:
                        time.sleep(0.2)
                        continue

                    lteam = m.u32(loc + O.TEAM)
                    lp = bone_positions(m, loc)
                    if not lp:
                        time.sleep(0.2)
                        continue
                    lpos = lp[0]

                    tgt = []
                    for p in players(m, mgr, loc):
                        if lteam and m.u32(p + O.TEAM) == lteam:
                            continue
                        if m.u32(p + O.DEAD) & 0xFF:
                            continue
                        b = bone_positions(m, p)
                        if len(b) < 4:
                            continue
                        hd, ft = b[0], b[-1]
                        d = math.dist(hd, lpos)
                        if d > O.MAX_DIST:
                            continue
                        tgt.append((d, p, hd, ft))
                    tgt.sort(key=lambda t: t[0])

                    r = subprocess.run([screencap, "-p", tmp], capture_output=True)
                    if r.returncode != 0:
                        sys.stdout.write("\033[H[!] screencap فشل — تحقق من صلاحية التخزين\033[K\n")
                        sys.stdout.flush()
                        time.sleep(0.5)
                        continue

                    with Image.open(tmp) as im:
                        img = im.convert("RGB")
                    dr = ImageDraw.Draw(img)
                    iw, ih = img.size
                    drawn = 0

                    for dist, p, hd, ft in reversed(tgt[:MAX_DRAW]):
                        a = w2s(mx, hd, iw, ih)
                        c = w2s(mx, ft, iw, ih)
                        if not a or not c:
                            continue
                        h = abs(c[1] - a[1])
                        if not 6 < h < ih * 1.4:
                            continue
                        w = h * 0.52 * aspect
                        x1, x2 = a[0] - w / 2, a[0] + w / 2
                        y1, y2 = a[1], c[1]
                        dr.rectangle([x1, y1, x2, y2], outline=(0, 255, 0), width=2)
                        hp = attr(m, p, O.HP_KEY)
                        if hp and hp > 0:
                            bh = (y2 - y1) * min(hp / O.HP_MAX, 1.0)
                            dr.rectangle([x1 - 9, y2 - bh, x1 - 4, y2], fill=(0, 255, 0))
                        nm = m.utf16(m.u64(p + O.NAME)) or "?"
                        dr.text((x1, max(y1 - 34, 2)), "%s [%dm]" % (nm, int(dist)),
                                font=font, fill=(0, 255, 0),
                                stroke_width=2, stroke_fill=(0, 0, 0))
                        dr.line([(a[0], y2), (iw / 2, ih - 10)], fill=(0, 255, 0), width=1)
                        drawn += 1

                    img.save(tmp)
                    cols, rows = shutil.get_terminal_size((64, 40))
                    out = subprocess.run(
                        [chafa, "--size=%dx%d" % (cols, max(rows - 2, 10)), tmp],
                        capture_output=True)
                    sys.stdout.write("\033[H")
                    sys.stdout.write(out.stdout.decode("utf-8", "replace"))
                    sys.stdout.write("\033[%d;1Henemies:%d fps:%.1f\033[K"
                                     % (rows, drawn, 1.0 / max(time.time() - t0, 1e-3)))
                    sys.stdout.flush()

                except (OSError, ValueError, struct.error) as e:
                    sys.stdout.write("\033[H[!] %s\033[K\n" % e)
                    sys.stdout.flush()
                    time.sleep(0.5)

        except KeyboardInterrupt:
            pass
        finally:
            sys.stdout.write("\033[?25h\033[0m\n")
            sys.stdout.flush()
            try:
                os.remove(tmp)
            except OSError:
                pass


def root_check():
    if os.geteuid() != 0:
        raise SystemExit("[!] خاصك root — شغل من run.sh: bash run.sh esp")
    try:
        os.close(os.open("/proc/1/mem", os.O_RDONLY))
    except OSError:
        pass


def main():
    global O, OV

    ap = argparse.ArgumentParser(prog="ff_esp")
    ap.add_argument("mode", nargs="?", default="probe",
                    choices=("scan", "probe", "esp", "builds"))
    ap.add_argument("--build", default=None)
    ap.add_argument("--gf", type=lambda s: int(s, 0))
    ap.add_argument("--mo", type=lambda s: int(s, 0))
    ap.add_argument("--lo", type=lambda s: int(s, 0))
    args = ap.parse_args()

    builds = available()
    if args.mode == "builds":
        for b in builds:
            print(b)
        return
    if not builds:
        raise SystemExit("[!] ما كاين حتى build فـoffsets/")

    O = load(args.build or builds[0])
    OV = {k: getattr(args, k) for k in ("gf", "mo", "lo") if getattr(args, k) is not None}

    root_check()
    {"scan": scan, "probe": probe, "esp": esp}[args.mode]()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
