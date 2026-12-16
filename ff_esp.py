#!/data/data/com.termux/files/usr/bin/python3
"""ESP خارجي لـFree Fire MAX · Termux + root.

    su -c "$HOME/ffmax-esp-termux/run.sh scan"
    su -c "$HOME/ffmax-esp-termux/run.sh probe"
    su -c "$HOME/ffmax-esp-termux/run.sh esp"

كيقرى /proc/<pid>/mem. بلا Frida، بلا hook.
"""
import argparse
import math
import os
import re
import struct
import subprocess
import sys
import time

from offsets import available, load

TMP = "/sdcard/ff_esp.png"
PKG = "com.dts.freefiremax"
MAX_DRAW = 25
SYSBIN = "/system/bin"

OV = {}          # overrides من سطر الأوامر: gf / mo / lo


def sysbin(name):
    p = os.path.join(SYSBIN, name)
    return p if os.path.exists(p) else name


def okp(v):
    return 0x10000 <= v < 0x7FFFFFFFFFFF and (v & 3) == 0


class Mem:
    def __init__(self, pid, so):
        self.pid = pid
        self.base = 0
        with open("/proc/%d/maps" % pid) as f:
            for ln in f:
                if so not in ln:
                    continue
                parts = ln.split()
                if len(parts) < 6:
                    continue
                a = int(parts[0].split("-")[0], 16)
                if not self.base or a < self.base:
                    self.base = a
        if not self.base:
            raise SystemExit("%s ماشي مابي — دخل للوبي الأول" % so)
        self.fd = os.open("/proc/%d/mem" % pid, os.O_RDONLY)

    def close(self):
        try:
            os.close(self.fd)
        except OSError:
            pass

    def raw(self, a, n):
        try:
            b = os.pread(self.fd, n, a)
        except OSError:
            return None
        return b if b and len(b) == n else None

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

    def mat4(self, a):
        b = self.raw(a, 64)
        return struct.unpack("<16f", b) if b else None

    def utf16(self, p, cap=28):
        if not okp(p):
            return ""
        n = self.u32(p + O.STR_LEN)
        if not (0 < n <= 64):
            return ""
        b = self.raw(p + O.STR_CHARS, min(n, cap) * 2)
        return b.decode("utf-16-le", "ignore").strip() if b else ""


# ---------------------------------------------------------------- بحث
def ranges(m, want=None, so=None):
    so = so or O.SO
    out = []
    with open("/proc/%d/maps" % m.pid) as f:
        for ln in f:
            if so not in ln:
                continue
            parts = ln.split()
            if len(parts) < 2 or (want and want not in parts[1]):
                continue
            lo, hi = (int(x, 16) for x in parts[0].split("-"))
            if hi > lo:
                out.append((lo, hi))
    return out


def find_bytes(m, rng, needle, limit=32):
    hits, CH = [], 1 << 20
    for lo, hi in rng:
        off = lo
        while off < hi and len(hits) < limit:
            n = min(CH, hi - off)
            buf = m.raw(off, n)
            if buf:
                i = buf.find(needle)
                while i >= 0 and len(hits) < limit:
                    hits.append(off + i)
                    i = buf.find(needle, i + 1)
            off += n
    return hits


def scan_qwords(m, rng, pred):
    CH = 1 << 20
    for lo, hi in rng:
        off = lo
        while off < hi:
            n = min(CH, hi - off)
            buf = m.raw(off, n)
            if buf:
                for i in range(0, n - 7, 8):
                    v = struct.unpack_from("<Q", buf, i)[0]
                    if pred(v):
                        yield off + i, v
            off += n


def cstr(m, a, n=48):
    if not okp(a):
        return ""
    b = m.raw(a, n)
    return b.split(b"\0")[0].decode("ascii", "ignore") if b else ""


def cls_name(m, cls):
    return cstr(m, m.u64(cls + 0x10))


def cls_ns(m, cls):
    return cstr(m, m.u64(cls + 0x18))


def obj_name(m, o):
    k = m.u64(o)
    return cls_name(m, k) if okp(k) else "?"


def dump_obj(m, o, span=0x600, want=None):
    for off in range(0, span, 8):
        v = m.u64(o + off)
        if not okp(v):
            continue
        nm = obj_name(m, v)
        if want and want not in nm:
            continue
        print("    +0x%03X  %#x  %s" % (off, v, nm))


def pkg_version():
    try:
        out = subprocess.run([sysbin("dumpsys"), "package", PKG],
                             capture_output=True, text=True).stdout
        mm = re.search(r"versionName=(\S+)", out)
        return mm.group(1) if mm else "?"
    except Exception:
        return "?"


# ---------------------------------------------------------------- scan
def scan():
    m = Mem(game_pid(), O.SO)
    print("pid   =", m.pid)
    print("base  =", hex(m.base))
    print("ver   =", pkg_version(), " (ملف الـoffsets كيقول %s)" % O.BUILD)
    print()

    ro = ranges(m, want=None)
    wo = ranges(m, want="w")
    names = find_bytes(m, ro, b"GameFacade\0", 16)
    print("GameFacade strings:", [hex(x) for x in names[:8]] or "والو")
    if not names:
        print("\nالأسماء يمكن مشفرة فهاد الـbuild — جرب build آخر ولا dump.cs.")
        m.close()
        return

    cands, seen = [], set()
    for na in names[:6]:
        for a, v in scan_qwords(m, wo, lambda q, na=na: q == na):
            cls = a - 0x10
            if cls in seen or not okp(m.u64(cls)):
                continue
            sf = m.u64(cls + O.SF)
            if not okp(sf):
                continue
            seen.add(cls)
            cands.append((a, cls, sf))

    print("مرشحين:", len(cands))
    best = None
    for i, (a, cls, sf) in enumerate(cands):
        print("\n[%d] slot=%#x  offset=%#x  ns=%r name=%r"
              % (i, a, a - m.base, cls_ns(m, cls), cls_name(m, cls)))
        mg = m.u64(sf + O.SF_MG)
        if not okp(mg):
            print("    MG+0x%X = 0" % O.SF_MG)
            continue
        print("    +0x%X -> %#x  (%s)" % (O.SF_MG, mg, obj_name(m, mg)))
        if best is None:
            best = (a, sf, mg)

    if not best:
        print("\nما لقيتش GameFacade محلول. اللعبة خدامة؟ نتا فاللوبي؟")
        m.close()
        return

    a, sf, mg = best
    print("\n=== أحسن مرشح: slot=%#x (offset %#x) ===" % (a, a - m.base))
    print("-- MatchGame: كنقلب على offset ديال MatchManager --")
    found = []
    for off in range(0, 0x400, 8):
        v = m.u64(mg + off)
        if not okp(v):
            continue
        nm = obj_name(m, v)
        if "Match" in nm:
            print("    +0x%03X -> %#x  %s" % (off, v, nm))
            found.append((off, v))
    if not found:
        print("    والو — دخل للساحة وعاود scan")

    for off, mgr in found:
        print("\n-- %s @ +0x%X: كنقلب على LocalPlayer --" % (obj_name(m, mgr), off))
        for o2 in range(0, 0x800, 8):
            v = m.u64(mgr + o2)
            if not okp(v):
                continue
            nm = obj_name(m, v)
            if "Player" in nm or "Entity" in nm:
                print("    +0x%03X -> %#x  %s" % (o2, v, nm))
        print("  dicts:")
        for d in O.DICTS:
            dd = m.u64(mgr + d)
            if okp(dd):
                print("    +0x%03X cnt=%d" % (d, m.u32(dd + O.DICT_COUNT)))

    print("\nشغل:  probe --gf %#x --mo %#x" % (a, found[0][0] if found else 0))
    m.close()


# ---------------------------------------------------------------- مجموعات
def dict_vals(m, d):
    if not okp(d):
        return
    ent = m.u64(d + O.DICT_ENTRIES)
    cnt = m.u32(d + O.DICT_COUNT)
    if not okp(ent) or not (0 < cnt < 0x800):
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
    if not okp(arr) or not (0 < n < 0x800):
        return
    for i in range(n):
        v = m.u64(arr + O.ARR_DATA + i * 8)
        if okp(v):
            yield v


def chain(m):
    gf = OV.get("gf") or (m.base + O.GAMEFACADE)
    cls = m.u64(gf)
    if not okp(cls):
        return None, 0
    sf = m.u64(cls + O.SF)
    if not okp(sf):
        return None, 0
    mg = m.u64(sf + O.SF_MG)
    if not okp(mg):
        return None, 0
    mgr = m.u64(mg + (OV.get("mo") or O.MG_MATCH))
    if not okp(mgr):
        return None, 0
    loc = m.u64(mgr + (OV.get("lo") or O.MATCH_LOCAL))
    if not okp(loc):
        loc = m.u64(mgr + O.MATCH_LOCAL_B)
    return mgr, (loc if okp(loc) else 0)


def players(m, mgr, local):
    seen = {local} if local else set()
    out = []
    for off in O.DICTS:
        for v in dict_vals(m, m.u64(mgr + off)):
            if v not in seen:
                seen.add(v)
                out.append(v)
    for off in O.LISTS:
        for v in list_items(m, m.u64(mgr + off)):
            if v not in seen:
                seen.add(v)
                out.append(v)
    return [p for p in out if okp(m.u64(p + O.CACHED)) and m.u32(p + O.UID)]


# ---------------------------------------------------------------- هيكل
def bone_positions(m, p):
    out = []
    for off in O.BONE_OFFS:
        v = m.u64(p + off)
        if not okp(v):
            continue
        tf = m.u64(v + O.NODE_TF)
        if not okp(tf):
            tf = v
        cp = m.u64(tf + O.CACHED)
        if not okp(cp):
            continue
        pos = m.vec3(cp + O.TF_POS)
        if not pos or not all(map(math.isfinite, pos)):
            continue
        if abs(pos[0]) > 1e5:
            continue
        out.append(pos)
    out.sort(key=lambda v: v[1], reverse=True)
    return out


def attr(m, p, key):
    a = m.u64(p + O.ATTRS)
    if not okp(a):
        return None
    d = m.u64(a + O.ATTR_DICT)
    if not okp(d):
        return None
    ent = m.u64(d + O.DICT_ENTRIES)
    cnt = m.u32(d + O.DICT_COUNT)
    if not okp(ent) or not (0 < cnt < 0x200):
        return None
    for i in range(cnt):
        e = ent + O.DICT_DATA + i * O.ATTR_STRIDE
        if m.u32(e + O.ATTR_KEY) == key:
            return m.f32(e + O.ATTR_VAL)
    return None


# ---------------------------------------------------------------- كاميرا
def view_matrix(m, mgr):
    cm = m.u64(mgr + O.CAMMGR)
    if not okp(cm):
        return None
    for off in (O.CCM_CAM, O.CCM_CAM_B):
        cam = m.u64(cm + off)
        if not okp(cam):
            continue
        cp = m.u64(cam + O.CACHED)
        if not okp(cp):
            continue
        mx = m.mat4(cp + O.CAM_MAT)
        if mx and all(map(math.isfinite, mx)) and any(abs(x) > 1e-6 for x in mx):
            return mx
    return None


def w2s(mx, x, y, z, w, h):
    cx = mx[0] * x + mx[4] * y + mx[8] * z + mx[12]
    cy = mx[1] * x + mx[5] * y + mx[9] * z + mx[13]
    cw = mx[3] * x + mx[7] * y + mx[11] * z + mx[15]
    if cw < 1e-4:
        return None
    return w * 0.5 * (1 + cx / cw), h * 0.5 * (1 - cy / cw)


# ---------------------------------------------------------------- نظام
def screen_size():
    try:
        out = subprocess.run([sysbin("wm"), "size"], capture_output=True,
                             text=True).stdout
        mm = re.search(r"(\d+)x(\d+)", out)
        if mm:
            return int(mm.group(1)), int(mm.group(2))
    except Exception:
        pass
    return 1080, 2400


def game_pid():
    for name in (PKG, PKG + ":unity"):
        try:
            r = subprocess.run([sysbin("pidof"), name], capture_output=True,
                               text=True).stdout.split()
        except FileNotFoundError:
            raise SystemExit("pidof ماشي موجود")
        if r:
            return int(r[0])
    raise SystemExit("اللعبة ماشي خدامة")


def root_check(mode):
    if os.geteuid() != 0:
        raise SystemExit(
            'خاصك root:\n  su -c "$HOME/ffmax-esp-termux/run.sh %s"' % mode
        )


# ---------------------------------------------------------------- probe
def probe():
    m = Mem(game_pid(), O.SO)
    print("pid  =", m.pid, "  base =", hex(m.base))
    if OV:
        print("overrides:", OV)
    slot = m.u64(OV.get("gf") or (m.base + O.GAMEFACADE))
    print("slot =", hex(slot), "(0x20011a9b = Assembly-CSharp مازال ما تحملش)")

    mgr, loc = chain(m)
    print("match =", hex(mgr or 0), "  local =", hex(loc))
    if not loc:
        print("\nالسلسلة مقطوعة. جرب:  scan")
        m.close()
        return

    print("uid =", m.u32(loc + O.UID), "  team =", m.u32(loc + O.TEAM),
          "  dead =", m.u32(loc + O.DEAD) & 0xFF)
    print("name =", repr(m.utf16(m.u64(loc + O.NAME))))

    print("\n-- مرشحات موضع Transform --")
    tfo = m.u64(loc + O.ROOT_TF)
    if okp(tfo):
        cp = m.u64(tfo + O.CACHED)
        if okp(cp):
            for o in (O.TF_POS, 0x38, 0x24):
                print("  +0x%02X ->" % o, m.vec3(cp + o))
        else:
            print("  CachedPtr فارغ")
    else:
        print("  CachedTransform فارغ")

    print("\n-- نودات الهيكل (مرتبة Y تنازلياً) --")
    bp = bone_positions(m, loc)
    for i, p in enumerate(bp):
        print("  %2d  %.2f  %.2f  %.2f" % (i, p[0], p[1], p[2]))
    if not bp:
        print("  والو — TF_POS ولا BONE_OFFS ماشي صحيحين")

    print("\n-- Attributes --")
    a = m.u64(loc + O.ATTRS)
    d = m.u64(a + O.ATTR_DICT) if okp(a) else 0
    ent = m.u64(d + O.DICT_ENTRIES) if okp(d) else 0
    cnt = m.u32(d + O.DICT_COUNT) if okp(d) else 0
    if okp(ent) and cnt:
        for i in range(min(cnt, 0x100)):
            e = ent + O.DICT_DATA + i * O.ATTR_STRIDE
            print("  %d : %.2f" % (m.u32(e + O.ATTR_KEY), m.f32(e + O.ATTR_VAL)))
    else:
        print("  فارغ")

    print("\n-- Matrix --")
    mx = view_matrix(m, mgr)
    print(" ", [round(v, 3) for v in mx] if mx else None)

    print("\n-- لاعبين --")
    print("  عدد:", len(players(m, mgr, loc)))
    m.close()


# ---------------------------------------------------------------- esp
def esp():
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype("/system/fonts/Roboto-Regular.ttf", 30)
    except Exception:
        font = ImageFont.load_default()

    m = Mem(game_pid(), O.SO)

    import shutil
    cols, rows = shutil.get_terminal_size((64, 40))
    sys.stdout.write("\033[2J")

    while True:
        t0 = time.time()
        try:
            mgr, loc = chain(m)
            if not mgr or not loc:
                time.sleep(0.4)
                continue

            mx = view_matrix(m, mgr)
            lp = bone_positions(m, loc)
            if not mx or not lp:
                time.sleep(0.2)
                continue
            lpos = lp[0]
            lteam = m.u32(loc + O.TEAM)

            subprocess.run(["screencap", "-p", TMP], capture_output=True)
            img = Image.open(TMP).convert("RGB")
        except (OSError, ValueError):
            time.sleep(0.3)
            continue

        dr = ImageDraw.Draw(img)
        iw, ih = img.size

        tgt = []
        for p in players(m, mgr, loc):
            if m.u32(p + O.DEAD) & 0xFF:
                continue
            if m.u32(p + O.TEAM) == lteam:
                continue
            b = bone_positions(m, p)
            if len(b) < 4:
                continue
            tgt.append((math.dist(b[0], lpos), p, b[0], b[-1]))
        tgt.sort(key=lambda t: -t[0])

        for dist, p, head, feet in tgt[:MAX_DRAW]:
            a = w2s(mx, head[0], head[1], head[2], iw, ih)
            c = w2s(mx, feet[0], feet[1], feet[2], iw, ih)
            if not a or not c:
                continue
            h = abs(c[1] - a[1])
            if not (6 < h < ih * 1.4):
                continue
            w = h * 0.52
            x1, y1 = a[0] - w / 2, a[1]
            x2, y2 = a[0] + w / 2, c[1]
            dr.rectangle([x1, y1, x2, y2], outline=(0, 255, 120), width=3)
            dr.line([(a[0], y2), (iw / 2, ih - 10)], fill=(0, 255, 120), width=1)

            hp = attr(m, p, O.HP_KEY)
            if hp and hp > 0:
                hp = min(hp, 200.0)
                bh = h * 0.7
                dr.rectangle([x1 - 9, y1, x1 - 4, y1 + bh], fill=(40, 40, 40))
                dr.rectangle([x1 - 9, y1 + bh * (1 - hp / 200), x1 - 4, y1 + bh],
                             fill=(0, 220, 0))

            nm = m.utf16(m.u64(p + O.NAME)) or "?"
            dr.text((x1, y1 - 34), "%s [%dm]" % (nm, dist), font=font,
                    fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))

        try:
            img.save(TMP)
        except OSError:
            continue

        sys.stdout.write("\033[H")
        subprocess.run(["chafa", "--size=%dx%d" % (cols, max(rows - 1, 10)),
                        "--symbols=block", "--colors=256", TMP])
        sys.stdout.write("enemies:%d  fps:%.1f\n" % (
            len(tgt), 1 / max(time.time() - t0, 1e-3)))
        sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("scan", "probe", "esp", "builds"))
    ap.add_argument("--build", default="ffmax_2_136_1")
    ap.add_argument("--gf", type=lambda s: int(s, 0), help="slot ديال GameFacade (عنوان مطلق)")
    ap.add_argument("--mo", type=lambda s: int(s, 0), help="offset MatchGame->MatchManager")
    ap.add_argument("--lo", type=lambda s: int(s, 0), help="offset MatchManager->LocalPlayer")
    args = ap.parse_args()

    if args.mode == "builds":
        for b in available():
            print("%-22s %s" % (b, getattr(load(b), "BUILD", "?")))
        return

    global O
    O = load(args.build)
    for k in ("gf", "mo", "lo"):
        if getattr(args, k) is not None:
            OV[k] = getattr(args, k)

    root_check(args.mode)
    if args.mode == "scan":
        scan()
    elif args.mode == "probe":
        probe()
    else:
        esp()


if __name__ == "__main__":
    main()
