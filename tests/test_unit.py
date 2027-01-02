#!/usr/bin/env python3
"""Runs CarPlayExample.exe, the very file for the unit, in an ARM emulator. Or that of your app, if it has the example's shell.cpp and
the same names for what goes between that and the page: APP_PKG=path/to/MyApp/build/pkg

  python build.py && python build.py --fake30 && python tests/test_unit.py [story] [-v] [--shard 2/6]        needs: pip install "unicorn>=2"

Windows CE, Qt, OpenGL ES and the decoder are stand-ins, from SensusAuto's tests/emulate.py (GPL 2.0). The unit's CarPlay program, its menu,
its player and the iPhone are stand-ins too, made after what the programs of an IHU 3.2 do; in the stories with _30, those of a 3.0, where a stand-in
takes the place of core/graph30.c as well (test_graph30.py is for that). So this shows that the program does what it
should with them, not that the unit behaves like them. Time is made up."""
import importlib.util
import ctypes
import json
import mmap
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

STORIES = ["show", "small", "menu", "jam", "silent", "nothing", "gone", "stale", "other", "othernone", "closed", "refused", "back", "busy", "leave", "own", "faster", "clock", "swipes", "broken", "early", "again", "tile", "smalltile", "rival", "connecting", "wrongplaces", "show_new", "menu_new", "leave_new", "tile_new", "other_new", "connecting_new", "wrongplaces_new",
           "map", "maplook", "maplooklive", "mapchip", "mapkeys", "mapslow", "mapother", "map_new", "nextphone_new", "mapdown", "maptries", "mapflaps", "mapback", "mapwrong", "mapdeaf", "mapended", "mapbroken", "maptaken", "share", "shareknown", "shareother", "sharedown", "sharetwice", "early4", "direct", "directother", "directfew", "directstart", "sorting", "reverse", "reverse_call", "reverse_dark", "reverse_short", "reverse_end", "reverse_new", "lateword", "replug", "nextphone", "sametime", "lateend", "lastcall", "swapped", "secondchance", "fullline", "oldtouches", "camerareplug", "camerareplugsoon", "camerareplugafter", "camerareplugmoment", "stopcopy", "mapthreads", "twice", "twice_word", "queuelock"]
STORIES += [s + unit for s in ("freedgone", "pinch", "pinchpulled", "pinchuntied", "pinchlate", "pinchother", "together", "otherleft") for unit in ("", "_new", "_30")]
STORIES += ["secondword", "othernone_30"]
STORIES += ["burst"]
STORIES += ["mapcamera", "mapcamera_new", "mapcamera_30"]
STORIES += ["unasked", "unaskedfirst", "unaskedquick", "unaskedtile", "unaskedopen", "unaskedlate", "unaskedbusy", "unaskedleft", "unaskedagain", "unaskedthere", "unaskedaway", "unaskedown", "unaskedshut", "unaskedshutold", "unaskedshutown", "unaskedloan", "unaskedmore", "unaskedend", "unaskedendlarge", "waitsasked", "waitsleft", "adapterfirst", "cableonly"]
STORIES += ["freed", "freed_30", "fewslots"]
STORIES += ["slowpage"] + ["slowpage%s_30" % s for s in ("", "bad", "twice", "off", "again", "wait", "left", "dies")]
STORIES += ["mapnamed", "mapnamed_30", "mapunnamed"]
STORIES += [s + "_30" for s in ("older", "map", "maplook", "maplooklive", "mapthreads", "mapother", "mapdown", "maptries", "mapflaps", "mapback", "mapwrong", "mapdeaf", "mapended", "mapbroken", "mapslow", "maptaken", "mapover", "mapforced", "mapnospare", "mapneeds", "mapneedsdrawn", "mapdriver", "plane", "small", "menu", "jam", "playerless", "lateend", "silent", "nothing", "gone", "stale", "other", "wrongplaces", "closed", "refused", "back", "busy", "leave", "own", "faster", "clock", "swipes", "broken", "early", "again",
                                "rival", "connecting", "swapped", "secondchance", "nextphone", "away", "strange", "handed", "nolist", "toolate", "slow", "race", "race2", "covered", "coveredlong", "camerareplug", "camerareplugsoon", "camerareplugafter", "camerareplughome", "camerareplugend", "camerareplugcall", "camerareplugmoment", "camerastream", "camerarace", "cameratwice", "camerafirst", "reverse", "reverse_call", "reverse_short", "reverse_end", "reverse_late", "reverse_twice", "reverse_left", "reverse_cross", "reverse_pending", "owner2", "reverse_gap", "reverse_jam", "reverse_popup", "camerahomesees", "camerahome", "camerahomeback", "camerahomecall", "camerahomeend", "camerahomeother", "camerahomeunplug", "saysno", "notjoined", "nokey", "opening", "twice", "notmade", "queuelock",
                                "rejoin", "rejoinpause", "rejoinsilent", "rejoinmutekept", "rejoinagain", "rejoinagain2", "rejoinagain3", "rejoinagain4", "rejoinagain5", "rejoinagain6", "rejoinagain7", "rejoincall", "rejoinlost", "rejoinself", "rejoinpulled", "rejoinend", "rejoinyank", "rejoinlate", "rejoinjam", "rejointired", "rejoinmark", "rejoinmend", "rejoinmend2", "stillfull", "notfull", "beginjam", "beginlost", "crossed", "rejoincamera", "rejoinpending", "rejoincovered", "rejoinring", "rejoinonce", "rejoinoff", "rejoinother", "otherphone", "rejoinendjam",
                                "drawnwell", "drawncut", "drawnturn", "drawnpile", "drawnfails", "drawnslower",
                                "takes", "takescamera", "takescall", "takesmenu", "takesend", "takesnew", "takeslate", "noyes", "noyessoon", "noyeslate", "noyesnever", "noyesafter", "noyescamera", "noyescall", "noyesmenu", "noyesend", "noyescovered", "noyesnew",
                                "adapter", "adaptersoon", "adapterlate", "adapterterms", "adaptertwice", "adapternever", "adapteralways", "adaptercamera", "adaptercall", "adaptercovered", "adaptermenu", "adapterend", "adapterpulled", "adapterhome", "adapterleft", "adapterstop", "adapterstopgo", "adapterslow", "adapternew", "adapterseen", "adapterpage", "adapterpagenever", "adapterpagealways")] + ["race", "race2"]
STORIES += [s + unit for s in ("ownpage", "ownaway", "ownaside", "ownbusy", "ownasked", "owntile", "ownopen", "ownstale", "ownlast", "owndown", "ownturn") for unit in ("", "_30")]
STORIES += ["ownback", "ownend"]
# seconds on GitHub, of those that take long; it is enough if they are about right. Each run prints its longest
TAKES = {"maptaken": 111, "mapthreads": 100, "mapcamera_new": 96, "maplook": 70, "mapcamera": 68, "sametime": 67, "mapdeaf": 66, "unaskedmore": 64,
         "unaskedagain": 64, "mapslow": 57, "show": 56, "early": 51, "mapcamera_30": 50, "show_new": 46, "unaskedloan": 46, "mapback": 43, "mapbroken": 39,
         "direct": 35, "unaskedshutold": 35, "unaskedown": 34, "maplooklive": 34, "mapended_30": 34, "share": 34, "mapwrong": 34, "unaskedshutown": 33,
         "mapended": 33, "unaskedaway": 32, "unaskedshut": 30, "reverse_short": 27, "camerareplugsoon": 26, "maplook_30": 25, "mapslow_30": 24, "reverse_new":
         24, "mapdriver_30": 23, "reverse": 22, "map_new": 20, "map": 18, "swipes": 17, "jam": 16, "mapback_30": 16, "tile_new": 16, "mapbroken_30": 15,
         "unaskedquick": 14, "map_30": 14, "mapthreads_30": 14, "reverse_dark": 14, "early4": 13, "menu": 13, "shareother": 13, "reverse_call": 13,
         "unaskedend": 12, "maplooklive_30": 11, "early_30": 11, "cableonly": 11, "owntile": 10, "mapdeaf_30": 10, "directother": 10, "maptaken_30": 9,
         "sharetwice": 9, "unasked": 9, "tile": 9, "mapflaps_30": 8, "pinch_new": 8, "oldtouches": 8, "reverse_30": 8, "menu_new": 8, "mapwrong_30": 8,
         "unaskedfirst": 8}


def part(at, of):
    """this part of the stories when several PCs share them: the longest are dealt out first, each to the PC that has the least to do"""
    parts = [[0, []] for _ in range(of)]
    for s in sorted(STORIES, key=lambda s: -TAKES.get(s, 3)): p = min(parts, key=lambda p: p[0]); p[0] += TAKES.get(s, 3); p[1].append(s)
    return parts[at - 1][1]


def run_all(stories, more=()):
    """each is a program of its own, as many at once as there are processors, the longest first. Gives those that failed"""
    def one(s): t = time.monotonic(); d = subprocess.run([sys.executable, os.path.abspath(__file__), s, *more], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); return s, d, time.monotonic() - t
    with ThreadPoolExecutor(min(len(stories), os.cpu_count() or 1)) as pool: done = list(pool.map(one, sorted(stories, key=lambda s: -TAKES.get(s, 3))))
    print("".join(d.stdout for _, d, _ in done), end="")
    print("%d stories, the longest: %s" % (len(done), ", ".join("%s %.0f s" % (s, t) for s, _, t in sorted(done, key=lambda x: -x[2])[:25])))
    return [s for s, d, _ in done if d.returncode]


if "--shard" in sys.argv:                                                     # 2/6: only the second of six parts
    i = sys.argv.index("--shard"); at, of = map(int, sys.argv[i + 1].split("/")); del sys.argv[i:i + 2]
    if not 1 <= at <= of: sys.exit("--shard is like 2/6")
    STORIES = part(at, of)
if len(sys.argv) < 2 or sys.argv[1] not in STORIES + ["speed", "speedmap"]:              # those two: for test_speed.py
    failed = run_all(STORIES, sys.argv[1:])
    sys.exit("FAILED: " + ", ".join(failed) if failed else 0)

from unicorn import Uc, UcError, UC_ARCH_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_THUMB, UC_PROT_READ, UC_PROT_WRITE  # noqa: E402
from unicorn.arm_const import *  # noqa: E402, F403

CASE, VERBOSE = sys.argv[1], "-v" in sys.argv
STORY, NEW, OLD = CASE.removesuffix("_new").removesuffix("_30"), CASE.endswith("_new"), CASE.endswith("_30")      # _new: with the other DiPO.exe of a 3.2 that is known, 0F5D5C05; _30: with a 3.0's
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.abspath(os.environ.get("APP_PKG") or os.path.join(ROOT, "build", "pkg"))      # another app on this core: its build/pkg
if OLD:
    PKG = os.path.join(os.path.dirname(PKG), "fake30", "pkg")
    if not os.path.isdir(PKG): sys.exit("FAILED %s: there is no %s, run build.py --fake30 first" % (CASE, PKG))
UNIT = os.path.join(os.path.dirname(PKG), "test", CASE)
MANIFEST = open(os.path.join(PKG, "ManifestFile.ini"), "rb").read().decode("utf-16")
EXE, APP_ID = re.search(r'ViewProcessName\s*= "([^"]+)"', MANIFEST).group(1), re.search(r"PackageID\s*= (0x\w+)", MANIFEST).group(1)
HOME = "\\HDD3\\Qt\\%s\\" % APP_ID
STUBS, HEAP, HEAP_SIZE, STACKS, STACK, BACK, SHARED = 0x70000000, 0x20000000, 0x08000000, 0x60000000, 0x100000, 0x700FFF00, 0x58000000
R = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
NEVER = float("inf")


def real(path): return os.path.join(UNIT, *[p for p in path.split("\\") if p])


def put(path, data=b""):
    os.makedirs(os.path.dirname(real(path)), exist_ok=True)
    open(real(path), "wb").write(data)


shutil.rmtree(UNIT, ignore_errors=True)
shutil.copytree(PKG, real(HOME + "app"))

# ---- the processor and its memory ----
uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
uc.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A9 if OLD else UC_CPU_ARM_CORTEX_A15)      # a 3.0's refuses sdiv, udiv and vfma
uc.reg_write(UC_ARM_REG_C1_C0_2, uc.reg_read(UC_ARM_REG_C1_C0_2) | (0xF << 20))
uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)


def straight(uc):
    """Unicorn's own functions for one register or one word take ten times as long, and a story asks for millions of them. Another release of it may not have what is used here: then they stay"""
    try: from unicorn.unicorn_py3.unicorn import uclib; unit = uc._uch
    except (ImportError, AttributeError): return uc.reg_read, lambda a: struct.unpack("<I", uc.mem_read(a, 4))[0], lambda: [uc.reg_read(r) for r in R[:3]]
    read, look, slow = uclib.uc_reg_read, uclib.uc_mem_read, uc.reg_read
    value = ctypes.c_uint32(); at, as_bytes, plain = ctypes.byref(value), (ctypes.c_char * 4).from_buffer(value), set(R) | {UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC}

    def reg_read(r, *more):
        if r not in plain or read(unit, r, at): return slow(r, *more)
        return value.value

    def word(a):
        e = look(unit, a, as_bytes, 4)
        if e: raise UcError(e, a, 4)
        return value.value
    three, ids, batch = (ctypes.c_uint32 * 3)(), (ctypes.c_int * 3)(*R[:3]), uclib.uc_reg_read_batch
    places = (ctypes.c_void_p * 3)(*[ctypes.addressof(three) + 4 * i for i in range(3)])

    def first_three():
        e = batch(unit, ids, places, 3)
        if e: raise UcError(e)
        return three
    return reg_read, word, first_three


uc.reg_read, u32, first_three = straight(uc)
i32 = lambda a: struct.unpack("<i", uc.mem_read(a, 4))[0]
s32 = lambda v: v - (1 << 32) if v >> 31 else v
w32 = lambda a, *v: uc.mem_write(a, struct.pack("<%dI" % len(v), *[x & 0xFFFFFFFF for x in v]))
wput = lambda a, t: uc.mem_write(a, t.encode("utf-16le") + b"\0\0")
for at, n in ((STUBS, 0x100000), (STACKS, 32 * STACK), (SHARED, 0x100000)): uc.mem_map(at, n)
ours = []                                # memory for pictures, never for code: where the program has it, where that ends, and how far from there the PC has it


def map_ours(at, n):
    m = mmap.mmap(-1, n); here = ctypes.addressof(ctypes.c_char.from_buffer(m))
    uc.mem_map_ptr(at, n, UC_PROT_READ | UC_PROT_WRITE, here); ours.append((at, at + n, here - at, m))


def copy(to, from_, n):
    """memcpy. Most of what a story calls is this, for the rows of pictures: directly in the PC's memory it takes a tenth of the time"""
    a = b = None
    for at, end, off, _ in ours:
        if at <= to and to + n <= end: a = to + off
        if at <= from_ and from_ + n <= end: b = from_ + off
    if a is None or b is None: uc.mem_write(to, bytes(uc.mem_read(from_, n)))
    else: ctypes.memmove(a, b, n)


map_ours(HEAP, HEAP_SIZE)
heap_at, sizes, spare = HEAP, {}, {}


def cstr(a):
    b = b""
    while b"\0" not in b: b += bytes(uc.mem_read(a + len(b), 16))
    return b[:b.index(b"\0")].decode("latin-1")


def wstr(a, n=None):
    out = ""
    while n is None or len(out) < n:
        c = struct.unpack("<H", uc.mem_read(a + 2 * len(out), 2))[0]
        if n is None and not c: break
        out += chr(c)
    return out


def alloc(n):
    global heap_at
    n = max(16, (n + 15) & ~15)
    if spare.get(n): a = spare[n].pop(); uc.mem_write(a, b"\0" * n)
    else:
        a, heap_at = heap_at, heap_at + n + 16
        assert heap_at < HEAP + HEAP_SIZE, "out of memory"
        uc.mem_write(a + n, b"\xA5" * 16)                # a fence behind each block
    sizes[a] = n
    return a


# ---- the program ----
exe = open(os.path.join(PKG, EXE), "rb").read()
pe = struct.unpack_from("<I", exe, 0x3C)[0]
opt = pe + 24
entry, base = struct.unpack_from("<I", exe, opt + 16)[0], struct.unpack_from("<I", exe, opt + 28)[0]
uc.mem_map(base, (struct.unpack_from("<I", exe, opt + 56)[0] + 0xFFF) & ~0xFFF)
for i in range(struct.unpack_from("<H", exe, pe + 6)[0]):
    vs, va, rs, ro = struct.unpack_from("<4I", exe, opt + struct.unpack_from("<H", exe, pe + 20)[0] + 40 * i + 8)
    uc.mem_write(base + va, exe[ro:ro + min(rs, vs)])


def device(at, size, written):
    """memory that tells what is written there. A hook for that would make every access to any memory slower, up to four times"""
    mem = bytearray(size)
    def read(_uc, a, n, _): return int.from_bytes(mem[a:a + n], "little")
    def write(_uc, a, n, v, _):
        mem[a:a + n] = (v & (1 << 8 * n) - 1).to_bytes(n, "little")
        written(a, v & 0xFFFFFFFF)
    uc.mmio_map(at, size, read, None, write, None)
    return mem


names, by_name = [], {}


def stub(name):
    if name not in by_name:
        by_name[name] = STUBS + 4 * len(names)
        uc.mem_write(by_name[name], b"\x70\x47\x00\xbf")      # bx lr
        names.append(name)
    return by_name[name] | 1


o = base + struct.unpack_from("<I", exe, opt + 104)[0]
while u32(o + 12):
    ilt, iat, k = base + (u32(o) or u32(o + 16)), base + u32(o + 16), 0
    while u32(ilt + 4 * k):
        n = cstr(base + u32(ilt + 4 * k) + 2)
        w32(iat + 4 * k, alloc(32) if n.startswith("?staticMetaObject") else stub(n))
        k += 1
    o += 20

# ---- threads: one runs until it waits ----
now, stop, in_call, ended = 1000.0, None, 0, None
threads, current, stacks, born, pending = [], None, list(range(32)), [], []      # born: function, argument, handle


class Thread:
    def __init__(self, fn, args, name):
        self.name, self.wake, self.on, self.then, self.waits_for, self.handle = name, now, None, None, None, 0
        self.place = stacks.pop(0)
        for r in R: uc.reg_write(r, 0)
        for r, a in zip(R, args): uc.reg_write(r, a & 0xFFFFFFFF)
        sp = STACKS + STACK * (self.place + 1) - 64
        for i, a in enumerate(args[4:]): w32(sp + 4 * i, a)
        uc.reg_write(UC_ARM_REG_SP, sp)
        uc.reg_write(UC_ARM_REG_LR, BACK | 1)
        uc.reg_write(UC_ARM_REG_PC, fn)
        self.ctx, self.pc = uc.context_save(), fn


def run(t, result=None):
    global current, stop
    current, stop = t, None
    work["wakes"] += 1
    uc.context_restore(t.ctx)
    if result is not None: uc.reg_write(R[0], result & 0xFFFFFFFF)
    try: uc.emu_start(t.pc, BACK)
    except UcError as e:
        print("CRASH in", t.name, e, "pc %x lr %x sp %x" % tuple(uc.reg_read(r) for r in (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP)))
        raise
    if stop is None:
        t.wake = NEVER
        if t in threads: threads.remove(t)
        stacks.append(t.place); events[t.handle] = True
        return "ended"
    t.pc, t.ctx = uc.reg_read(UC_ARM_REG_LR), uc.context_save()
    if stop != "Wait": t.waits_for = None
    return stop


def pause(why, until_, on=None, then=None):
    global stop
    assert not in_call, "the first thread waits in " + why
    assert not held, "asleep with the unit's lock %s" % held
    stop = why
    current.wake, current.on, current.then = until_, on, then
    uc.emu_stop()


def call(fn, *args):
    """a function of the program on the first thread, which waits in exec()"""
    global in_call, current
    before, current = current, gui
    uc.context_restore(gui.ctx)
    for r, v in zip(R, args): uc.reg_write(r, v & 0xFFFFFFFF)
    uc.reg_write(UC_ARM_REG_LR, BACK | 1)
    in_call = 1
    uc.emu_start(fn, BACK)
    in_call = 0; current = before
    return uc.reg_read(R[0])


# ---- the stand-ins ----
work = dict.fromkeys(("wakes", "calls", "gl", "written", "uploaded", "looks", "log", "code", "redraws", "waits"), 0)      # what the program did, for speed()
files, events, next_handle, locks, last_error, held, soon_done = {}, {}, 100, {}, 0, [], []
abandoned = set()                       # locks that a program of the car's had when it ended
props, links, timers, drawn, updates, tiles = {}, {}, {}, {}, 0, []
came, out_at, late, rows = 0, None, [], []                                   # signals on their way to the window's thread; when a picture was decoded; how long each took to be drawn
layout = (0, 0, 0, 0, 0, 0, 0)
running, free_mb = ["nk.exe", "QtArbiter.exe", "DiPO.exe", EXE], 2000
owned = []                                                                   # names that other programs have
SHARED_LOGS = "\\HDD3\\homebrew\\logs\\" + EXE[:-4]                         # ihu/applog.h
MAY_WRITE = re.compile(re.escape(HOME) + r"data|^\\UH\d\\CarPlay-logs\\view-\d+\.log$|^\\HDD3\\homebrew(\\logs(\\%s(\\view(\.\d)?\.log)?)?)?$" % EXE[:-4], re.I)


class Share:
    """memory that the graphics read too, and what they make of it: each dot of a texture is four bytes of it"""
    AT, STEP, SIZE = 0x94000000, 0x200000, 0x800000
    high, uniform, two_bytes = {}, {}, False
    pieces, images, textures, order, frame, last, seen, rows, failed = {}, {}, {}, "", 0, 0, [], [], []

    def make():
        w, h, about = arg(0), arg(1), arg(2); assert (w, h) == (192, 1344), (w, h)
        i = next(i for i in range(4) if i not in Share.pieces); Share.pieces[i] = 1
        at = Share.AT + i * Share.STEP; w32(about, w, h, 0, at, at, 0x41BF7384); return 0x7B000010 + i
    def image():
        assert (arg(1), arg(2)) == (0, 0x30B0); w, h, kind, at = struct.unpack("<4I", uc.mem_read(arg(3), 16)); assert w == 192 and not at & 15; Share.high[at] = h; Share.two_bytes = kind != 2; Share.images[at + 1] = at; return at + 1
    def written(at):                                     # not one that is on the screen or was until just now
        if (at - Share.AT) % Share.STEP == 0 and at in Share.seen[-2:]: Share.failed.append(at)
    def read(w, h):
        """what the program for shared pictures makes of the texture, dot by dot"""
        a = Share.textures[Share.last]; all_ = bytes(uc.mem_read(a, 768 * Share.high[a])); top, end = Share.high[a] * 2 // 3, round(Share.uniform[2][1]); up = end - round(end * Share.uniform[1][1]); assert Share.uniform[3] == (top, Share.high[a]); m = lambda x, y: all_[y * 768 + x]
        swap = STORY == "shareknown"                     # these graphics have red and blue the other way round
        def byte(x, y): i = x & 3; i = i if (Share.order == "rgba") == swap else (2, 1, 0, 3)[i]; return m((x & ~3) + i, y) if STORY != "shareother" and not Share.two_bytes and not (STORY == "directother" and a < Share.AT) else 9
        limit, out = (lambda v: max(0, min(255, round(v)))), bytearray()
        Y = [[byte(x, up + y) for x in range(w)] for y in range(h)]; C = {y: [byte(x, top + y) for x in range(w)] for y in range(max(0, up // 2 - 1), end // 2)}
        def colour(x, y, k):
            px, py = x // 2, (up + y) // 2; qx, qy = max(0, min(w // 2 - 1, px + (1 if x & 1 else -1))), max(0, min(end // 2 - 1, py + (1 if y & 1 else -1)))
            return (9 * C[py][2 * px + k] + 3 * C[py][2 * qx + k] + 3 * C[qy][2 * px + k] + C[qy][2 * qx + k]) / 16 - 128
        for y in reversed(range(h)):
            for x in range(w):
                l, u, v = (Y[y][x] - 16) * 1.1644, colour(x, y, 0), colour(x, y, 1)
                out += bytes((limit(l + 1.596 * v), limit(l - .3918 * u - .813 * v), limit(l + 2.0172 * u), 255))
        return bytes(out)


map_ours(Share.AT, Share.SIZE)


class Held:
    """a thread that loses the processor in the middle of copying out of one of the decoder's buffers, and whether that buffer goes meanwhile"""
    wanted, at, gone = False, 0, False
    def done(): Held.at = 0; return 0


class Decoder:
    comp, cb, state, ports, buffers, inputs, free_out, given, made, freed, delay, deaf, ready = 0, 0, 1, {}, {0: [], 1: []}, [], [], [], 0, 0, 0, False, 0
    use, open_ = "", 0
    first = 0                                                                 # how long it takes until it comes to its first picture


def arg(i): return uc.reg_read(R[i]) if i < 4 else u32(uc.reg_read(UC_ARM_REG_SP) + 4 * (i - 4))


def handle(v):
    global next_handle
    next_handle += 4
    files[next_handle] = v
    return next_handle


def changes(path):
    assert MAY_WRITE.match(path), "it writes to " + path
    return real(path)


def find_data(a, d, name):
    p = os.path.join(d, name)
    uc.mem_write(a, b"\0" * 560)
    w32(a, 0x10 if os.path.isdir(p) else 0x80); w32(a + 28, 0, os.stat(p).st_size)
    wput(a + 40, name)


def omx_state(d, new): d.state = new; pending.append((u32(d.cb), (d.comp, 0, 0, 0, new, 0)))


def on_call(_uc, at, _size, _):
    global updates, last_error, came, out_at, now
    n = names[(at - STUBS) // 4]
    if n == "memcpy":                                    # by far the most of them
        to, from_, size = first_three()
        work["calls"] += 1; work["written"] += size
        if Share.AT <= to < Share.AT + Share.SIZE: Share.written(to)
        copy(to, from_, size)
        if Held.wanted and not in_call and any(u32(b + 8) <= from_ < u32(b + 8) + sizes[u32(b + 8)] for b in Decoder.buffers[1]):
            Held.wanted, Held.at = False, from_; return pause("memcpy", now + 400, None, Held.done)
        return
    r = 0
    if n not in ("EnterCriticalSection", "LeaveCriticalSection"): work["calls"] += 1
    if n[:2] == "gl": work["gl"] += 1
    if n == "glTexSubImage2D": work["uploaded"] += arg(4) * arg(5) * {0x1909: 1, 0x190A: 2}.get(arg(6), 4)
    elif n == "ReadProcessMemory": work["looks"] += 1
    elif n == "WriteFile": work["log"] += arg(2)
    if n.startswith("omx."): dec = Decoder; assert dec.use and dec.comp == arg(0)
    elif n == "OMX_Deinit": assert not Decoder.use
    if n == "EnterCriticalSection":
        o = locks.get(arg(0))
        assert o is None or o[0] is current, "%s waits for a lock that %s holds while it sleeps" % (current.name, o[0].name)
        locks[arg(0)] = (current, (o[1] if o else 0) + 1); return
    if n == "LeaveCriticalSection":
        o = locks[arg(0)]; assert o[0] is current
        locks[arg(0)] = (current, o[1] - 1) if o[1] > 1 else None; return
    if n == "GetTickCount": r = int(now)
    elif n == "LocalAlloc": r = alloc(arg(1))
    elif n == "LocalFree": spare.setdefault(sizes.pop(arg(0)), []).append(arg(0))
    elif n == "Sleep": return pause("Sleep", now + max(1, arg(0)))
    elif n == "CreateEventW": r = handle("event " + (wstr(arg(3)) if arg(3) else "")); events[r] = bool(arg(2))
    elif n == "CreateMutexW": r = handle("mutex " + (wstr(arg(2)) if arg(2) else "")); last_error = 183 if arg(2) and wstr(arg(2)) in owned else 0
    elif n == "ReleaseMutex": held.remove(files[arg(0)]); r = 1
    elif n == "EventModify":
        events[arg(0)] = arg(1) == 3; r = 1
        if files[arg(0)] == "event DIPOQUEUEEVENT": events[arg(0)] = False; Car.signal()
        if files[arg(0)] == "event UI_FUNCDB_SERVER_FUNCWAIT_07": Car.signalled = True
        if files[arg(0)] == "event EVHANDLER_EVNAME_7": Car.woken = True
    elif n == "WaitForSingleObject":
        e, ms = arg(0), arg(1)
        if files[e] == "mutex UI_FUNCDB_QUEUE_SYNC_FUNCTION_07" and Car.locked:
            def ours(): held.append(files[e]); return 0
            return pause("Wait", now + ms, lambda: not Car.locked, lambda: 258 if Car.locked else ours())
        if files[e][:5] == "mutex": held.append(files[e]); uc.reg_write(R[0], 0x80 if any(files[e].endswith(n) for n in abandoned) else 0); return      # pause() sees to it that none is held in sleep

        def end():
            if events.get(e): events[e] = False; return 0
            return 258
        current.waits_for = files[e]
        return pause("Wait", NEVER if ms == 0xFFFFFFFF else now + ms, lambda: events.get(e), end)
    elif n in ("GetLocalTime", "GetSystemTime"): uc.mem_write(arg(0), struct.pack("<8H", 2026, 12, 6, 26, 12, 30, 15, 0))
    elif n == "GetLastError": r = last_error
    elif n == "SetLastError": last_error = arg(0)
    elif n == "GetDiskFreeSpaceExW": uc.mem_write(arg(1), struct.pack("<Q", free_mb << 20)); r = 1
    elif n == "GetModuleFileNameW": wput(arg(1), HOME + "app\\" + EXE); r = len(HOME) + 4 + len(EXE)
    elif n == "CreateFileMappingW": r = handle(wstr(arg(5))); last_error = 183 if files[r] in Car.shared else 0
    elif n == "MapViewOfFile": r = Car.shared[files[arg(0)]]
    elif n == "UnmapViewOfFile": assert arg(0) in Car.shared.values(); r = 1
    # files
    elif n == "CreateFileW":
        name, w, how = wstr(arg(0)), arg(1) & 0x40000000, arg(4)
        if name == "DTD1:": assert OLD and STORY[:3] == "map"; uc.reg_write(R[0], handle(name)); return
        p = changes(name) if w else real(name)
        try:
            r = handle(open(p, "rb" if not w else "r+b" if how == 3 or how == 4 and os.path.exists(p) else "w+b"))
        except OSError: r, last_error = 0xFFFFFFFF, 2
    elif n == "ReadFile": d = files[arg(0)].read(arg(2)); uc.mem_write(arg(1), d); w32(arg(3), len(d)); r = 1
    elif n == "WriteFile":
        text = bytes(uc.mem_read(arg(1), arg(2))); files[arg(0)].write(text); w32(arg(3), arg(2)); r = 1
        if STORY == "rejoinpending" and b"session is to end" in text and not Car.pended:      # the menu says "camera", and DiPO.exe has not come to it yet. It never does if the app's call takes its place
            Car.pended = True; w32(Car.QUEUE + 20, 0, 0); soon_done.append((now + 60, lambda: Car.said(0) if (u32(Car.QUEUE + 20), u32(Car.QUEUE + 24)) == (0, 0) else Car.wiped.append(now)))
        if STORY == "rejoinyank" and b"next session is to begin" in text and Car.get(Car.SESSION) == 2: Car.unplug()
    elif n == "SetFilePointer": files[arg(0)].seek(s32(arg(1)), arg(3)); r = files[arg(0)].tell()
    elif n == "GetFileSize":
        f = files[arg(0)]
        if f.writable(): f.flush()
        r = os.fstat(f.fileno()).st_size
    elif n == "FlushFileBuffers": files[arg(0)].flush(); r = 1
    elif n in ("CloseHandle", "CloseToolhelp32Snapshot", "FindClose"):
        f = files.pop(arg(0), None); r = 1
        if hasattr(f, "close"): f.close()
    elif n in ("DeleteFileW", "MoveFileW", "CreateDirectoryW"):
        p = changes(wstr(arg(0)))
        try: os.remove(p) if n[0] == "D" else os.mkdir(p) if n[0] == "C" else os.rename(p, changes(wstr(arg(1)))); r = 1
        except OSError: pass
        if STORY == "rejoinendjam" and p.endswith("rejoin-try"): return pause("DeleteFileW", now + 60, None, lambda: 1)      # the worker does not get the processor for a while
    elif n == "GetFileAttributesW": p = real(wstr(arg(0))); r = 0xFFFFFFFF if not os.path.exists(p) else 0x10 if os.path.isdir(p) else 0x80
    elif n == "FindFirstFileW":
        d, _, pat = wstr(arg(0)).rpartition("\\")
        d = real(d); pat = pat.rstrip("*").lower()
        got = sorted(f for f in os.listdir(d) if f.lower().startswith(pat)) if os.path.isdir(d) else []
        if got: find_data(arg(1), d, got[0]); r = handle([d, got[1:]])
        else: r = 0xFFFFFFFF
    elif n == "FindNextFileW":
        d, rest = files[arg(0)]
        if rest: find_data(arg(1), d, rest.pop(0)); r = 1
    elif n == "wsprintfW":
        f, k, out, i = wstr(arg(1)), 2, "", 0
        while i < len(f):
            if f[i] != "%": out += f[i]; i += 1; continue
            j = i + 1
            while f[j] in "0123456789": j += 1
            out += wstr(arg(k)) if f[j] == "s" else ("%" + f[i + 1:j + 1]) % arg(k); k += 1; i = j + 1
        wput(arg(0), out); r = len(out)
    # programs and libraries
    elif n == "CreateThread": r = handle("thread"); events[r] = False; born.append((arg(2), arg(3), r)); arg(5) and w32(arg(5), 0x500)
    elif n in ("CeSetThreadPriority", "AddVectoredExceptionHandler"): r = 1
    elif n == "LoadLibraryW": r = handle(wstr(arg(0)))
    elif n == "GetProcAddressW": r = stub(wstr(arg(1)))
    elif n == "??_FIPI_ExternalInterface@@QAAXXZ": uc.mem_write(arg(0), b"\1" * 0x600); Car.interface = arg(0)
    elif n == "?GetInstance@IPI_ExternalInterface@@KAPAV1@XZ": r = Car.interface
    elif n == "CreateToolhelp32Snapshot": r = handle([list(enumerate(running)), 0])
    elif n in ("Process32First", "Process32Next"):
        have, i = s = files[arg(0)]
        s[1] += 1
        if i < len(have): a = arg(1); assert u32(a) == 564, u32(a); r = 1; w32(a + 8, 0x100 + have[i][0]); wput(a + 36, have[i][1])
    # the unit's CarPlay program
    elif n == "OpenProcess": assert arg(2) == Car.ID; r = 0 if STORY == "closed" else handle("DiPO.exe"); last_error = 5
    elif n == "ReadProcessMemory":
        a, size = arg(1), arg(3); Car.copied.append(size)
        if arg(0) == 0x42 and n == "ReadProcessMemory":              # the program itself: is that memory there?
            try: uc.mem_write(arg(2), bytes(uc.mem_read(arg(1), arg(3)))); r = 1
            except UcError: r = 0
            uc.reg_write(R[0], r); return
        assert files[arg(0)] == "DiPO.exe"
        if Car.lives and Dim.LIB <= a and a + size <= Dim.END: uc.mem_write(arg(2), bytes(uc.mem_read(a, size))); w32(arg(4), size); r = 1
        elif Car.lives and Car.LOW <= a and a + size <= Car.HIGH:
            if Car.pending and a == Car.INPUT + 0x38 and Car.get(a) == 1:       # the menu says "camera", and DiPO.exe has not come to it yet. It never does if the app's call takes its place
                Car.pending = False; w32(Car.QUEUE + 20, 0, 0); soon_done.append((now + 60, lambda: Car.said(0) if (u32(Car.QUEUE + 20), u32(Car.QUEUE + 24)) == (0, 0) else Car.wiped.append(now)))
            uc.mem_write(arg(2), bytes(Car.mem[a:a + size])); w32(arg(4), size); r = 1
    elif n == "WriteProcessMemory":
        a, size = arg(1), arg(3); assert files[arg(0)] == "DiPO.exe"
        if a >= Dim.LIB:
            assert Dim.may_write(a, size), "it writes to %x, %d bytes" % (a, size)
            uc.mem_write(a, bytes(uc.mem_read(arg(2), size))); w32(arg(4), size); uc.reg_write(R[0], 1); return
        assert not OLD or a != Car.INPUT + 0x40, "nobody has read what that place is on a 3.0"
        assert a >= Car.CLIENT or (a, size) in ((Car.STATUS, 4), (Car.ASK_KIND, 4), (Car.ASK, 1), (Car.ASK_NOT, 1)) or OLD and (a, size) in ((Car.KEY, 4), (Car.SESSION, 4)), "it writes to %x, %d bytes" % (a, size)
        assert not any(at <= a < at + 0x400 for at in (Car.STOP, Car.START)), "it writes into the library's code: %x" % a
        if Car.crossing and a == Car.INPUT + 0x38 and Car.get(Car.STATUS) == 1: Car.crossing = 0; w32(Car.QUEUE + 20, 0, 2); Car.said(2)      # the menu says "media" right after the app has looked
        if a == Car.STATUS and Car.between and u32(arg(2)) != 3: Car.between.pop()()
        if Car.lives and Car.writable: Car.mem[a:a + size] = uc.mem_read(arg(2), size); Car.written.append((a, size)); w32(arg(4), size); r = 1
        if Car.camera_at and Car.camera_at == {(Car.STATUS, 3): "poked", (Car.ASK, 1): "asked"}.get((a, Car.mem[a])): Car.camera_at = None; Car.event(lambda: Car.said(0))
        if Car.crossed and a == Car.KEY and Car.get(a) != Car.BUTTON:       # the menu says something right now: it does not ask for the lock
            Car.crossed = False; w32(Car.QUEUE + 20, 0, Car.get(Car.STATUS)); w32(Car.QUEUE + 8, 8, 0, 1); Car.woken = Car.signalled = True
            soon_done.append((now + 40, lambda: (w32(Car.QUEUE + 16, 0), setattr(Car, "signalled", True), setattr(Car, "woken", True))))      # it has its answer
    elif n == "?NotifyTouchEvent@IPI_DiPO@@SA?AW4IPI_RESULT@@EPAKK@Z":
        assert Car.interface, "IPILib without its object: the program would end here"
        Car.name_finger(arg(0), u32(arg(1)), arg(2))
    # the driver display and what the map needs
    elif n in Dim.CALLS:
        r = Dim.CALLS[n]()
        if r is None: return
    # the decoder
    elif n == "OMX_FreeHandle": dec = Decoder; assert dec.comp == arg(0); assert not any(dec.buffers.values()); dec.freed += 1; dec.use = ""
    elif n == "OMX_GetHandle":
        assert cstr(arg(1)) == "OMX.RENESAS.VIDEO.DECODER.H264"
        dec = Decoder; assert not dec.use; dec.use = "used"; dec.ready = now + dec.first
        c = dec.comp = alloc(0x80); dec.cb = arg(3); dec.state = 1; dec.sorts = 1; dec.kept = None; dec.inputs = []; dec.free_out = []; dec.buffers = {0: [], 1: []}
        dec.ports = {0: [0x60, 0, 0, 0, 4, 2, 0x80000] + [0] * 17, 1: [0x60, 0, 1, 1, 6, 4, 1 << 20] + [0] * 17}
        for off, f in ((0x14, "omx.command"), (0x18, "omx.get"), (0x1C, "omx.set"), (0x38, "omx.allocate"), (0x3C, "omx.free"), (0x40, "omx.empty"), (0x44, "omx.fill")): w32(c + off, stub(f))
        w32(arg(0), c)
    elif n == "omx.command": omx_state(dec, arg(2)) if arg(2) != 2 or dec.state == 3 else setattr(dec, "want_idle", True)
    elif n in ("omx.get", "omx.set"):
        what, a = arg(1), arg(2)
        if what == 0x01000004: w32(a + 8, 2, 0)
        elif what == 0x02000001:
            p = dec.ports[u32(a + 8)]
            if n == "omx.get": w32(a, *p)
            else:
                if u32(a + 8) == 1 and u32(a + 16) > 6 and STORY in ("share", "shareknown", "directfew"): r = 0x80001005
                else: p[:] = struct.unpack("<24I", uc.mem_read(a, 96))
                if p[2]: p[6] = p[14] * p[15] * 3 // 2
        elif what == 0x7F004000:
            assert u32(a) == 0x10 and u32(a + 8) == 1 and dec.state == 1
            if STORY == "sorting": r = 0x80001019
            elif n == "omx.get": w32(a + 12, 1)
            else: dec.sorts = u32(a + 12)
    elif n == "omx.allocate":
        b = alloc(0x4C); w32(b, 0x4C, 0, alloc(arg(4)), arg(4)); w32(arg(1), b); dec.buffers[arg(2)].append(b)
        if sum(len(x) for x in dec.buffers.values()) == dec.ports[0][4] + dec.ports[1][4]: omx_state(dec, 2)
    elif n == "omx.free": assert dec.state == 1; b = arg(2); assert u32(b + 8) not in Share.images.values(), "a buffer goes while the graphics have it"; dec.buffers[arg(1)].remove(b); Held.gone |= u32(b + 8) <= Held.at < u32(b + 8) + sizes[u32(b + 8)]; [spare.setdefault(sizes.pop(x), []).append(x) for x in (u32(b + 8), b)]
    elif n == "omx.fill":
        assert arg(1) not in dec.free_out; dec.free_out.append(arg(1))
        if u32(arg(1) + 8) in Share.seen[-2:]: Share.failed.append(u32(arg(1) + 8))
    elif n == "omx.empty": b = arg(1); assert dec.state == 3; dec.inputs.append((bytes(uc.mem_read(u32(b + 8), u32(b + 0x10))), b)); assert u32(b + 0x40) == 0x10
    # Qt
    elif n == "?fromWCharArray@QString@@SA?AV1@PBGH@Z": t = wstr(arg(1), arg(2)); a = alloc(2 * len(t) + 2); wput(a, t); w32(arg(0), a); r = arg(0)
    elif n.startswith("?utf16@"): r = u32(arg(0))
    elif n.startswith("?fromLocalFile"): w32(arg(0), u32(arg(1))); r = arg(0)
    elif n.startswith("?setSource"):
        props["source"] = wstr(u32(arg(1)))
        if STORY.startswith("slowpage"): return pause("setSource", now + 16500)
    elif n == "??0QVariant@@QAA@H@Z": w32(arg(0), arg(1)); r = arg(0)
    elif n == "??0QVariant@@QAA@ABVQString@@@Z": w32(arg(0), u32(arg(1))); r = arg(0)
    # the unit's network framework
    elif n.startswith("?GetInstance@QVICIF"): r = 0x7000F100
    elif n.startswith("?setProperty"): props[cstr(arg(1))] = wstr(u32(arg(2))) if cstr(arg(1)) == "device" else i32(arg(2)); r = int(b"property int " + cstr(arg(1)).encode() + b":" in QML)
    elif n.startswith("?rootObject"): r = 0x7000F000
    elif n.startswith("?connect@"): links[cstr(arg(2))[1:]] = (arg(3), cstr(arg(4))[1:], arg(5)); w32(arg(0), 1); r = arg(0)
    elif n.startswith("?startTimer"): timers[len(timers) + 1] = [arg(1), now + arg(1), arg(0)]; r = len(timers)
    elif n.startswith("?killTimer"): timers[arg(1)][1] = NEVER
    elif n.startswith("?timerId"): r = u32(arg(0))
    elif n.startswith("?update@"): updates += 1; work["redraws"] += 1
    elif n.startswith("?activate@"): assert links["came()"][2] == 2, "not queued: it would run on the decoder's thread"; came += 1
    elif n.startswith("?exec@"): return pause("exec", NEVER)
    elif n == "?getWidgetAttribute@QIVIBuiltInSystemUI@@QBA?AUSystemUI_LayoutInfo@@XZ": w32(arg(1), *layout); r = arg(1)
    elif n.startswith("?requestGetStartUp"): w32(arg(1), 0, 0, 0, 0); r = arg(1)
    elif n.startswith("?registerApp"): tiles.append(wstr(u32(arg(1))))
    elif n.startswith("??0"): r = arg(0)
    # OpenGL ES, and memory shared with it
    elif n == "eglCreateImageKHR": r = Share.image()
    elif n == "eglDestroyImageKHR": gone = Share.images.pop(arg(1)); r = 1; Share.seen[-2:] = [0 if x == gone and gone < Share.AT else x for x in Share.seen[-2:]]      # let go: another decoder may have that memory next
    elif n == "glEGLImageTargetTexture2DOES": Share.textures[drawn["bound"]] = Share.images[arg(1)]
    elif n == "glShaderSource": t = cstr(u32(arg(2))); Share.order = t[14:18] if t.startswith("#define BYTES ") else Share.order
    elif n == "glGetUniformLocation": r = {"part": 1, "size": 2, "rows": 3, "hole": 4, "y": 5, "c": 6}[cstr(arg(1))]
    elif n == "glGenFramebuffers": w32(arg(1), 9)
    elif n == "glBindFramebuffer": Share.frame = arg(1) if arg(1) == 9 else 0
    elif n == "glCheckFramebufferStatus": r = 0x8CD5
    elif n == "glReadPixels": assert Share.frame; uc.mem_write(u32(uc.reg_read(UC_ARM_REG_SP) + 8), Share.read(arg(2), arg(3)))
    elif n in ("glGetShaderiv", "glGetProgramiv"): w32(arg(2), 1)
    elif n == "glGetIntegerv": w32(arg(1), *((0, 0, 768, 1024) if arg(0) == 0x0BA2 else (4,) if arg(0) == 0x0CF5 else (7,)))
    elif n in ("glGetString", "eglQueryString"):       # a long list, as real ones are
        t = b" ".join(b"GL_TEST_extension_%d" % i for i in range(60)) + b"\0"; r = alloc(len(t)); uc.mem_write(r, t)
    elif n == "eglGetCurrentDisplay": r = 1
    elif n == "eglGetProcAddress": r = stub(cstr(arg(0))) if "Image" in cstr(arg(0)) else 0
    elif n == "glGetVertexAttribiv": w32(arg(2), 0)
    elif n in ("glCreateShader", "glCreateProgram"): r = 5
    elif n == "glGenTextures": drawn["textures"] = drawn.get("textures", 10) + 1; assert arg(0) == 1; w32(arg(1), drawn["textures"])
    elif n == "glBindTexture": drawn["bound"] = arg(1)
    elif n == "glFinish": drawn["finished"] = drawn.get("finished", 0) + 1
    elif n == "glTexImage2D": drawn[arg(6)] = (arg(3), arg(4), bytes(uc.mem_read(arg(8), 8)) if arg(8) else b"")
    elif n == "glTexSubImage2D":
        if STORY == "share": now += 4                    # as it is in a car
        drawn.setdefault("into", []).append(drawn["bound"]); arg(6) != 0x1908 and rows.append(bytes(uc.mem_read(arg(8) + 748 * 3, 748)))
    elif n.startswith("?setSamples@"): props["samples"] = arg(1)
    elif n == "glUniform3fv": drawn["hole"] = struct.unpack("<3f", uc.mem_read(arg(2), 12))
    elif n == "glUniform2fv":
        Share.uniform[arg(0)] = struct.unpack("<2f", uc.mem_read(arg(2), 8))
        if arg(0) == 1 and not Share.frame: drawn["part"] = Share.uniform[1]
    elif n == "glViewport": drawn["last"] = tuple(arg(i) for i in range(4))
    elif n == "glDrawArrays" and Share.frame: Share.last = drawn["bound"]
    elif n == "glDrawArrays":
        a = Share.textures.get(drawn["bound"])
        if a:
            if a not in Share.seen[-1:]: Share.seen.append(a); rows.append(bytes(uc.mem_read(a + 768 * 3, 748)))
        drawn["shared"] = bool(a); drawn["at"] = drawn["last"]; drawn["n"] = drawn.get("n", 0) + 1; drawn["when"] = now; out_at is not None and late.append(now - out_at); out_at = None
    uc.reg_write(R[0], int(r) & 0xFFFFFFFF)


# ---- the unit's CarPlay program DiPO.exe, the menu, the player, and an iPhone ----
def bits(*parts): return "".join(format(v, "0%db" % n) for v, n in parts)
def ue(v): return "0" * (len(bin(v + 1)) - 3) + bin(v + 1)[2:]


def settings(w, h):
    """H.264's settings (SPS, PPS) for this size, as an iPhone made them"""
    mw, mh = (w + 15) // 16, (h + 15) // 16
    b = bits((100, 8), (0, 8), (31, 8)) + ue(0) + ue(1) + ue(0) + ue(0) + "00" + ue(0) + ue(2) + ue(4) + "0" + ue(mw - 1) + ue(mh - 1) + "11" + "1" + ue(0) + ue((mw * 16 - w) // 2) + ue(0) + ue((mh * 16 - h) // 2) + "0" + "1"
    b += "0" * (-len(b) % 8)
    raw = bytes(int(b[i:i + 8], 2) for i in range(0, len(b), 8))
    return [b"\x27" + re.sub(b"\0\0(?=[\0-\3])", b"\0\0\3", raw), b"\x28\xee\x3c\x80"]


QML = open(os.path.join(PKG, "qml", "main.qml"), "rb").read()


class Car:
    SUM, PLACES = (0x08B3C81F if STORY == "older" else 0xD9E75D0D, [0xBBA60, 0xC9150, 0xC9154, 0xC915C, 0xC916C, 0xC9170, 0xC917D, 0xC9180, 0xC91B1]) if OLD else (0x0F5D5C05, [0xC2ACC, 0xD037C, 0xD0380, 0xD0388, 0xD0398, 0xD039C, 0xD03A9, 0xD03AC, 0xD03DD]) if NEW else (0x4971FD1F, [0xC2ADC, 0xD038C, 0xD0390, 0xD0398, 0xD03A8, 0xD03AC, 0xD03B9, 0xD03BC, 0xD03ED])
    STATUS, AT_CLIENT, SESSION, ASK_KIND, AT_SCREEN, AT_INPUT, ASK, ASK_NOT, STREAM = PLACES
    AT_TOLD, AT_SETTINGS, OTHER, RATE = (0x24, 0x34, 4, 60) if OLD else (0x2C, 0x3C, 6, 60)       # OTHER: "something else is on the screen", as the menu says it
    camera_at = None                                                # when the menu says that the camera is on: see camerafirst()
    never, relaxed, IN_LIBRARY, LIBRARY, LISTED_TOLD = False, 0, 0xB810C, 0x220000, 0x206000       # a 3.0: the phone may not take the screen; how often the car has allowed it, unasked by the menu; where its library lists what its iPhones were told
    LOW, HIGH, ID, RING = 0x10000, 0x300000, 0x102, 0x70800
    CLIENT, SCREEN, INPUT, THREAD, LIST, TOLD = 0x200000, 0x201000, 0x202000, 0x203000, 0x204000, 0x205000
    # a 3.0's DipoClient.dll, for rejoin(): where it is loaded, its stop and start, whose session runs. Only the stories of rejoin() have its code
    DLL = LIBRARY - 0x3B644
    KEY, BUTTON, STOP, START, BUSY, CALLS = 0xB8120, DLL + 0x3B480, DLL + 0x3E950, DLL + 0x40254, DLL + 0x5A0D4, 0x207000
    keys, lib, returns, by_itself, stop_ms, notes, at_start, deaf_to_start, crossed = [], [], True, False, 400, [], [], 0, False
    # seen in a car: a phone that had less than needs_ms between two sessions takes part in everything, and never sends a picture. once_more: see begins_again()
    needs_ms, ended, pauses, once_more = 3000, 0, [], []
    pended, wiped, crossing, pending = False, [], 0, False
    PHONE_SAYS, eager, took_at = 0xC9134, [], []                    # a 3.0's: the phone's last word of who has the screen, 1: it has it itself. eager: so many ms after each permission it takes the screen by itself; took_at: when it did, and who was noted as the owner
    UNIT, OURS = (748, 480, 134, 86, 8, 60), (748, 856, 134, 153, 8, RATE)
    mem, lives, written, says, asked_menu, asked_phone, fingers, sent, lost = bytearray(HIGH), True, [], [], [], [], [], [], 0
    whole = False                                                            # a whole picture is sent next
    copied = []                                                              # how much each read of it was
    writable, listed = STORY != "refused", 0 if OLD else 0xBF124      # listed: what leads into the library of a 3.2, at the same place in both of its builds
    signalled, woken, locked, waits, todo, busy, slow = False, False, False, False, [], 0, 0
    answers, plays, phone_sends, stream, size, touches = True, True, True, False, None, []
    interface, event_set, player, played = 0, False, "none", 0      # player: "waits" for the ring's event, "reads", "failed", "none"
    shared = {"UI_FUNCDB_SHAREDINFO_MEMORY": SHARED, "UI_FUNCDB_QUEUE_FUNCTION_07": SHARED + 0x8000, "DIPOQUEUEMEM": SHARED + 0x20000}
    LISTED, QUEUE, DATA = SHARED + 4, SHARED + 0x8000, SHARED + 0x20000

    def get(a): return struct.unpack_from("<I", Car.mem, a)[0]
    def put(a, *v): struct.pack_into("<%dI" % len(v), Car.mem, a, *v)

    def begin():
        c, total = Car, 0x811C9DC5
        c.put(0x1E100, *c.PLACES[:-1], 0 if STORY == "wrongplaces" else c.PLACES[-1])                 # its code is zeros here, the places that it uses, and a last word that makes the sum right
        if STORY == "other": c.put(0x1E100, *(a - 32 for a in c.PLACES)); c.put(0x1E200, 0xEB000001, 0xEBFF0000, 0xE3A00000); c.put(0x257D8, 0xBF120)      # all moved by the same; jumps within the code and out of it
        if STORY == "othernone": c.put(0x1E100, c.PLACES[0] - 4)
        for i in range(0x1A000 // 4 - 1): total = (total ^ c.get(0x1E000 + 4 * i)) * 0x01000193 & 0xFFFFFFFF
        c.put(0x38000 - 4, total ^ (c.SUM * pow(0x01000193, -1, 1 << 32) & 0xFFFFFFFF) if STORY not in ("other", "othernone") else 1)
        c.put(Car.STATUS, c.OTHER); c.put(Car.AT_CLIENT, c.CLIENT); c.put(Car.SESSION, 1); c.put(Car.AT_SCREEN, c.SCREEN, c.INPUT); c.mem[Car.ASK_NOT] = 1
        if OLD: c.put(c.IN_LIBRARY, c.LIBRARY); c.put(c.LIBRARY + 0x1E8E8, 0); c.put(c.KEY, c.BUTTON); c.put(0xC9280, c.CALLS); c.put(c.CALLS, c.CALLS + 0x100); c.put(c.CALLS + 0x220, 0x1000, 0x1000)
        c.put(c.LISTED_TOLD + 0x1C, 0)
        if c.listed and not c.get(c.listed): c.put(c.listed, c.LIBRARY + 0x730E8); c.put(c.LIBRARY + 0xA24FC, 0)
        c.put(c.CLIENT + c.AT_TOLD, 0); c.put(c.CLIENT + c.AT_SETTINGS, c.CLIENT + 0x100); c.put(c.CLIENT + 0x160, *c.UNIT); c.put(c.INPUT + 0xC, 10, 424, 748, 480)
        c.locked, c.waits, c.todo = False, False, []; c.hum()
        w32(c.LISTED + 0x80, 9)
        for i in range(9): wput(c.LISTED + 0x88 + 128 * i, "DIPO" if i == 7 else "PROGRAM%d" % i); wput(c.LISTED + 0x1488 + 128 * i, "EVHANDLER_EVNAME_%d" % i); w32(c.LISTED + 0x2888 + 4 * i, c.ID if i == 7 else 0x200 + i)
        w32(c.QUEUE, 0x10410, 0x10400, 12, 12, 0)                   # as the last call left it
        if OLD: w32(c.QUEUE + 20, 0, c.OTHER)                       # what was said last is what is noted
        w32(c.DATA, 0x11435612, 0x70700, 0x70700, 0, 2)             # so that the first pictures go over its end

    def has_code():
        """its stop and start are zeros here, and a last word that makes the sum right"""
        for at, n, target in ((Car.STOP, 0x32C, 0xE0D2F859), (Car.START, 0x2EC, 0x72482408)):
            total = 0x811C9DC5
            for i in range(n // 4 - 1): total = total * 0x01000193 & 0xFFFFFFFF
            Car.put(at + n - 4, total ^ (target * pow(0x01000193, -1, 1 << 32) & 0xFFFFFFFF))

    def session(state, busy): Car.put(Car.CLIENT + 0x5C, state); Car.put(Car.BUSY, busy)

    def lib_stop():
        """_Stop of DipoClient.dll: at once in state 3; when the phone has let go, DiPO.exe is told (4: disconnectSession), then the session's thread ends"""
        c = Car
        if c.get(c.CLIENT + 0x5C) == 3 or not c.get(c.BUSY): return
        c.put(c.CLIENT + 0x5C, 3)

        def told_4():
            if c.get(c.SESSION) != 1: c.put(c.SESSION, 2)
            c.put(c.SCREEN + 0x1C, 0); c.stop()

        def thread_ends():
            c.session(0, 0); c.ended = now
            if c.by_itself: c.lib_start()
        soon_done.append((now + c.stop_ms, told_4)); soon_done.append((now + c.stop_ms + 60, thread_ends))

    def lib_start():
        """_Start: only if none runs. The phone finds the car again, and DiPO.exe accepts it only in state 2 (completeCarPlayAuth)"""
        c = Car
        assert c.get(c.CLIENT + 0x5C) != 3, "a start in a stop: DiPO.exe's thread waits for up to ten seconds"
        if c.get(c.CLIENT + 0x5C) or c.get(c.BUSY): return
        c.pauses.append(now - c.ended); c.phone_sends = c.by_itself or c.pauses[-1] >= c.needs_ms
        c.at_start.append(c.get(c.TOLD + 0x1C)); c.put(c.CLIENT + 0x5C, 1); soon_done.append((now + 80, lambda: c.session(2, c.CLIENT)))

        def accepted():
            c.notes.append(c.get(c.SESSION))
            if c.returns and c.get(c.SESSION) == 2: c.tell(); c.put(c.SESSION, 3); soon_done.append((now + 900, lambda: c.phone() and c.put(c.SESSION, 4))); soon_done.append((now + 900 + c.word_after, c.first_word)); drops()
        def drops():
            if not c.once_more: return
            after, away = c.once_more.pop(0)
            def drop():
                if not c.phone(): return
                if not away: c.tell(); drops(); return                                                               # only told anew, "never" among it: seen between two words of the app
                c.put(c.SESSION, 2); c.put(c.SCREEN + 0x1C, 0); c.stop(); soon_done.append((now + away, again))
            def again(): c.tell(); c.put(c.SESSION, 4); soon_done.append((now + c.word_after, c.first_word)); drops()
            soon_done.append((now + after, drop))
        def too_late(): c.returns or c.put(c.SESSION, 5)                                                     # _ConnectTimerProc: the iPhone has ten seconds
        soon_done.append((now + 1500, accepted)); soon_done.append((now + 10000, too_late))

    def key(kind, press):
        """notifyKeyEvent: taken only while an iPhone is there, and handed to the library through the pointer"""
        c = Car
        if not c.phone(): return
        to = c.get(c.KEY); c.keys.append((kind, press, to))
        assert to in (c.BUTTON, c.STOP, c.START), "DiPO.exe jumps to %x" % to
        if to == c.START and c.deaf_to_start: c.deaf_to_start -= 1; return                                   # it came to the key too late: the pointer leads to the keys again
        if to != c.BUTTON: c.lib.append("stop" if to == c.STOP else "start"); (c.lib_stop if to == c.STOP else c.lib_start)()

    def connect():
        """the first iPhone is told what the settings say; that is noted down (_SetupAirPlay), and all that follow are told what is noted"""
        c = Car
        c.is_adapter = False; c.tell(); c.session(2, c.CLIENT); c.put(Car.SESSION, 2)
        soon_done.append((now + 300, lambda: c.put(Car.SESSION, 4))); soon_done.append((now + 300 + c.word_after, c.first_word))
    def tell():
        c = Car
        at = c.LIBRARY + 0x1E8E8 if OLD else c.LIBRARY + 0xA24FC if c.listed and c.get(c.listed) == c.LIBRARY + 0x730E8 else 0
        n = at and c.get(at) and c.get(c.LISTED_TOLD + 0x1C)                       # the library adds one for each connection, and uses the first
        if at or not c.get(c.CLIENT + c.AT_TOLD):
            to = c.TOLD + 0x100 * n
            w, h, wm, hm, _, rate = struct.unpack_from("<6I", c.mem, c.CLIENT + 0x160); c.put(to + 0xC, 8, rate, 0, w, h, wm, hm); c.put(c.CLIENT + c.AT_TOLD, to)
            if at: c.put(at, c.LISTED_TOLD); c.put(c.LISTED_TOLD, 0x156); c.put(c.LISTED_TOLD + 0x1C, n + 1, c.LISTED_TOLD + 0x100); c.put(c.LISTED_TOLD + 0x100 + 4 * n, to)
        if OLD: c.never = True; c.put(c.SCREEN + 8, 1, 500, 1000, 500, 0)      # getInitialModeParam: the car has the screen, and the phone may never take it
        c.size = struct.unpack_from("<2I", c.mem, c.TOLD + 0x18)
    word_after = 60
    is_adapter, insists = False, None                                         # insists: an adapter takes the screen again by itself, so long after the car has taken it with the word "other": 0.52 and 0.55 s in the log of a car
    def unasked(first=None, after=120, lasts=200):
        """an adapter for CarPlay without a cable in the iPhone's place, with the times from the logs of a car: it is connecting (2) for 0.9 to 2.8 s and then (3) for 40 to 284 ms, or that is not seen at all, and takes the
        screen by itself 0.12 to 0.6 s after it has connected. first: so long after that it says, as an iPhone does, that the car has it. lasts: how long it is in state 3"""
        c = Car
        c.is_adapter = True; c.tell(); c.session(2, c.CLIENT); c.put(c.SESSION, 2)
        if lasts: soon_done.append((now + 1800, lambda: c.put(c.SESSION, 3)))
        soon_done.append((now + 1800 + lasts, lambda: c.put(c.SESSION, 4)))
        if first is not None: soon_done.append((now + 1800 + lasts + first, c.first_word))
        soon_done.append((now + 1800 + lasts + after, lambda: (c.put(c.INPUT + 0x40, 1), c.phone_takes())))


    def first_word():
        """notifyModesChanged: the iPhone tells who has the screen, the car. What is noted otherwise is taken back"""
        c = Car
        if not c.phone(): return
        c.put(c.INPUT + 0x40, 1)
        if OLD: c.put(c.PHONE_SAYS, 2)
        if c.get(c.SCREEN + 0x1C) in (3, 4): c.put(c.SCREEN + 0x1C, 0)
    def unplug(): Car.session(0, 0); OLD and Car.put(Car.CLIENT + Car.AT_TOLD, 0); Car.put(Car.SESSION, 1); Car.put(Car.SCREEN + 0x1C, 0); Car.stop()
    def phone(): return Car.get(Car.SESSION) in (3, 4)
    def knows(): return Car.get(Car.STATUS) == 0 or Car.get(Car.STATUS) == 3 and Car.get(Car.SCREEN + 0x1C) == 1      # a 3.0's DiPO.exe, of the camera: its word, or the app's note while the screen is lent

    def round():
        """DiPO.exe's one thread for calls and events (UI_FunctionDBServer::DoAction, NEventHandler::EventWaitLoop). After a call it waits for the
        caller's second signal, without a limit, and does nothing else"""
        c, q = Car, Car.QUEUE
        if now < c.busy or c.locked or not c.answers: return
        if c.waits:
            if not c.signalled: return
            c.signalled = c.waits = False; c.woken = True
        if not c.woken: return
        if u32(q + 16):
            if OLD and u32(q + 16) == 1 and (u32(q + 8), u32(q + 12), u32(q + 20)) == (12, 0, 2):
                kind, let_go = u32(q + 24), u32(q + 28)
                assert (kind, let_go) == (2, 2), "a key that means something to the phone: %s" % ((kind, let_go),)
                c.todo.append(lambda: c.key(kind, let_go)); w32(q + 8, 0, 0); w32(q + 16, 4); c.locked = True; soon_done.append((now + 2, c.answered)); return
            assert u32(q + 16) == 1 and (u32(q + 8), u32(q + 12), u32(q + 20)) == (8, 0, 0), "another function: %s" % [u32(q + 4 * i) for i in range(7)]
            v = u32(q + 24); slow, c.slow = c.slow, 0
            if c.never and v == c.OTHER: c.relaxed += 1
            else: c.says.append(v)
            if c.camera_at == v: c.camera_at = None; c.todo.append(lambda: c.said(0))
            c.todo += [lambda: setattr(c, "busy", now + slow), lambda: c.said(v)]; w32(q + 8, 0, 0); w32(q + 16, 4)
            c.locked = True; soon_done.append((now + 2, c.answered)); return
        c.woken = False
        while c.todo and now >= c.busy: c.todo.pop(0)()
        c.woken = bool(c.todo)

    def hum(): Car.woken = True; soon_done.append((now + 700, Car.hum))      # there is always something else for it
    def answered(): Car.signalled = Car.locked = False; Car.waits = True
    def event(what): Car.todo.append(what); Car.woken = True
    def menu(v): Car.waits = False; w32(Car.QUEUE + 20, 0, v); Car.event(lambda: Car.said(v))      # the menu's own call, with both signals

    def said(v):
        """notifyApplicationScreenStatus"""
        c, before = Car, Car.get(Car.STATUS)
        if OLD and v > 4: return                                    # "invalid number": it drops it
        if v != before:
            owner, popup = c.get(c.SCREEN + 0x1C), c.get(c.SCREEN + 0x58) == 3 and v == 5
            if popup: pass
            elif OLD and v in (0, 1, 2, 4):                         # FUN_000300b8, with the numbers that D9E75D0D has for each
                lent, what = v < 2, c.get(c.SCREEN + 8)
                if owner == 2 or owner != 3 and owner == int(not lent) and what == 3: c.never = True; c.put(c.SCREEN + 8, 3, 500, 0, 0, 1000 if lent else 500); c.car_takes(int(lent))
                elif owner == 3 or owner == int(not lent) and what == 1: c.never = lent; c.put(c.SCREEN + 8, 1, 500, *((1000, 1000, 0) if lent else (500, 100, 0))); c.car_takes(int(lent))      # not lent: the phone may take it if the user wants it
            elif v in (2, 6):
                c.car_takes(0)
                if v == 6 and c.is_adapter and c.insists is not None: taken = c.taken; soon_done.append((now + c.insists, lambda: taken == c.taken and c.event(c.phone_takes)))
            elif v in (4, 5): c.car_takes(1)
            elif v in (0, 1): c.car_takes(2)
            elif v == 3 and owner in (1, 2) and not OLD: c.put(c.SCREEN + 0x1C, 0); c.phone_takes()      # lent before: given back. The phone answers at once here, so that nobody can be quicker
            elif v == 3 and owner != 3:
                c.mem[Car.ASK] = 1
                if OLD:                                             # it gives the screen up. The phone answers twice: that the car has it, which undoes a note that it is the phone's, and then that it has it itself
                    c.never = False; c.put(c.SCREEN + 8, 2, 0, 0, 0, 0)
                    if owner == 1: c.put(c.SCREEN + 0x1C, 0); soon_done.append((now + 45, lambda: c.get(c.SCREEN + 0x1C) in (2, 3) and c.put(c.SCREEN + 0x1C, 0)))
            if not popup: c.put(c.SCREEN + 0x58, v)
            c.put(Car.STATUS, v)
        if not c.phone(): return
        c.put(c.INPUT + 0x38, int(v == 3))
        if v == 3 and not c.get(c.INPUT + 8): c.put(c.INPUT + 8, c.THREAD); c.mem[c.THREAD + 0xF0:c.THREAD + 0x100] = c.mem[c.INPUT + 0xC:c.INPUT + 0x1C]; c.put(c.THREAD + 0x108, c.LIST, c.LIST, c.LIST + 2000)
        if c.mem[Car.ASK]:
            c.mem[Car.ASK] = 0
            if not c.mem[Car.ASK_NOT] and c.get(Car.ASK_KIND) == 0: c.asked_phone.append(now); taken = c.taken; c.once_more_after is None or soon_done.append((now + c.once_more_after, c.first_word)); soon_done.append((now + 300, lambda: taken == c.taken and c.event(c.phone_takes)))      # unless the car has taken the screen since
        if v != 3 or not c.mem[Car.STREAM]: c.mem[Car.ASK_NOT] = 0

    once_more_after = None                                                    # an iPhone's word that the car has the screen comes once more, so long after it was asked: seen once in a car, within 44 ms
    fails_later = False                                  # the unit's player also fails with a large picture in the middle of a stream, not only with a first one. NOT seen in a car; it is what the closing of this app has to be safe against
    sent_at = 0                                                               # when the last picture was put into the ring
    burst = 0                                                                 # so many pictures come, all of them whole, and then nothing more: see by_adapter()
    kept, heavy = 0, 1                                                        # an adapter has kept so many pictures, and sends them at once as its stream begins; how much larger than usual they are
    taken, between = 0, []                                                    # between: what the car does just before the app writes its word back
    def car_takes(owner):
        if OLD and not owner and Car.get(Car.SCREEN + 0x1C) in (2, 3) and Car.eager: soon_done.append((now + Car.eager.pop(0), lambda: Car.event(Car.phone_took)))
        if OLD: Car.put(Car.PHONE_SAYS, 2)
        Car.taken += 1; Car.put(Car.SCREEN + 0x1C, owner); Car.stop()

    def phone_took():
        """seen in a car by mazzarin: it may take the screen, and does so by itself. DiPO.exe passes over that while the screen is noted as lent, but the phone sends its picture"""
        c = Car
        if not c.phone() or c.never: return
        c.took_at.append((now, c.get(c.SCREEN + 0x1C))); c.phone_takes(True)      # asked_menu then tells that the car's own page would come

    def phone_takes(by_itself=False):
        """notifyModesChanged: the phone has the screen"""
        c = Car
        if not c.phone(): return
        if c.never:                                                 # seen in a car: the phone says that the car has it
            if c.get(c.SCREEN + 0x1C) in (2, 3): c.put(c.SCREEN + 0x1C, 0); c.put(c.SCREEN + 8, 3, 500, 0, 0, 500)
            return
        if OLD and not by_itself and c.get(c.SCREEN + 0x1C) == 1 and c.get(c.STATUS) != c.OTHER: return      # lent: that is only noted down in the log. If the menu has not said so it is the app's note, and the phone knows nothing of it
        if OLD: c.put(c.PHONE_SAYS, 1)
        if c.get(c.SCREEN + 0x1C) in ((0,) if OLD else (0, 1)): c.asked_menu.append(True); c.put(c.SCREEN + 0x1C, 3)      # the menu would switch to the unit's own CarPlay view
        if not c.phone_sends or c.stream: return
        c.stream, c.mem[Car.STREAM], c.player = True, 1, "waits"
        assert not u32(c.DATA + 20), "the player would end at once: the last one's stop is still set"
        sent = [0]

        def picture():
            if not c.stream: return
            n = sent[0]; sent[0] += 1
            if c.burst and n >= c.burst: return
            whole = not n or c.whole or c.burst; c.whole = False
            units = (settings(*c.size) if whole else []) + [(b"\x25" if whole else b"\x21") + bytes([1 + (len(c.sent) * 7 + i) % 255 for i in range(200)]) * ((n % 7 * 9 + 1 if n else 150) * c.heavy) + b"\7" * (n % 4)]
            wait = c.write(struct.pack("<Q", 0), b"".join(struct.pack(">I", len(u)) + u for u in units))      # each with its length in front
            if not wait: c.sent_at = now; c.sent.append(b"".join(b"\0\0\0\1" + u for u in units))
            soon_done.append((now + (wait or (2 if c.burst else 1.8 if n < c.kept else 1000 / (c.get(c.TOLD + 0x10) or 60))), picture))
        soon_done.append((now + 200, picture))

    def stop():
        c = Car
        if c.stream and c.player == "waits": w32(c.DATA + 20, 1); c.signal(); soon_done.append((now + 40, c.stopped))
        c.stream = False; c.mem[Car.STREAM] = 0
    def stopped(): assert Car.player == "none" and not u32(Car.DATA + 20), "the player waits for its end for ever"

    def signal():
        """the ring's event: one of those who wait is woken, the most urgent one, and that is not the player"""
        mine = [t for t in threads if t.waits_for == "event DIPOQUEUEEVENT" and t.on]
        if mine: next(events.__setitem__(e, True) for e, f in files.items() if f == "event DIPOQUEUEEVENT")
        elif Car.player == "waits": Car.player = "reads"; soon_done.append((now + 1, Car.play))
        else: Car.event_set = True

    def play():
        """as DipoSourceFilter.dll reads the ring, and the unit's decoder what it gets"""
        c, h = Car, Car.DATA
        assert not [x for x in held if "DIPOQUEUE" in x]
        if not u32(h + 12):
            if u32(h + 20): w32(h + 20, 0); c.player = "none"; return
            c.player = "waits"
            if c.event_set: c.event_set = False; c.signal()
            return
        if not c.plays: return
        got, two = u32(h + 8), []
        for _ in range(2):
            got %= c.RING; n = u32(h + 24 + got); got += 4
            two.append(bytes(uc.mem_read(h + 24 + (got + i) % c.RING, 1)[0] for i in range(min(n, 40)))); got += n + 3 & ~3
            if got > c.RING: got -= c.RING
            w32(h + 12, u32(h + 12) - 4 - (n + 3 & ~3))
        assert len(two[0]) == 8 and len(two[1]) > 8, "half a pair for the player: %s" % two
        w32(h + 8, got); c.played += 1
        if two[1][4] == 0x27 and two[1][4:4 + len(settings(748, 480)[0])] != settings(748, 480)[0] or c.fails_later and c.stream and c.size[1] > 480: c.player = "failed"; return
        c.play()

    def write(*records):
        """as DipoClient.dll writes the ring"""
        c, h = Car, Car.DATA
        need = sum(4 + (len(r) + 3 & ~3) for r in records)
        assert not [x for x in held if "DIPOQUEUE" in x]
        if c.RING - u32(h + 12) < need: c.lost += 1; return 500
        for r in records:
            at = u32(h + 4)
            if at == c.RING: at = 0
            w32(h + 24 + at, len(r)); at += 4; w32(h + 4, at)
            pad, part = -len(r) % 4, c.RING - at
            w32(h + 12, u32(h + 12) + 4 + len(r) + pad)
            uc.mem_write(h + 24 + at, r[:part]); uc.mem_write(h + 24, r[part:])
            w32(h + 4, at + len(r) + pad if len(r) <= part else len(r) + pad - part)
        c.signal()
        return 0

    def passed(down, x, y):
        """to the library, which has it sent on a thread of its own"""
        Car.touches.append((down, x, y))
        if Dim.listens: soon_done.append((now + 0.2, lambda: Dim.finger(down, x, y)))

    def touch(finger, *points):
        """a finger as the touch thread sees it: ten milliseconds from point to point, the last one lets go"""
        c, t = Car, Car.THREAD

        def one(x, y, down):
            ax, ay, w, h = struct.unpack_from("<4I", c.mem, t + 0xF0)
            if not (ax <= x <= ax + w and ay <= y <= ay + h): x, y, down = ax, ay, 0
            if c.get(t + 0x100) == finger:
                c.passed(down, x - ax, y - ay)
                if not down: c.put(t + 0x100, 0)
            else: end = c.get(t + 0x10C); c.put(end, finger, int(now) & 0xFFFF, down, x, y); c.put(t + 0x10C, end + 20)
            first, end = c.get(t + 0x108), c.get(t + 0x10C)
            if end - first > 1200: c.mem[first:end - 20] = c.mem[first + 20:end]; c.put(t + 0x10C, end - 20)      # it keeps the last 60
        for i, (x, y) in enumerate(points): soon_done.append((now + 10 * i, lambda x=x, y=y, d=int(i < len(points) - 1): one(x, y, d)))

    def name_finger(n, finger, since):
        c, t = Car, Car.THREAD
        assert n == 1 and c.get(c.INPUT + 0x38), "touches are not wanted"
        c.fingers.append(finger); ax, ay = struct.unpack_from("<2I", c.mem, c.INPUT + 0xC)
        if not c.get(t + 0x100): c.put(t + 0x100, finger)
        for at in range(c.get(t + 0x108), c.get(t + 0x10C), 20):
            f, when, down, x, y = struct.unpack_from("<5I", c.mem, at)
            if f == finger and when >= since:
                c.passed(down, x - ax, y - ay)
                if not down: c.put(t + 0x100, 0)
        c.put(t + 0x10C, c.get(t + 0x108))


class Dim:
    """DipoClient.dll as inside.c uses it, the iPhone's second stream, and the unit's display chip"""
    LIB, ROOM, END = 0x300000, 0x400000, 0x800000
    SERVER, SESSION, TOUCH, CONN = LIB + 0xA9000, LIB + 0xAA000, LIB + 0xAB000, LIB + 0xAB800
    OWN = bytes(range(1, 73))                                                    # the library's description of its touch screen: what it says does not matter here
    WORD = {0x7E460: "displays", 0x7E14C: "type", 0x7E39C: "uuid", 0x82050: "maxFPS", 0x82038: "widthPhysical", 0x82020: "heightPhysical", 0x8200C: "widthPixels", 0x81FF4: "heightPixels", 0x7EC34: "features",
            0x7E8F8: "streams", 0x7FC48: "streamConnectionID", 0x81A98: "dataPort", 0x7F5CC: "extendedFeatures", 0x811AC: "forceKeyFrame", 0x7F38C: "params", 0x80BFC: "url"}
    things, count, sent, commands, streams = {}, 0, [], [], []                # sent: what the stream has for its reader
    given, alive, waits, taken, room_at, closed, broken = 0, False, False, 0, ROOM, False, 0      # broken: the network's error, with which the stream breaks off
    DU, CAR, PIECE = 0xFEB00000, (0x80100000, 0x8022C000 if OLD else 0x80400000), 0x90000000
    SPARE = (0x81000000, 0x81300000)                                             # a 3.0's: a layer that is on no output, as large as the middle screen
    REG, reg, version = lambda layer, part: 0x197 + (layer - 1) * 22 + part, {}, True      # a 3.0's display is reached through its driver, which has a number for each register
    QUEUE, REQUESTS = LIB + 0xAE000, LIB + 0xAE100
    queued, in_queue, refs = [], False, 0                                         # a 3.0's: what waits in the library's queue; that one is at work
    led, watched, pieces, order = [], False, 0, 0

    def may_write(a, size): return a >= Dim.ROOM or (a, size) in ((Dim.SERVER + 0x1C, 4), (Dim.SERVER + 0x24, 4))
    def begin():
        d = Dim
        uc.mem_map(d.LIB, d.END - d.LIB); d.chip = device(d.DU, 0x70000, lambda a, v: d.watched and d.led.append((now, a, v))); uc.mem_map(0xE6150000, 0x1000); uc.mem_map(0x80000000, 0x2000000); uc.mem_map(d.PIECE, 0x1000000)
        source = open(os.path.join(ROOT, "core", "into.c")).read(); unit = "30" if OLD else "32"; code = re.search(r"CODE_%s\[\] = \{(.*?)\n\};" % unit, source, re.S).group(1)
        d.at = {k: eval(v.replace("/", "//")) for k, v in re.findall(r"\.(\w+) = ([\w +/]+)", source[source.index("{ CODE_%s, sizeof" % unit):].split("} },")[0])}
        places_, total = [(int(a, 16), int(n)) for a, n in re.findall(r"\{ (0x\w+), (\d+) \}", code)], 0x811C9DC5
        d.names = {v: {"made": "SESSION"}.get(k, k.upper()) for k, v in d.at.items() if v >= 0x1000 and k[:2] != "k_" and k not in ("client", "asked", "asks", "answers", "hid", "screen", "own", "dict_keys", "dict_values", "list_values", "setup_from", "setup_caller", "requests")}
        called = {"fps": "maxFPS", "wide": "widthPhysical", "high": "heightPhysical", "width": "widthPixels", "height": "heightPixels", "id": "streamConnectionID", "port": "dataPort", "force_key": "forceKeyFrame"}
        d.WORD = {**{v: called.get(k[2:], k[2:]) for k, v in d.at.items() if k[:2] == "k_"}, **({} if OLD else {0x7EC08: "model", 0x81F1C: "osBuildVersion", 0x7ECC8: "sourceVersion"}), d.at["hid"]: "hidDevices", d.at["screen"]: "hidDescriptor"}
        uc.mem_write(d.LIB + d.at["own"], d.OWN[:d.at["own_bytes"]])
        for a in d.names: w32(d.LIB + a, 0xE12FFF1E)                         # bx lr: the library is ARM code, not Thumb
        w32(d.LIB + d.at["setup_from"], 0xE51FF004, BACK | 1)                           # ldr pc, [pc, #-4]
        words = [a + 4 * k for a, n in places_ for k in range(n)]
        for a in words[:-1]: total = (total ^ u32(d.LIB + a)) * 0x01000193 & 0xFFFFFFFF
        want = int(re.search(r"SUM_%s (0x\w+)u" % unit, source).group(1), 16)
        w32(d.LIB + words[-1], total ^ (want * pow(0x01000193, -1, 1 << 32) & 0xFFFFFFFF) if STORY not in ("mapother", "pinchother") else 5)
        if not OLD and STORY != "mapunnamed":                                    # what a phone says of itself: a sum of its own
            named, total = [int(a, 16) + 4 * k for a, n in re.findall(r"\{ (0x\w+), (\d+) \}", re.search(r"NAMES_32\[\] = (.*)", source).group(1)) for k in range(int(n))], 0x811C9DC5
            for a in named[:-1]: total = (total ^ u32(d.LIB + a)) * 0x01000193 & 0xFFFFFFFF
            w32(d.LIB + named[-1], total ^ (int(re.search(r"NAMES_SUM_32 (0x\w+)u", source).group(1), 16) * pow(0x01000193, -1, 1 << 32) & 0xFFFFFFFF))
        uc.mem_map(Car.CLIENT, 0x8000)                                       # DiPO.exe's own memory, for the code that runs there: see enter()
        OLD or struct.pack_into("<I", Car.mem, 0xBF124, d.LIB + 0x730E8)
        uc.hook_add(UC_HOOK_CODE, d.library, begin=d.LIB, end=d.LIB + 0x7FFFF)
        r = d.DU; w32(r + 0x11020, 0x50001, 0x20); w32(r + 0x40, 0, 768, 0, 1024); w32(r + 0x30040, 0, 640, 0, 480); w32(r + 0x51020, 0)
        for n, w, h, a, b in ((1, 768, 1024, 0x80700000, 0x80A00000), (5, 768, 1024, 0x80700000, 0x80A00000), (2, 640, 480, *d.CAR)):
            w32(r + n * 0x100, 0, w); w32(r + n * 0x100 + 0x10, w, h); w32(r + n * 0x100 + 0x20, a, b); w32(r + n * 0x100 + 0x90, 1)
        for a in d.CAR: uc.mem_write(a, b"\x77" * (640 * 480 * 4))
        d.before = bytes(d.chip)
        d.watched = True
        if OLD:
            w32(d.LIB + d.at["requests"], d.REQUESTS); w32(d.REQUESTS + 4, d.QUEUE); w32(d.QUEUE + 4, 1)
            d.reg = {0x272: 1, 0x273: 0x41, 0x274: 0x2}
            for n, w, h, a, b in ((1, 768, 1024, 0x80700000, 0x80A00000), (2, 640, 480, *d.CAR), (4, 748, 856, 0x80400000, 0x80500000), (7, 768, 1024, *d.SPARE)):
                for part, v in enumerate((1, w, 0, w, h, 0, 0, a, b, 0, 0, 0)): d.reg[d.REG(n, part)] = v
            d.before = dict(d.reg)
            for a in d.SPARE: uc.mem_write(a, b"\x33" * 0x300000)
    def driver():
        """a 3.0's DTD1:, as GraphicsLib.dll there asks it"""
        d = Dim; what, at, n, out = arg(1), arg(2), arg(3), arg(4); assert files[arg(0)] == "DTD1:"
        if what == 0x12090003: assert wstr(at) == "11.37" and n == 12; return int(d.version)
        assert d.version, "another driver is asked for something"
        if what == 0x8000000C: assert n == 4; w32(out, d.reg.get(u32(at), 0)); w32(arg(6), 4); return 1
        assert what == 0x80000008 and u32(at) == 2 and n == 28 and arg(5) == 16, (hex(what), n)
        for i in range(2): k, v, bits = u32(at + 4 + 12 * i), u32(at + 8 + 12 * i), u32(at + 12 + 12 * i); assert bits == 0xFFFFFFFF; d.reg[k] = v; d.led.append((now, k - d.REG(2, 7), v))
        return 1
    def untouched():
        """the driver display is the car's own, and all that was borrowed is as it was"""
        d = Dim
        return d.reg == d.before and all(bytes(uc.mem_read(a, 0x300000)) == b"\x33" * 0x300000 for a in d.SPARE) if OLD else bytes(d.chip) == d.before
    def on_ours(): return Dim.shown() in ((Dim.SPARE + (Dim.PIECE, Dim.PIECE + 0x12D000)) if OLD else (Dim.PIECE, Dim.PIECE + 0x12C000))
    def lead_to(*at):
        if OLD: Dim.reg[Dim.REG(2, 7)], Dim.reg[Dim.REG(2, 8)] = at
        else: Dim.watched = False; w32(Dim.DU + 0x220, *at); Dim.watched = True      # the car's own, not the program's
    def server():
        """the library sets up a server for the next iPhone"""
        d = Dim; w32(d.LIB + d.at["client"], Car.CLIENT); Car.put(Car.CLIENT, d.SERVER); Car.put(Car.CLIENT + d.at["touch"], d.TOUCH); w32(d.SERVER + 0x1C, d.LIB + d.at["copy"], 0, d.LIB + d.at["made"])

    # the library's things: dictionaries, lists and words, counted as the library counts them
    class Data(bytes): h = 0                                                     # bytes, which stay the same thing in a dictionary
    def new(v):
        Dim.count += 1; h = 0x7A000000 + 16 * Dim.count; Dim.things[h] = [v, 1]
        if isinstance(v, Dim.Data): v.h = h
        return h
    def key(h): return Dim.WORD.get(h - Dim.LIB) or Dim.things[h][0]
    def value(h): return Dim.things[h][0] if h in Dim.things else Dim.WORD[h - Dim.LIB]
    def library(_uc, at, _size, _):
        d, n = Dim, Dim.names.get(at - Dim.LIB)
        if not n: return
        r, a, th = 0, [arg(i) for i in range(7)], Dim.things
        def error(p, e=0): w32(p, e)
        if n == "DICT_NEW": r = d.new({})
        elif n == "LIST_NEW": r = d.new([])
        elif n == "TEXT_NEW": assert a[2] == 0x08000100; r = d.new(cstr(a[1]))
        elif n == "RELEASE":
            th[a[0]][1] -= 1; assert th[a[0]][1] >= 0, "released once too often: %s" % th[a[0]]
        elif n == "DICT_SET": th[a[0]][0][d.key(a[1])] = d.value(a[2]); r = 0
        elif n == "DICT_SET_NUMBER": th[a[0]][0][d.key(a[1])] = a[2] | a[3] << 32
        elif n == "DICT_GET": v = th[a[0]][0].get(d.key(a[1])); r = 0 if v is None else v.h if isinstance(v, d.Data) else 1
        elif n == "DATA_NEW": r = d.new(d.Data(uc.mem_read(a[1], a[2])))
        elif n == "DATA_AT": uc.mem_write(d.LIB + 0xAC000, bytes(th[a[0]][0])); r = d.LIB + 0xAC000
        elif n == "DATA_BYTES": r = len(th[a[0]][0])
        elif n == "EVENT": assert a[:3] == [d.TOUCH, 2, 0] and a[5] == d.SESSION; d.reports.append(bytes(uc.mem_read(a[3], a[4])))
        elif n == "DICT_NUMBER": v = th[a[0]][0].get(d.key(a[1])); error(a[2], 0 if v is not None else 5); uc.reg_write(R[1], (v or 0) >> 32); r = (v or 0) & 0xFFFFFFFF
        elif n in ("DICT_TYPED", "LIST_TYPED"):
            v = th[a[0]][0].get(d.key(a[1])) if n[0] == "D" else th[a[0]][0][a[1]]
            error(a[3], 0 if v is not None else 5); r = d.new(v) if v is not None else 0
        elif n == "LIST_ADD": th[a[0]][0].append(d.value(a[1]))
        elif n == "LIST_COUNT": r = len(th[a[0]][0])
        elif n == "ADD_STREAM": th[a[0]][0].setdefault("streams", []).append(d.value(a[1]))
        elif n == "LISTEN": w32(a[4], 7011); w32(a[6], 0x5001); d.alive = d.closed = False
        elif n == "KEY_NEW": assert a[1:3] == [0x55667788, 0x11223344] and a[5] == 32; uc.mem_write(a[6], b"K" * 32)
        elif n == "KEY_OLD": uc.mem_write(a[4], b"K" * 16); uc.mem_write(a[5], b"I" * 16)
        elif n == "CHACHA_BEGIN": assert bytes(uc.mem_read(a[1], 32)) == b"K" * 32; d.nonce = struct.unpack("<Q", uc.mem_read(a[2], 8))[0]; assert d.nonce == d.taken, "picture %d opened with the number of %d" % (d.taken, d.nonce); d.taken += 1
        elif n == "CHACHA_ALSO": assert a[2] == 128
        elif n in ("CHACHA_RUN", "AES_RUN"): uc.mem_write(a[3], bytes(x ^ 0x5A for x in uc.mem_read(a[1], a[2]))); r = a[2] if n[0] == "C" else 0
        elif n == "CHACHA_END": error(a[3], 0 if bytes(uc.mem_read(a[2], 16)) == b"S" * 16 else 9)
        elif n == "NUMBER_NEW": assert a[1:4] == [0, 0, 0]; r = d.new(a[0])
        elif n == "ASYNC":
            assert a[0] == d.QUEUE and u32(d.QUEUE + 4) == 2, "a queue that is not kept"
            soon_done.append((now + d.lag, lambda fn=a[2], p=a[1]: d.from_queue(fn, p)))
        elif n == "LET_GO": assert a[0] == d.QUEUE; w32(d.QUEUE + 4, u32(d.QUEUE + 4) - 1)
        elif n == "SEND_COMMAND":
            if OLD: assert d.in_queue and d.is_there and a[0] == d.SESSION and a[2] >= d.ROOM, "sent from another thread, or after the session's end"
            d.commands.append(dict(th[a[1]][0])); d.asked(d.commands[-1])
        elif n in ("COPY", "SETUP", "SESSION", "OVER"): d.went_on.append((n, a[:3]))
        elif n == "TEXT_COPY":
            b = th[a[0]][0].encode() + b"\0"; assert a[3] == 0x08000100; r = int(len(b) <= a[2])
            if r: uc.mem_write(a[1], b)
        elif n in ("LIST_TYPE", "DICT_TYPE", "TEXT_TYPE", "AES_BEGIN", "AES_END"): pass
        else: raise AssertionError(n)
        uc.reg_write(R[0], r & 0xFFFFFFFF)
    lag, is_there = 0, False                             # how long something waits in the queue; the session is there
    def from_queue(fn, p):
        Dim.in_queue = True; Dim.enter(fn, (p,)); Dim.in_queue = False
    def over():
        """the library ends the session"""
        d = Dim; d.went_on.clear(); d.enter(u32(d.SESSION + d.at["s_over"]), (d.SESSION, 3)); assert d.went_on[0][0] == "OVER"; d.is_there = False
    says = {"sourceVersion": "1"}                          # what the phone says of itself as it connects
    reports, listens = [], False                              # what goes to the iPhone; the library has begun with its touch screen
    went_on, strayed, answers = [], [], "map"            # what an iPhone does when it is asked for a whole picture: "map", "middle", "nothing"
    def asked(c):
        """as iOS has it: the screen is read from params, and is the middle one without that"""
        if c["type"] != "forceKeyFrame" or Dim.answers == "nothing": return
        if c.get("params", {}).get("uuid") == Dim.told["displays"][-1]["uuid"] and Dim.answers == "map": Dim.given = 0      # the stream's first picture is a whole one
        else: Car.whole = True

    def enter(fn, args, stack=(), **regs):
        """the library calls one of its pointers. stack: { place from the stack's start: word }"""
        global current
        assert u32(fn), "nothing is there"
        uc.mem_write(Car.CLIENT, bytes(Car.mem[Car.CLIENT:Car.CLIENT + 0x8000])); own = u32(Car.AT_INPUT); w32(Car.AT_INPUT, Car.INPUT)      # the app itself is loaded at that last place: another program, but here there is one memory
        t = Thread(fn, args, "the library"); uc.context_restore(t.ctx)
        sp = uc.reg_read(UC_ARM_REG_SP) - 0x400
        for at, v in dict(stack).items(): w32(sp + at, v)
        uc.reg_write(UC_ARM_REG_SP, sp); uc.reg_write(UC_ARM_REG_LR, Dim.LIB + Dim.at["setup_from"])
        if "r9" in regs: uc.reg_write(UC_ARM_REG_R9, regs["r9"])
        uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR) & ~0x20); t.pc = fn; t.ctx = uc.context_save()      # ARM
        before = current
        watch = uc.hook_add(UC_HOOK_CODE, lambda _u, a, _s, _: Dim.strayed.append(hex(a)), begin=base, end=base + 0xFFFFF)      # the app's own code, which DiPO.exe does not have
        how = run(t)
        while how != "ended":
            since = now
            while not t.on(): assert how == "Wait" and now - since < 2000, "it waits in the library: " + how; advance(1)      # for our own thread, which ends meanwhile
            then, t.on, t.then = t.then, None, None; how = run(t, then())
        uc.hook_del(watch); w32(Car.AT_INPUT, own)
        current = before

    def info():
        """/info: gives what the iPhone is told"""
        d = Dim; answer = d.new({"displays": [{"uuid": "the middle screen"}]}); d.went_on.clear()
        at, asked = 4 * d.at["stack"], d.LIB + d.at["asked"]; d.enter(u32(d.SERVER + 0x1C), (1, asked, 3, 4), {at + 4: answer, at + 4 * d.at["from"]: d.LIB + d.at["asks"], **(d.whose(at) if OLD else {})})
        assert d.went_on == [("COPY", [1, asked, 3])], "the library's own does not go on as it was: %s" % d.went_on
        return d.things[answer][0]
    # two fingers: its touch screen
    def hello():
        """a session, and what the library does at its beginning"""
        d = Dim; d.went_on.clear(); d.enter(u32(d.SERVER + 0x24), (d.SERVER, d.SESSION, 3)); assert d.went_on == [("SESSION", [d.SERVER, d.SESSION, 3])], d.went_on
        w32(d.TOUCH + d.at["report"], d.LIB + d.at["event"]); w32(d.TOUCH + d.at["context"], d.SESSION); d.listens = True
    def whose(at, session=None):
        """what lies there of the session. Seen by running the library's own function (3.2): r8 is 0 by then, and only its caller, 77 + 9 words further, still has the connection in r7"""
        d = Dim; session = session or d.SESSION
        if not d.at.get("conn"): return {at + 16: session}
        w32(d.CONN + 8, session); return {at + 16: 0, at + 4 * d.at["conn"]: d.CONN, at + 4 * d.at["back"]: d.LIB + d.at["answers"]}
    def ask_info():
        """/info: gives the descriptions of its touch screen, and of a knob, that the iPhone hears"""
        d = Dim; own = d.Data(d.OWN[:d.at["own_bytes"]]); d.new(own); answer = d.new({"displays": [], "hidDevices": [{"hidDescriptor": d.knob()}, {"hidDescriptor": own}]}); d.went_on.clear()
        at = 4 * d.at["stack"]; d.enter(u32(d.SERVER + 0x1C), (1, d.LIB + d.at["asked"], 3, 4), {at + 4: answer, at + 4 * d.at["from"]: d.LIB + d.at["asks"], **d.whose(at)})
        assert d.went_on == [("COPY", [1, d.LIB + d.at["asked"], 3])], d.went_on
        knob, screen = [bytes(x["hidDescriptor"]) for x in d.things[answer][0]["hidDevices"]]; assert knob == b"a knob"; return screen
    def knob(): v = Dim.Data(b"a knob"); Dim.new(v); return v
    def finger(down, x, y):
        """dipo_ui_touch_event"""
        d = Dim; w, h = Car.get(Car.CLIENT + 0x160), Car.get(Car.CLIENT + 0x164); at = d.LIB + 0xAD000
        uc.mem_write(at, struct.pack("<B2H", down, x * 32767 // w, y * 32767 // h)); d.enter(u32(d.TOUCH + d.at["report"]), (d.TOUCH, 2, 0, at), {0: 5, 4: d.SESSION})
    def heard():
        """the reports, as the iPhone reads them: for each finger whether it is down, and where in the picture"""
        w, h = Car.OURS[:2]; out = []
        for b in Dim.reports:
            if len(b) == 5: d, x, y = struct.unpack("<B2H", b); out.append([(d, round(x * w / 32767), round(y * h / 32767))]); continue
            f = [struct.unpack_from("<2B2H", b, 6 * i) for i in range(2)]; assert len(b) == 12 and [k[0] for k in f] == [0, 1], b
            out.append([(d, round(x * w / 32767), round(y * h / 32767)) for _, d, x, y in f])
        return out
    def setup(request):
        d = Dim; answer = d.new({}); q = d.new(request); d.went_on.clear()
        at = 4 * d.at["setup_stack"]; d.enter(u32(d.SESSION + d.at["s_setup"]), (d.SESSION, 2, 3), {at + 4 * d.at["setup_back"]: d.LIB + d.at["setup_caller"], at + 36 + 16: answer, **({0x38: q} if OLD else {})}, r9=0 if OLD else q)
        assert d.went_on == [("SETUP", [d.SESSION, 2, 3])], d.went_on
        return d.things[answer][0]
    def session(paired):
        d = Dim; w32(d.SESSION + d.at["s_setup"], d.LIB + d.at["setup"]); d.went_on.clear(); d.is_there = True
        if OLD: w32(d.SESSION + d.at["s_over"], d.LIB + d.at["over"]); w32(d.SESSION + d.at["s_events"], 1)
        else: w32(d.SESSION + 0x310, paired)
        d.enter(u32(d.SERVER + 0x24), (d.SERVER, d.SESSION, 3)); assert d.went_on == [("SESSION", [d.SERVER, d.SESSION, 3])], d.went_on

    def connect(paired=1, pictures=NEVER):
        """an iPhone, up to its first pictures of the map"""
        d = Dim; paired = paired and not OLD                                 # a 3.0's library knows the older kind of key only
        if OLD: d.session(0); d.told = d.info()
        else: d.told = d.info(); d.session(paired)
        d.features = d.setup(d.says); d.sealed = paired
        d.answer = d.setup({"streams": [{"type": 110}, {"type": 111, "streamConnectionID": 0x1122334455667788}]})
        d.sent, d.taken, d.given = [], 0, 0
        screens = [x for x in d.told["displays"] if x.get("uuid") != "the middle screen"]
        if not screens: return
        d.alive = True
        stream = open(os.path.join(ROOT, "tests", "data", "map.h264"), "rb").read()
        units, last = [u for u in re.split(b"\0\0\0?\1", stream) if u], []
        sps, pps, frames = next(u for u in units if u[0] & 31 == 7), next(u for u in units if u[0] & 31 == 8), [u for u in units if u[0] & 31 in (1, 5)]
        d.settings = (b"\1" + sps[1:4] + b"\xFF\xE1" + struct.pack(">H", len(sps)) + sps + b"\1" + struct.pack(">H", len(pps)) + pps)
        d.send(1, d.settings)
        def picture():
            if not d.alive: return
            if d.given >= min(len(frames), pictures): soon_done.append((now + 50, picture)); return      # until it is asked for a whole one
            d.send(0, struct.pack(">I", len(frames[d.given])) + frames[d.given]); d.given += 1; soon_done.append((now + 1000 / screens[0]["maxFPS"], picture))
        soon_done.append((now + 100, picture))
    def send(kind, b):
        if kind == 0: b = bytes(x ^ 0x5A for x in b) + (b"S" * 16 if Dim.sealed else b"")
        Dim.sent.append(struct.pack("<IB", len(b), kind) + b"\0" * 123 + b)

    # what is on show
    def shown(): return Dim.reg[Dim.REG(2, 7)] if OLD else u32(Dim.DU + 0x220) & ~15
    def screen(at): return bytes(uc.mem_read(at, 640 * 480 * 4))

    # the system's functions
    def accept():
        def go(): return 0x5002 if Dim.alive else 0xFFFFFFFF
        pause("accept", NEVER, lambda: Dim.alive or Dim.closed, go)
    def select():
        assert u32(arg(1)) == 1 and u32(arg(1) + 4) == 0x5002
        pause("select", now + 200, lambda: Dim.sent or Dim.closed or not Dim.alive, lambda: int(bool(Dim.sent or Dim.closed or not Dim.alive)))
    def recv():
        a, n = arg(1), arg(2)
        def go():
            if not Dim.sent: return 0xFFFFFFFF if Dim.broken else 0
            b = Dim.sent[0][:n]; uc.mem_write(a, b); Dim.sent[0] = Dim.sent[0][n:]
            if not Dim.sent[0]: Dim.sent.pop(0)
            return len(b)
        pause("recv", NEVER, lambda: Dim.sent or Dim.closed or not Dim.alive, go)
    def closesocket():
        if arg(0) == 0x5002 or not Dim.alive: Dim.closed = True
        return 0
    def allocate():
        assert files[arg(0)] == "DiPO.exe" and arg(3) == 0x3000 and arg(4) == 0x40
        r, Dim.room_at = Dim.room_at, Dim.room_at + (arg(2) + 0xFFFF & ~0xFFFF); assert Dim.room_at <= Dim.END; return r
    def kernel():
        what, w = arg(1), arg(2)
        if what == 1:
            at, n = u32(w), u32(w + 4); assert at == 0xE6150000 or at == Dim.DU or 0x80000000 <= at and at + n <= (0x82000000 if OLD else 0x81000000) or Share.AT <= at and at + n <= Share.AT + Share.SIZE or Dim.PIECE <= at and at + n <= Dim.PIECE + 0x1000000, "%x is not the display's" % at
            w32(arg(4), at)
        return 1
    def piece():
        if arg(0) == 192: return Share.make()
        Dim.pieces += 1; assert arg(0) == 640 and arg(1) * 2560 >= 2 * 1228800 + 16; return 0x7B000000
    def piece_end():
        if arg(0) == 0x7B000000: Dim.pieces -= 1
        else: del Share.pieces[arg(0) - 0x7B000010]; assert not Share.images or STORY != "leave"
        return 0
    CALLS = {"DeviceIoControl": driver, "accept": accept, "select": select, "recv": recv, "closesocket": closesocket, "WSAGetLastError": lambda: Dim.broken, "ioctlsocket": lambda: 0, "VirtualAllocEx": allocate, "FlushInstructionCache": lambda: 1, "LoadKernelLibrary": lambda: handle("memory"),
             "KernelLibIoControl": kernel, "NGFX_CreatePixmapSurface": piece, "NGFX_DeletePixmapSurface": piece_end, "?GetCurrent3DRenderAddress@NSurface@@QAAKXZ": lambda: Dim.PIECE if arg(0) == 0x7B000000 else Share.AT + (arg(0) - 0x7B000010) * Share.STEP}


Dim.CALLS = {k: getattr(v, "__func__", v) for k, v in Dim.CALLS.items()}
uc.hook_add(UC_HOOK_CODE, on_call, begin=STUBS, end=STUBS + 0xEFFF)


class Plane:
    """an IHU 3.0's filters and its video plane, as far as core/graph30.h promises: tests/fake_graph30.c. What it is given and shows is noted where the
    stories look for it on a 3.2: Decoder.given, Decoder.freed, drawn"""
    BOX, NONE, READY, PICTURE, FAILED = 0x71000000, 0, 2, 3, 4
    state, opened, place, places, shown, waiting, begun, settings, checked, tidied, ended = 0, [], None, [], 0, 0, False, b"", 0, 0, 0
    due, early, anew = None, [], 0                    # the size that is expected, and what of it came before the filters were joined
    breaks, in_turn = False, False                    # the filters fail once a picture has gone to the thread that draws; the decoder has to wait for each picture
    joins, busy_until, covered, gone, wants_key, alone, deaf = True, 0, False, False, False, False, False      # what the stories set

    def open(*a):
        p = Plane; assert p.state == p.NONE and not p.ended, "it is open"
        if p.covered or now < p.busy_until: return -1
        assert a[0] <= 748 and a[2:] == (0, a[0], 748, 856), "opened for %s" % (a,)
        p.opened.append(a); p.shown, p.waiting, p.begun, p.settings, p.gone, p.state = 0, 0, False, b"", False, p.READY if p.joins else p.FAILED
        assert p.due == a[:2], "opened for %s, and %s is expected" % (a[:2], p.due)
        early, p.early = p.early, []
        if p.joins: [p.take(b) for b in early]
        return int(p.joins)
    def give(at, n, lengths, *_):
        p, b, i = Plane, bytearray(uc.mem_read(at, n)), 0; assert p.due, "nothing is expected"
        while lengths and i < n: k = int.from_bytes(b[i:i + 4], "big"); b[i:i + 4] = b"\0\0\0\1"; i += 4 + k; assert i <= n, "no length"
        b = bytes(b)
        if p.state == p.FAILED: return 0              # as graph30_give() does
        if p.state == p.NONE or p.old: p.early.append(b)
        else: p.take(b)
        return 0
    holds = 0                                         # so many pictures stay in the decoder before the first one comes out of it
    old = False                                       # the filters that are there are those of the last stream
    def expect(w, h, *_): p = Plane; p.due, p.early, p.old = (w, h) if w else None, [], p.state != p.NONE; return 0
    def fresh(*_): Plane.anew += 1; return 0
    def take(b):
        p = Plane; kinds = [b[i + 4] & 31 for i in range(len(b) - 4) if b[i:i + 4] == b"\0\0\0\1"]
        assert p.state in (p.READY, p.PICTURE), "nothing is open"
        if not {1, 5} & set(kinds): p.settings += b; return 0
        Decoder.given.append(p.settings + b); p.settings = b""
        p.begun |= 5 in kinds; p.waiting += p.begun; p.show(); return 0
    def show():                                                              # what came before there was a place for it is kept
        p = Plane
        if p.covered and p.state != p.NONE: p.gone = True                                            # it steps aside, and what is made anew begins with a whole picture
        if p.waiting and p.place and not p.deaf and not p.gone and (p.shown or p.waiting > p.holds): p.shown += p.waiting; p.waiting, p.state = 0, p.PICTURE; drawn["at"] = place_of(*p.place); drawn["n"] = p.shown
    def close(*_):
        p = Plane
        if p.state != p.NONE: p.state, p.gone, p.old = p.NONE, False, False; Decoder.freed += 1; p.at_close = p.place
        return 1
    def put(x, y, w, h, *_): Plane.place = (x, y, w, h) if w else None; Plane.places.append(Plane.place); Plane.show(); return 0
    def tidy(*_): Plane.tidied += 1; return 0
    def check(*_): Plane.checked += 1; return int(STORY == "rejoinoff")
    def end(*_): Plane.ended += 1; Plane.size_then = picture_size(), told(); assert Plane.state == Plane.NONE, "the decoder is still open"; return 1
    CALLS = [open, give, close, lambda *_: Plane.state, lambda *_: Plane.shown, lambda *_: Plane.alone, lambda *_: len(Plane.early) or Plane.waiting, lambda *_: 330 - len(Plane.early), lambda *_: Plane.wants_key or Plane.gone and not Plane.covered, put, tidy, lambda *_: Plane.covered, check, end, expect, fresh, lambda *_: Plane.state == Plane.PICTURE or Plane.breaks, lambda *_: Plane.in_turn]

    def called(a, what):
        if a == 28: struct.pack_into("<I", Plane.box, 0, int(Plane.CALLS[what - 1](*struct.unpack_from("<6i", Plane.box, 4))) & 0xFFFFFFFF)


if OLD:
    Plane.box = device(Plane.BOX, 0x1000, Plane.called)


def decode(d_):
    global out_at
    while d_.state == 3 and d_.inputs and d_.free_out and now >= d_.ready:
        d_.ready = now + d_.delay
        d, b = d_.inputs.pop(0)
        d_.given.append(d); work["waits"] += now - Car.sent_at
        pending.append((u32(d_.cb + 4), (d_.comp, 0, b)))
        if d_.deaf: continue
        stamp = u32(b + 0x38), u32(b + 0x3C)
        if d_.sorts:                                                        # as in the car: each comes out when the next has come
            stamp, d_.kept = d_.kept, stamp
            if not stamp: continue
        out, p = d_.free_out.pop(0), d_.ports[1]
        for i in range(0, p[14] * p[13], p[14] * 100): uc.mem_write(u32(out + 8) + i, b"\x51" * 8)
        uc.mem_write(u32(out + 8) + p[14] * p[15], b"\xC0" * 8)
        for at in (0, p[14] * p[15]): uc.mem_write(u32(out + 8) + at + p[14] * 3, bytes((7 * i + d_.made) % 251 for i in range(p[14])))      # a row of its own in each picture
        w32(out + 0x10, p[14] * p[15] * 3 // 2); w32(out + 0x38, *stamp); w32(out + 0x40, 0x10); d_.made += 1
        pending.append((u32(d_.cb + 8), (d_.comp, 0, out))); out_at = now


# ---- Qt's side of the signals: the slot is found by name in the program's hand-written meta-object, as Qt does it ----
SCRATCH = alloc(256)


def emit(signal, *values):
    receiver, slot, _how = links[signal]
    meta = call(u32(u32(receiver)), receiver)
    strings, data = u32(meta + 4), u32(meta + 8)
    text = lambda i: bytes(uc.mem_read(strings + 16 * i + i32(strings + 16 * i + 12), i32(strings + 16 * i + 4))).decode()
    ids = {text(u32(data + 4 * (u32(data + 20) + 5 * i))) + "()": i for i in range(u32(data + 16))}
    w32(SCRATCH, 0, *[SCRATCH + 64 + 4 * i for i in range(len(values))])
    if values: w32(SCRATCH + 64, *values)
    call(u32(meta + 12), receiver, 0, ids[slot], SCRATCH)


def advance(ms):
    """lets the unit run for this long"""
    global now, updates, came
    end = now + ms
    while True:
        decode(Decoder)
        Car.round()
        for x in sorted((x for x in soon_done if x[0] <= now), key=lambda x: x[0]): soon_done.remove(x); x[1]()
        while pending: fn, a = pending.pop(0); threads.append(Thread(fn, a, "callback"))
        while born: fn, a, h = born.pop(0); threads.append(Thread(fn, (a,), "thread at %x" % fn)); threads[-1].handle = h
        ran = False
        for t in list(threads):
            if t in threads and (t.wake <= now or (t.on and t.on())):
                then, t.on, t.then = t.then, None, None
                run(t, then() if then else None); ran = True
        for i, t in list(timers.items()):
            if t[1] <= now: t[1] = now + t[0]; w32(SCRATCH + 128, i); call(u32(u32(t[2]) + 24), t[2], SCRATCH + 128)
        while came: came -= 1; emit("came()")
        if updates: updates = 0; emit("afterRendering()"); emit("frameSwapped()")
        if ran and any(t.wake <= now or (t.on and t.on()) for t in threads) or born or pending: continue
        if now >= end: return
        soon = [end] + [t.wake for t in threads if t.wake > now] + [t[1] for t in timers.values() if t[1] > now] + [x[0] for x in soon_done]
        soon += [Decoder.ready] * (Decoder.ready > now)
        now = max(now + .01, min(soon))


def until(what, ms=20000):
    end = now + ms
    while now < end and not what(): advance(50)
    return bool(what())


def place(state):
    global layout
    layout = {2: (0, 0, 0, 0, 0, 0, 2), 3: (8, 320, 748, 576, 8, 499, 3), 4: (10, 56, 748, 856, 10, 56, 4)}[state]
    emit("notifyWillSetWidgetState()"); advance(100); emit("notifyDidSetWidgetState()")


def the_log():
    d = real(HOME + "data\\out")
    return "".join(open(os.path.join(d, f), encoding="latin-1", newline="").read() for f in sorted(os.listdir(d)) if re.match(r"view-\d+\.log", f))


fails = []


def check(what, ok, detail=""):
    print(("ok    " if ok else "FAILED") + " " + what + ("" if ok else "   " + str(detail)))
    if not ok: fails.append(what)


def start(before=lambda: None, arguments=""):
    global gui, layout
    os.makedirs(real("\\HDD7\\Qt"));
    for old in ("SD2#APL#DiPO.exe", "programs.txt", "copy-0001.log"): put(HOME + "data\\out\\" + old, b"old")
    if STORY.startswith(("unasked", "waits")): put(HOME + "data\\adapter")      # an adapter has been in this car before
    layout = (8, 320, 748, 576, 8, 499, 3)
    cmd = alloc(256 + 2 * len(arguments)); wput(cmd, '0x00000004 %s "" "" 0:3:1:0:0x0a:2' % APP_ID + arguments)
    Car.begin(); before()
    gui = Thread(base + entry, (1, 0, cmd), "first thread")
    check(EXE + " starts", run(gui) == "exec")
    advance(3500)


press = lambda what, value: emit("command(int,int)", what, value)
now_is = lambda *names: tuple(props.get(n) for n in names)
place_of = lambda x, y, w, h: (x, 1024 - y - h, w, h)              # OpenGL counts from the bottom
picture_size = lambda: struct.unpack_from("<6I", Car.mem, Car.CLIENT + 0x160)
told = lambda: struct.unpack_from("<4I", Car.mem, Car.TOLD + 0x18)      # what each further iPhone gets


def connected(first_size=True):
    """full view, and an iPhone connected; first_size False: before the app was started"""
    start(before=(lambda: None) if first_size else Car.connect); place(4); advance(900)
    if first_size: check("the size is set", now_is("car", "size") == (1, 2) and picture_size() == Car.OURS, (props, picture_size())); Car.connect(); advance(1200)


def live(where=(10, 56, 748, 856)):
    drawn.pop("at", None); press(2, 1); advance(250)
    check("the page says that it asks", props["live"] == 1, props)
    check("the picture comes, in its place", until(lambda: "at" in drawn and now_is("live", "pictureHeight") == (2, where[3]), 5000) and drawn["at"] == place_of(*where), (drawn, props))      # the page hears of it a moment later


def end_it(): timers.clear(); threads.append(gui); gui.wake, gui.then = now, lambda: 0; advance(3000)


def older():
    """an IHU 3.0 with its DiPO.exe of July 2018, whose places are the same"""
    connected(); live(); advance(2000); check("it is known, and CarPlay is there", now_is("car", "live", "under") == (2, 2, 1) and "this DiPO.exe is 8b3c81f" in the_log(), props)


def plane():
    """the whole way on an IHU 3.0"""
    connected()
    check("shown on the page: size and iPhone, and that the picture is under it", now_is("car", "size", "live", "under") == (2, 2, 0, 1), props)
    check("what a run that died may have left on the display is looked after, once", Plane.checked == 1, Plane.checked)
    check("nothing is said to the unit unasked", not Car.says and not Car.relaxed and not any(a < 0x200000 for a, n in Car.written), (Car.says, Car.written))
    live(); advance(20000)
    check("the car allowed the phone to take the screen, then is told once that CarPlay is on it; its menu is not asked to switch", Car.relaxed == 1 and Car.says == [3] and not Car.asked_menu, (Car.relaxed, Car.says, Car.asked_menu))
    check("and still knows what the menu itself said", Car.get(Car.STATUS) == Car.OTHER)
    check("the filters are joined once, for the picture as it is", Plane.opened == [(748, 856, 0, 748, 748, 856)], Plane.opened)
    check("the picture has its place before the page says that it is there", [x for x in Plane.places if x] == [(10, 56, 748, 856)], Plane.places)
    check("the unit's player gets none of the large pictures, and goes on waiting", Car.played == 0 and Car.player == "waits" and Car.lost == 0, (Car.played, Car.player, Car.lost))
    n = len(Decoder.given)
    check("every picture reaches the filters, whole and in order, also over the end of the ring", n > 550 and Decoder.given == Car.sent[:n] and len(Car.sent) - n < 4, (n, len(Car.sent)))
    check("60 a second", all(int(x) in range(57, 62) for x in re.findall(r"a second: (\d+) came, (\d+) decoded, (\d+) drawn", the_log())[-1]), re.findall(r"\[speed\].*", the_log()))
    check("OpenGL draws nothing of it, and OpenMAX is not asked for", not work["gl"] and Decoder.comp == 0 and "libomxr" not in the_log(), (work, Decoder.comp))
    area = (10, 56, 748, 856)
    check("touches are taken where the picture is", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == area == struct.unpack_from("<4I", Car.mem, Car.THREAD + 0xF0))
    check("a tap", tap())
    place(3); advance(1500)
    check("away from full view the picture goes, and the car takes the screen back", Plane.place is None and Car.says == [3, Car.OTHER] and Car.get(Car.SCREEN + 0x1C) == 0 and not Car.stream and Car.get(Car.STATUS) == Car.OTHER, (Plane.place, Car.says))
    check("the touches' place is as before, and the filters are let go", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == (10, 424, 748, 480) and Decoder.freed == 1 and now_is("live", "pictureHeight") == (0, 0), props)
    place(4); check("back in full view it goes on by itself", until(lambda: props["live"] == 2, 5000) and Car.says == [3, Car.OTHER, 3] and len(Plane.opened) == 2)
    advance(1000); end_it()
    check("the app ends: the screen and the display are the car's again before the program is gone", Car.says[-1] == Car.OTHER and Plane.ended == 1 and Plane.place is None and Decoder.freed == 2 and "exit 0" in the_log(), (Car.says, Plane.ended, Plane.place, Decoder.freed))
    Car.unplug(); advance(600); check("the unit's player was let go", Car.player == "none")


def covered():
    """the display goes to something else, the camera for one, and the menu says nothing of it"""
    connected(); live(); advance(1000)
    n, freed = len(Car.says), Decoder.freed; Plane.covered = True; advance(25000)
    check("the menu and the phone are left alone, however long it takes", len(Car.says) == n and len(Plane.opened) == 1 and Decoder.freed == freed and props["live"] == 2 and Car.get(Car.STATUS) == Car.OTHER, (Car.says[n:], Plane.opened, props))
    Plane.covered = False
    check("it is over: the filters are let go", until(lambda: Decoder.freed == freed + 1, 3000), Decoder.freed)
    check("and with new ones CarPlay is back by itself", until(lambda: len(Plane.opened) == 2 and props["live"] == 2, 8000), (props, Car.says[n:]))
    check("what may have been left on the display is looked after", Plane.tidied > 100)


def camerastream():
    """the camera is on, and the iPhone goes on sending, whole pictures too"""
    connected(); live(); advance(1000); n, sent = len(Plane.opened), len(Car.sent); Car.put(Car.STATUS, 0)
    for _ in range(12): Car.whole = True; advance(250)
    check("no filters are opened beside the camera", len(Car.sent) > sent + 60 and len(Plane.opened) == n and Plane.state == Plane.NONE and Plane.place is None, (len(Car.sent) - sent, Plane.opened))
    Car.menu(Car.OTHER); check("after it CarPlay is back", until(lambda: len(Plane.opened) == n + 1 and props["live"] == 2, 8000), props)


def cameratwice():
    """the camera comes on once more, at every moment around the one when CarPlay is asked for again"""
    connected(); live(); bad = []
    for ms in range(480, 580, 4):
        Car.menu(0); advance(300); Car.menu(Car.OTHER); advance(ms); Car.menu(0); n = len(Plane.opened); advance(400)
        if Plane.place or len(Plane.opened) > n or not Car.knows(): bad.append((ms, "beside the camera", Plane.place, Car.get(Car.STATUS)))
        Car.menu(Car.OTHER)
        if not until(lambda: props["live"] == 2, 6000): bad.append((ms, "CarPlay does not come back", props["live"])); live()
    check("no picture is up beside it, and CarPlay always comes back by itself", not bad, bad)


def camerafirst():
    """the camera's word reaches DiPO.exe right before one of the app's, which wipes it out: at each of the four moments when that can be"""
    connected()
    for moment, when in (("poked", "after the app has made it news that something else is on the screen"), (Car.OTHER, "together with the app's word for that"),
                         ("asked", "after the phone is to be asked"), (3, "together with the app's word that CarPlay is on the screen")):
        if OLD and moment == Car.OTHER: continue                    # DiPO.exe is then as if there had been no camera, so it cannot be seen. While the queue shows the last word only a moment between two instructions is left for that
        press(2, 1); Car.unplug(); advance(1500); Car.connect(); Car.camera_at, n = moment, len(Plane.opened); advance(4000)
        check(when + ": no picture is opened beside the camera", Car.camera_at is None and len(Plane.opened) == n and Plane.place is None, (Car.camera_at, Plane.opened[n:], Plane.place))
        if moment == Car.OTHER: check("that it is on is lost, so the app has stopped asking", props["live"] == -2, props); press(2, 1); advance(100)
        else: check("DiPO.exe still knows that it is on, and the unit's own page has not come", Car.knows() and not Car.asked_menu, (Car.get(Car.STATUS), Car.asked_menu))
        Car.menu(Car.OTHER); check("after it CarPlay comes", until(lambda: len(Plane.opened) == n + 1 and props["live"] == 2, 9000), props)


def camerarace():
    """the camera comes on at every moment around the one when a new iPhone is asked for its screen"""
    connected(); bad, noted = [], 0
    for ms in list(range(1200, 1700, 25)) + list(range(1290, 1310, 3)):
        press(2, 1); Car.unplug(); advance(1500); Car.connect(); advance(ms); Car.menu(0); n = len(Plane.opened); advance(1500)
        knows = Car.knows(); noted += knows
        if Plane.place or len(Plane.opened) > n or not (knows or props["live"] == -2): bad.append((ms, Car.get(Car.STATUS), Plane.place, props["live"]))
        Car.menu(Car.OTHER)
        if knows and not until(lambda: props["live"] == 2, 6000): bad.append((ms, "CarPlay does not come back", props["live"]))
    check("no picture is opened beside it, and either DiPO.exe still knows of the camera and CarPlay comes by itself after it, or the app has stopped asking", not bad, bad)
    check("nearly always the first", noted >= 24, noted)


def coveredlong():
    """the menu says that the camera is over, and the display is not given back yet"""
    connected(); live(); advance(1000)
    n = len(Car.says); Car.menu(0); Plane.covered = True; advance(3000); Car.menu(Car.OTHER); advance(6000)
    check("nothing is asked and nothing is opened, whatever the menu says", len(Car.says) == n and len(Plane.opened) == 1 and props["live"] == 1, (Car.says[n:], props))
    Plane.covered = False
    check("the display is given back: CarPlay comes by itself", until(lambda: len(Plane.opened) == 2 and props["live"] == 2, 8000) and Car.says[n:] == [3], (props, Car.says[n:]))


def notjoined():
    Plane.joins = False; connected(); press(2, 1)
    check("the filters do not join: said on the page, and not tried again by itself", until(lambda: props["live"] == -4, 8000) and len(Plane.opened) == 1, (props, Plane.opened)); advance(9000)
    check("the car has its screen back, and nothing stays open", Car.says == [3, Car.OTHER] and Car.get(Car.SCREEN + 0x1C) == 0 and Plane.state == Plane.NONE and len(Plane.opened) == 1, (Car.says, Plane.state))
    Plane.joins = True; live()


def nokey():
    connected(); live(); advance(2000); n = len(Car.says); Plane.wants_key = True; Plane.deaf = True
    check("the renderer waits for a whole picture: the phone is asked again, as it sends one only at the start", until(lambda: len(Car.says) > n, 3000) and Car.says[n:n + 2] == [Car.OTHER, 3][:len(Car.says) - n], Car.says)
    Plane.wants_key = Plane.deaf = False; check("and it is back", until(lambda: props["live"] == 2 and len(Plane.opened) == 2, 6000), props)


def opening():
    connected(); Plane.busy_until = now + 5000; press(2, 1); advance(4000)
    check("a picture of the car's own is up: what comes meanwhile waits", not Plane.opened and props["live"] == 1 and len(Car.says) == 1 and Car.lost == 0, (Plane.opened, props, Car.says, Car.lost))
    check("then nothing is missing", until(lambda: props["live"] == 2, 6000) and Decoder.given == Car.sent[:len(Decoder.given)] and Car.says == [3], (props, len(Decoder.given), Car.says))


def playerless():
    """the unit's own player has been ended for our picture, and pictures of its own size come"""
    Plane.alone = True; Car.plays = False; connected(first_size=False); live((10, 56 + 188, 748, 480)); before = Car.lost; advance(9000)
    check("the ring is emptied before it is full: the phone's stream never waits", Car.lost == before == 0 and Decoder.given == Car.sent[:len(Decoder.given)] and len(Decoder.given) > 280, (before, Car.lost, len(Decoder.given)))


def nextphone():
    start(before=lambda: (Car.connect(), Car.unplug())); place(4); press(1, 1); advance(900)
    check("an iPhone was there and went before the app was started: the size is set all the same", told() == Car.OURS[:4] and picture_size() == Car.OURS, (told(), picture_size()))
    press(2, 1)
    for i in range(3):
        if i: Car.unplug(); advance(1500)
        Car.connect(); check("it gets the full size, and is shown", Car.size == (748, 856) and until(lambda: props["live"] == 2 and props["pictureHeight"] == 856, 6000), (Car.size, props))
    end_it(); check("the page is ended: the next iPhone gets the car's own size", picture_size() == Car.UNIT and told() == Car.UNIT[:4], (picture_size(), told()))


def freed(gone=False):
    """the library's first screen, whose place is known, is given back, and its memory is somebody else's: nothing may be written there, neither while the app runs nor as it ends"""
    connected(); Car.unplug(); advance(1500); Car.connect(); advance(1500); check("the size is noted for the next one", told() == Car.OURS[:4], told())
    second = Car.TOLD + 0x100; Car.put(Car.TOLD, *range(0x51510000, 0x51510010)); theirs = bytes(Car.mem[Car.TOLD:Car.TOLD + 0x40])
    left = lambda: bytes(Car.mem[Car.TOLD:Car.TOLD + 0x40]) == theirs
    if gone: Car.put(Car.LIBRARY + (0x1E8E8 if OLD else 0xA24FC), 0)
    else: Car.put(Car.LISTED_TOLD + 0x1C, 1); Car.put(Car.LISTED_TOLD + 0x100, second)
    now_told = lambda: struct.unpack_from("<4I", Car.mem, second + 0x18)
    if not gone: Car.put(second + 0x18, *Car.UNIT[:4]); press(1, 1); advance(1000); check("the size goes to the one that is the first now", now_told() == Car.OURS[:4] and props["car"] == 2, (now_told(), props))
    check("nothing is written to what was given back", left()); end_it(); check("nor at the end", left(), Car.mem[Car.TOLD:Car.TOLD + 0x40].hex())
    if not gone: check("the next iPhone gets the car's own size", now_told() == Car.UNIT[:4], now_told())
    check("the program ends as ever", "exit 0" in the_log())


def freedgone(): freed(True)


def away():
    """the app is closed while no iPhone is there: the next one must not be told our size, which the unit's own player cannot show"""
    start(before=Car.connect); place(4); advance(900); press(1, 1); advance(500)
    check("the next iPhone is to get the full size", told() == Car.OURS[:4], told())
    Car.unplug(); Car.put(Car.AT_CLIENT, 0); advance(1500); end_it()      # not even a client
    check("closed without an iPhone: the car's own size is noted again", told() == Car.UNIT[:4], told())


def strange():
    start(before=lambda: (Car.connect(), struct.pack_into("<4I", Car.mem, Car.TOLD + 0x18, 960, 540, 1, 2))); place(4); advance(900); press(1, 1); advance(900)
    check("what iPhones are told is not a size we know: nothing is written, and the page does not promise the full size", told() == (960, 540, 1, 2) and picture_size() == Car.UNIT and props["size"] == 0, (told(), picture_size(), props["size"]))


def handed():
    connected(); live(); Car.put(Car.SCREEN + 0x1C, 2); place(2); advance(1500)      # a 3.0 has 2 for the phone too
    check("the screen is given back however the phone has it", Car.says == [3, Car.OTHER] and Car.get(Car.SCREEN + 0x1C) == 0, Car.says)


def nolist():
    start(before=lambda: Car.put(Car.IN_LIBRARY, 0x7FFF0000)); place(4); advance(900); Car.connect(); advance(1200); live()
    check("a list out of reach is said, and the first iPhone still gets the full size", Car.size == (748, 856) and "cannot be read (7fff0000" in the_log())


def toolate():
    connected(); Car.slow = 4000; press(2, 1)
    check("DiPO.exe is late when the phone is to be allowed: it is not asked, as it would refuse", until(lambda: props["live"] == -2, 8000) and not Car.asked_phone and not Car.asked_menu, (props, Car.asked_phone))
    advance(5000); check("the car has the screen, and the menu's word is as it was", Car.get(Car.SCREEN + 0x1C) == 0 and Car.get(Car.STATUS) == Car.OTHER)
    live(); place(3); advance(1500); Car.never = True; Car.put(Car.SCREEN + 8, 3, 500, 0, 0, 500)      # as a refusal leaves it
    place(4); check("after a refusal the phone is allowed again", until(lambda: props["live"] == 2, 5000), props)


def slow():
    connected(); live(); advance(1500); Car.slow = 4000; place(3); advance(12000)
    check("DiPO.exe is late when the screen is given back: it is given back all the same", Car.get(Car.SCREEN + 0x1C) == 0 and not Car.stream, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS), Car.stream))


def menu_interrupts(at, when):
    """the menu says "camera" right after we have said `at`"""
    said = Car.said
    def both(v):
        said(v)
        if v == at and Car.said is both: Car.said = said; said(0)
    Car.said = both; when()


def race():
    connected(); live(); advance(1500); menu_interrupts(Car.OTHER, lambda: place(2)); advance(5000)
    check("the camera comes just as the screen is given back: the menu's word stays", Car.get(Car.STATUS) == 0 and Car.get(Car.SCREEN + 0x1C) in (1, 2), (Car.get(Car.STATUS), Car.says))


def race2():
    connected(); menu_interrupts(Car.OTHER if OLD else 3, lambda: press(2, 1)); advance(5000)
    check("the camera comes just as the phone is to be asked: CarPlay does not come over it", Car.get(Car.STATUS) == 3 and Car.get(Car.SCREEN + 0x1C) in (1, 2) and not (OLD and Car.asked_phone) and props["live"] == 1, (Car.get(Car.STATUS), props))
    n = len(Car.says); Car.menu(Car.OTHER); check("after it CarPlay comes by itself", until(lambda: props["live"] == 2, 5000) and Car.says[n:] == [3], (props, Car.says[n:]))


def there_before(**what):
    """an iPhone was connected before the app was opened"""
    for k, v in what.items(): setattr(Car, k, v)
    start(before=lambda: (Car.has_code(), Car.connect())); place(4); press(2, 1)


def as_it_was(): return Car.get(Car.KEY) == Car.BUTTON and not os.path.exists(real(HOME + "data\\rejoin-try"))


def full_now(ms=20000): return until(lambda: now_is("size", "live", "pictureHeight") == (2, 2, 856), ms)


def closes():
    end_it(); advance(13000)
    check("the page is ended: all is as it was", "exit 0" in the_log() and picture_size() == Car.UNIT and told() == Car.UNIT[:4] and as_it_was() and u32(Car.QUEUE + 16) == 0, (picture_size(), told(), the_log()[-300:]))


def rejoin():
    there_before()
    check("the page says that the iPhone connects once more", until(lambda: props["live"] == 3, 3000), props)
    check("without a cable it gets the full size, and is shown", full_now() and Car.size == (748, 856) and drawn["at"] == place_of(10, 56, 748, 856), (Car.size, props, Car.lib))
    check("its session was ended once and begun once", Car.lib == ["stop", "start"], Car.lib)
    check("DiPO.exe was waiting for the iPhone when it came", Car.notes == [2], Car.notes)
    check("DiPO.exe's pointer leads to the keys again, and no mark is left", as_it_was(), hex(Car.get(Car.KEY)))
    advance(250); check("touches count for the full size", picture_size() == Car.OURS and tap(), picture_size())
    advance(20000); check("and not again", Car.lib == ["stop", "start"] and props["live"] == 2, Car.lib)
    Car.unplug(); advance(1500); Car.connect(); check("a cable still does it too", full_now(8000) and Car.lib == ["stop", "start"], props)
    closes()


def rejoinpause():
    """the phone needs a pause between two sessions"""
    there_before(); check("three and a half seconds", full_now() and Car.lib == ["stop", "start"] and 3500 <= Car.pauses[0] < 4100, (props, Car.lib, Car.pauses)); closes()


def rejoinsilent():
    there_before(needs_ms=1e9)
    check("it is back and never answers: the page says that it has to be unplugged", until(lambda: props["live"] == -5, 30000) and Car.lib == ["stop", "start"], (props, Car.lib))
    advance(30000); check("nothing more is tried", len(Car.lib) == 2 and props["live"] == -5, (props, Car.lib))
    Car.phone_sends = True; Car.unplug(); advance(1500); Car.connect(); advance(500); press(2, 1); check("with the cable it opens in full", full_now(9000) and len(Car.lib) == 2, (props, Car.lib))
    end_it(); check("closed after that: this phone is well again", os.path.exists(real(HOME + "data\\full-phone")))


def rejoinmutekept():
    """a phone that does not answer is not one to come back to"""
    there_before(needs_ms=1e9); until(lambda: props["live"] == -5, 70000); end_it()
    check("a phone that does not answer is not kept in mind", not os.path.exists(real(HOME + "data\\full-phone")))


def begins_again(*more):
    """the phone begins more than one session after it is back: more is when, and how long it is away then; 0: it is only told anew, "never" among it"""
    there_before(once_more=list(more)); check("it is shown in full", full_now(30000) and Car.lib == ["stop", "start"] and not Car.asked_menu and not Car.once_more, (props, Car.lib, Car.asked_menu, Car.once_more))
    advance(6000); check("and stays", props["live"] == 2 and Car.stream, props); closes()


def rejoinagain(): begins_again((2300, 0), (690, 2200))             # as in a car
def rejoinagain2(): begins_again((2150, 0))                         # between the app's two words
def rejoinagain3(): begins_again((2700, 2200))                      # right after it was asked
def rejoinagain4():
    begins_again(*[(k, 0) for k in (2150, 520, 520, 520)]); check("it was not asked before it may", len(Car.asked_phone) == 1, Car.asked_phone)
def rejoinagain5(): begins_again((2448, 2200))                      # gone in the milliseconds before and after "CarPlay" is said: that is not the camera
def rejoinagain6(): begins_again((2452, 2200))
def rejoinagain7(): begins_again((2445, 0))                         # it may no more when it is asked, and says no: it is asked again


def rejoincall():
    begin = Car.begin; Car.begin = lambda: (begin(), Car.put(Car.CALLS + 0x224, 0x101C))      # one in the list
    there_before(); check("during a call it opens small, and the call is left alone", until(lambda: now_is("live", "pictureHeight") == (2, 480), 9000) and not Car.lib, (props, Car.lib))
    advance(5000); check("as long as it lasts", not Car.lib)
    Car.put(Car.CALLS + 0x224, 0x1000); check("after it the iPhone gets the full size", full_now() and Car.lib == ["stop", "start"], (props, Car.lib))


def rejoinlost():
    there_before(returns=False)
    check("the iPhone does not come back, and DiPO.exe gives it up: said", until(lambda: props["live"] == -5, 19000) and as_it_was() and Car.get(Car.SESSION) == 5, props)
    advance(9000); check("and nothing more is tried", Car.lib == ["stop", "start"], Car.lib)
    Car.unplug(); advance(1500); Car.connect(); check("with the cable it has the full size, and opens by itself", full_now(8000) and Car.size == (748, 856), (Car.size, props))


def rejoinself():
    there_before(by_itself=True); check("the car begins the next session itself: ours is not needed", full_now() and Car.lib == ["stop"], (Car.lib, props))


def rejoinpulled():
    there_before(stop_ms=3000); until(lambda: Car.lib == ["stop"], 5000); advance(300); Car.unplug(); advance(4000)
    check("the cable is pulled meanwhile: it is left at that", Car.lib == ["stop"] and as_it_was() and Car.get(Car.SESSION) == 1, (Car.lib, Car.get(Car.SESSION)))
    Car.connect(); check("and the iPhone opens in full when it is back", full_now(9000), props)


def rejoinend():
    there_before(stop_ms=15000); until(lambda: Car.lib == ["stop"], 5000); advance(100); end_it()      # longer than carplay_end() waits otherwise
    check("the program ends only when that session has begun", until(lambda: "exit 0" in the_log(), 30000) and 0 < the_log().find("next session is to begin") < the_log().find("exit 0"), the_log()[-600:])
    check("and all is as it was by then", picture_size() == Car.UNIT and told() == Car.UNIT[:4] and as_it_was() and u32(Car.QUEUE + 16) == 0, (picture_size(), told())); advance(4000)
    check("closed meanwhile: the iPhone has a session again, with the car's own size", Car.lib == ["stop", "start"] and Car.phone() and Car.size == (748, 480) and Car.at_start == [480], (Car.lib, Car.size, Car.at_start))


def rejoinyank():
    there_before(); until(lambda: "gone meanwhile" in the_log(), 9000); advance(6000)
    check("the cable is pulled right before the next session is to begin: DiPO.exe still knows that there is no iPhone", Car.get(Car.SESSION) == 1 and Car.lib == ["stop"] and as_it_was(), (Car.get(Car.SESSION), Car.lib))
    Car.connect(); check("and the iPhone opens in full when it is back", full_now(9000), props)


def rejoinlate():
    there_before(deaf_to_start=1); check("DiPO.exe misses the first word to begin: it is said once more", full_now(30000) and Car.lib == ["stop", "start"] and Car.notes == [2], (Car.lib, Car.notes, props))


def rejoinjam():
    """the menu has the queue for a long time just as the session is to end"""
    def taken(): Car.answers = False; w32(Car.QUEUE + 16, 2)
    start(before=lambda: (Car.has_code(), Car.connect())); place(4); taken(); press(2, 1); led = set()
    for i in range(36): advance(50); led.add((Car.get(Car.KEY), Car.get(Car.SESSION)))
    check("as long as the queue is not ours nothing is changed in DiPO.exe: the car's own keys work as always", led <= {(Car.BUTTON, 2), (Car.BUTTON, 4)} and not Car.lib and "session is to end" in the_log(), (led, Car.lib))
    w32(Car.QUEUE + 16, 0); Car.answers = True
    check("and then all goes its way", full_now(30000) and Car.lib == ["stop", "start"] and as_it_was(), (Car.lib, props))


def rejointired():
    there_before(stop_ms=60000); check("a session that does not end is given up", until(lambda: props["live"] == -5, 40000) and Car.lib == ["stop"] and as_it_was(), (props, Car.lib))
    advance(3000); press(2, 1); advance(1000); check("the page goes on saying what to do, also after a tap", props["live"] == -5 and not Car.says, (props, Car.says))
    advance(40000); check("later as well", Car.lib == ["stop"] and not Car.says, (Car.lib, Car.says))
    n = work["looks"]; advance(1000); n = work["looks"] - n; check("and DiPO.exe is not looked at more often than while waiting", n < 1000, n)      # one look is some 25 reads
    Car.unplug(); advance(1500); Car.connect(); check("with the cable it opens in full", full_now(9000), props)


def rejoinmark():
    put(HOME + "data\\rejoin-try"); there_before()
    check("the app ended in the middle of it: this time the iPhone is left as it is, and shown small", until(lambda: now_is("live", "pictureHeight") == (2, 480), 9000) and not Car.lib, (Car.lib, props))
    check("but only this once", not os.path.exists(real(HOME + "data\\rejoin-try")))


def rejoinmend():
    begin = Car.begin; Car.begin = lambda: (begin(), Car.put(Car.KEY, Car.STOP)); there_before()
    check("the app ended while DiPO.exe's pointer led to the stop: it is put right first", until(lambda: Car.get(Car.KEY) == Car.BUTTON, 200) and not Car.lib, hex(Car.get(Car.KEY)))
    check("and all works", full_now(), props)


def rejoinmend2():
    """the app ended while the pointer led to the start: DiPO.exe's note says that an iPhone is there, and there is none"""
    begin = Car.begin; Car.begin = lambda: (begin(), Car.put(Car.KEY, Car.START), Car.put(Car.SESSION, 4)); start(); place(4)
    check("both are put right", until(lambda: Car.get(Car.KEY) == Car.BUTTON, 200) and Car.get(Car.SESSION) == 2 and not Car.lib, (hex(Car.get(Car.KEY)), Car.get(Car.SESSION)))


KEPT = "this iPhone still has the full size"

def stillfull():
    """the app was closed and is opened again, while the iPhone stayed connected with the full size"""
    put(HOME + "data\\full-phone", struct.pack("<2I", Car.ID, Car.TOLD)); size = Car.phone_takes
    Car.phone_takes = lambda: (setattr(Car, "size", (748, 856)), size())
    there_before(); check("it is shown at once, without connecting anew", full_now(9000) and KEPT in the_log() and not Car.lib and picture_size() == Car.OURS, (Car.lib, props))
    closes(); check("and noted again", open(real(HOME + "data\\full-phone"), "rb").read() == struct.pack("<2I", Car.ID, Car.TOLD))


def notfull():
    put(HOME + "data\\full-phone", struct.pack("<2I", Car.ID, Car.TOLD)); there_before()
    check("the note was wrong: its picture shows it, and it connects once more", full_now() and KEPT in the_log() and Car.lib == ["stop", "start"], (Car.lib, props))


def ended_and_jammed(ms):
    """the menu has the queue for that long, from the moment on when the iPhone's session has ended"""
    there_before(); until(lambda: Car.lib == ["stop"], 5000); Car.answers = False; w32(Car.QUEUE + 16, 2); advance(ms)
    check("nothing is changed in DiPO.exe meanwhile", as_it_was_led() and Car.lib == ["stop"], (Car.get(Car.KEY), Car.lib))
    w32(Car.QUEUE + 16, 0); Car.answers = True


def as_it_was_led(): return Car.get(Car.KEY) == Car.BUTTON and Car.get(Car.SESSION) != 4


def beginjam():
    ended_and_jammed(6000); check("the menu had the queue for six seconds in between: the next session begins all the same", full_now(20000) and Car.lib == ["stop", "start"], (Car.lib, props))


def beginlost():
    ended_and_jammed(30000); advance(3000)
    check("for half a minute: it is said that the iPhone has to be connected again", props["live"] == -5 and "does not count" not in the_log(), props)
    Car.unplug(); advance(1500); Car.connect(); check("and that helps", full_now(12000), props)


def crossed():
    """the menu says something just as the queue is ours"""
    said, heard = Car.said, []; Car.said = lambda v: (heard.append((v, len(Car.lib))), said(v)); Car.crossed = True; there_before()
    check("its word is not lost, and the iPhone gets the full size", full_now(20000) and not Car.crossed and Car.lib == ["stop", "start"] and heard[0][1] == 0, (heard, Car.lib, props))


def rejoinendjam():
    """the app is closed when the iPhone's session has ended. The menu has the queue for a while then, and DiPO.exe misses two words: longer than carplay_end() waits otherwise"""
    there_before(deaf_to_start=2); until(lambda: Car.lib == ["stop"], 5000); Car.answers = False; w32(Car.QUEUE + 16, 2); advance(700); end_it()
    advance(5000); w32(Car.QUEUE + 16, 0); Car.answers = True
    check("the app ends, and the iPhone has a session again by then", until(lambda: "exit 0" in the_log(), 40000) and Car.lib == ["stop", "start"], (Car.lib, the_log()[-600:]))
    check("and only when the car has its own size back", Plane.size_then == (Car.UNIT, Car.UNIT[:4]) and as_it_was_led(), (Plane.size_then, picture_size(), told()))


def drawn_marks(): return sorted(f for f in os.listdir(real(HOME + "data")) if f.startswith("draw-"))
def rate_told(): return Car.get(Car.TOLD + 0x10), picture_size()[5]


def drawnwell():
    """60 a second and a thread that draws, on an IHU 3.0: tried first, and then so for good"""
    connected(); check("60 a second are asked for", rate_told() == (60, 60), rate_told()); live()
    check("while it is not known to go well there is a mark", drawn_marks() == ["draw-try"], drawn_marks()); advance(25000)
    check("after a while it is", drawn_marks() == ["draw-ok"], drawn_marks()); end_it(); check("and stays", drawn_marks() == ["draw-ok"], drawn_marks())


def drawncut():
    """the last run ended in the trial"""
    put(HOME + "data\\draw-try"); start(); place(4); advance(900); Car.connect(); advance(1200)
    check("this one does without: 30 a second", rate_told() == (30, 30) and drawn_marks() == ["draw-try-2"], (rate_told(), drawn_marks()))
    live(); advance(25000); check("and that is not taken for a success", drawn_marks() == ["draw-try-2"], drawn_marks())


def given_up_for(why):
    check(why + ": given up for good", until(lambda: "draw-old" in drawn_marks(), 60000) and drawn_marks() == ["draw-old"], drawn_marks()); advance(500)
    check("the next iPhone is asked for 30", rate_told() == (30, 30), rate_told())


def drawnturn(): connected(); live(); Plane.in_turn = True; given_up_for("the decoder has to wait for each picture"); check("CarPlay goes on", props["live"] == 2, props)
def drawnpile():
    connected(); live(); advance(25000); check("it had gone well", drawn_marks() == ["draw-ok"], drawn_marks())
    Plane.CALLS[6] = lambda *_: 15; given_up_for("the pictures pile up"); check("CarPlay goes on", props["live"] == 2, props)
def drawnfails(): connected(); live(); Plane.breaks, Plane.state = True, Plane.FAILED; given_up_for("the filters fail soon")


def drawnslower():
    """an earlier version of the app was open, and has asked for 30"""
    start(before=lambda: Car.put(Car.CLIENT + 0x160, 748, 856, 134, 153, 8, 30)); place(4); advance(900)
    check("now it is 60", now_is("car", "size") == (1, 2) and picture_size() == Car.OURS, (props, picture_size())); Car.connect(); advance(1200); live()


def otherphone():
    """the note is about another connection"""
    put(HOME + "data\\full-phone", struct.pack("<2I", Car.ID, Car.TOLD + 0x100)); there_before()
    check("it is not taken for this one's: the iPhone connects once more", full_now() and KEPT not in the_log() and Car.lib == ["stop", "start"], (Car.lib, props))


def stays_small(why):
    check(why + ": the iPhone is shown small", until(lambda: now_is("live", "pictureHeight") == (2, 480), 9000), props); advance(5000)
    check("and nothing was written for a reconnect", not Car.lib and not any(a in (Car.KEY, Car.SESSION) for a, _ in Car.written), Car.lib)


def rejoinoff():
    there_before(); stays_small("the app has not asked for it")


def rejoinother():
    begin = Car.begin; Car.begin = lambda: (begin(), Car.put(Car.KEY, Car.BUTTON + 4)); there_before()
    stays_small("DiPO.exe's pointer leads somewhere else than in the programs that were read"); check("and still does", Car.get(Car.KEY) == Car.BUTTON + 4)


def rejoinonce():
    size = Car.phone_takes; Car.phone_takes = lambda: (setattr(Car, "size", (748, 480)), size())
    there_before(); check("the iPhone comes back small all the same", until(lambda: Car.lib == ["stop", "start"], 9000) and until(lambda: now_is("live", "pictureHeight") == (2, 480), 15000), (Car.lib, props))
    advance(15000); check("it is shown like that, and not sent away again", Car.lib == ["stop", "start"] and now_is("live", "pictureHeight") == (2, 480) and as_it_was(), (Car.lib, props))


def rejoinring():
    """a call that the iPhone's list does not have, only the menu"""
    start(before=lambda: (Car.has_code(), Car.connect())); place(4); Car.menu(1); advance(300); press(2, 1); advance(8000)
    check("the menu says that there is a call: the iPhone is left as it is", not Car.lib and as_it_was(), Car.lib)
    Car.menu(Car.OTHER); check("after it, it gets the full size", full_now() and Car.lib == ["stop", "start"], (Car.lib, props))


def rejoincovered():
    """the display goes to something else, the camera for one, and the menu says nothing of it"""
    begin = Car.begin; Car.begin = lambda: (begin(), Car.put(Car.CALLS + 0x224, 0x101C))      # a call at first, or it would be done at once
    there_before(); until(lambda: now_is("live", "pictureHeight") == (2, 480), 9000); Plane.covered = True; advance(500)
    Car.put(Car.CALLS + 0x224, 0x1000); advance(6000); check("the iPhone is left as it is meanwhile", not Car.lib and as_it_was(), Car.lib)
    Plane.covered = False; check("and gets the full size afterwards", full_now() and Car.lib == ["stop", "start"], (Car.lib, props))


def rejoinpending():
    """the camera comes on right before the app has the iPhone's session ended"""
    start(before=lambda: (Car.has_code(), Car.connect(), Car.menu(Car.OTHER))); place(4); press(2, 1); advance(9000)
    check("its word is not wiped out, the iPhone is left as it is, and nothing is shown", Car.pended and not Car.wiped and Car.knows() and not Car.lib and not Plane.opened, (Car.pended, Car.wiped, Car.lib, Plane.opened))
    Car.menu(Car.OTHER); check("after it, it gets the full size", full_now() and Car.lib == ["stop", "start"], (Car.lib, props))


def rejoincamera():
    """the reversing camera is on when it could be done; and another time it comes in the middle of it"""
    start(before=lambda: (Car.has_code(), Car.connect())); place(4); Car.menu(0); advance(300); press(2, 1); advance(8000)
    check("while the camera is on the iPhone is left as it is, and nothing is shown or said", not Car.lib and not Car.says and not Plane.opened and as_it_was(), (Car.lib, Car.says, Plane.opened))
    Car.menu(Car.OTHER); check("after it the iPhone is to connect once more", until(lambda: Car.lib == ["stop"], 9000), (Car.lib, props))
    Car.menu(0); advance(12000)
    check("the camera comes meanwhile: the iPhone gets its session all the same, and nothing is put over the camera", Car.lib == ["stop", "start"] and Car.phone() and not Car.says and not Plane.opened and not any(Plane.places) and as_it_was(), (Car.lib, Car.says, Plane.places))
    Car.menu(Car.OTHER); check("and is shown in full when the camera has gone", full_now(8000) and Car.lib == ["stop", "start"], (Car.lib, props))


def show():
    connected()
    check("shown on the page: size and iPhone", now_is("car", "size", "live") == (2, 2, 0), props)
    check("only this run's log is there", sorted(os.listdir(real(HOME + "data\\out"))) == ["view-0001.log"])
    check("nothing is said to the unit unasked", not Car.says and not any(a < 0x200000 for a, n in Car.written), (Car.says, Car.written))
    live(); advance(20000)
    check("the unit is told once that CarPlay is on the screen, and its menu is not asked to switch", Car.says == [3] and not Car.asked_menu, (Car.says, Car.asked_menu))
    check("and still knows what the menu itself said", Car.get(Car.STATUS) == 6)
    check("the unit's player gets none of the large pictures, and goes on waiting", Car.played == 0 and Car.player == "waits" and Car.lost == 0, (Car.played, Car.player, Car.lost))
    n = len(Decoder.given)
    check("every picture reaches the decoder, whole and in order, also over the end of the ring", n > 1100 and Decoder.given == Car.sent[:n] and len(Car.sent) - n < 4, (n, len(Car.sent)))
    check("60 a second on the screen, in whole blocks for the decoder", drawn["n"] > 1100 and Decoder.ports[1][12:14] == [752, 864] and drawn[0x1909][:2] == (748, 856), (drawn["n"], Decoder.ports[1]))
    check("each picture is drawn as soon as it is decoded, not at the next look", len(late) > 1100 and max(late[5:]) < 1, (len(late), max(late), sum(late) / len(late)))
    area = (10, 56, 748, 856)
    check("touches are taken where the picture is", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == area == struct.unpack_from("<4I", Car.mem, Car.THREAD + 0xF0))
    Car.touch(5, (110, 156), (110, 156)); advance(3); press(3, 1); advance(300)
    check("a short tap", Car.touches == [(1, 100, 100), (0, 100, 100)] and Car.fingers == [5], (Car.touches, Car.fingers))
    Car.touches.clear(); way = [(200 + 5 * i, 700 - 10 * i) for i in range(40)]
    Car.touch(5, *way); advance(25); press(3, 1); advance(600)
    check("a swipe of the same finger, from its very start, and nothing of the tap", Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches)
    Car.touches.clear(); press(3, 1); advance(1000); check("a press that the unit does not have does nothing", not Car.touches and len(Car.fingers) == 2)
    place(2); advance(1500)
    check("closed, the car takes the screen back, and the phone stops", Car.says == [3, 6] and Car.get(Car.SCREEN + 0x1C) == 0 and not Car.stream and Car.get(Car.STATUS) == 6, Car.says)
    check("the touches' place is as before", struct.unpack_from("<4I", Car.mem, Car.INPUT + 0xC) == (10, 424, 748, 480) and Decoder.freed == 1 and props["live"] == 0)
    place(4); check("back in full view it goes on by itself", until(lambda: props["live"] == 2, 5000) and Car.says == [3, 6, 3])
    os.makedirs(real("\\UH1")); place(3); advance(7000); advance(4000); check("nothing is written to a stick", not os.listdir(real("\\UH1")))
    os.makedirs(real("\\UH2\\CarPlay-logs")); put("\\UH2\\CarPlay-logs\\view-0001.log", b"old" * 99999); advance(25000); check("but to one with the folder for it: this log, once, with the speed", (t := open(real("\\UH2\\CarPlay-logs\\view-0001.log"), encoding="latin-1", newline="").read()) and len(t) > 2000 and the_log().startswith(t) and "large pieces" in t and re.search(r"\[delay\] a picture is decoded \d ms after it came \(at most \d+\), and drawn after \d ms", t) and re.search(r"\[speed\] a second: (59|60) came, (59|60) decoded, (59|60) drawn", t), t[-600:])
    check("DiPO.exe is called with both signals, and let go at once", not Car.waits and max(int(x) for x in re.findall(r"(?:done|taken in) after (\d+) ms", the_log())) < 20, re.findall(r".* after \d+ ms", the_log()))
    Car.unplug(); advance(600)
    check("the player was let go", Car.player == "none")
    good = {bytes((7 * i + k) % 251 for i in range(748)) for k in range(251)}
    check("all pictures are whole, copied in either way", len(rows) > 2000 and all(row in good for row in rows), (len(rows), [i for i, row in enumerate(rows) if row not in good][:20]))
    into = [a for a in drawn["into"][::2]]
    check("the ways to draw are tried in turn, then one is kept", drawn["finished"] == 160 and the_log().count("[draw] from now on: ") == 1 and len(re.findall(r"\[draw\] (?:one texture|three in turn|three, waited for): 160 pictures", the_log())) == 3, (drawn["finished"], re.findall(r".*\[draw\].*", the_log())))
    check("shared memory is tried out after that. It is no faster here, so it goes back to the other way, without a gap", "the graphics read it as they should, order 0" in the_log() and "shared memory: 160 pictures" in the_log() and not drawn["shared"] and len(Share.seen) > 100 and not Share.failed and os.path.exists(real(HOME + "data\\share-bad")), (len(Share.seen), Share.failed, re.findall(r".*\[shared\].*", the_log())))
    check("three textures in turn: none is written that was used for the picture before", len(set(into)) == 3 and all(a != b for a, b in zip(into[-100:], into[-99:])), into[-10:])
    check("anti-aliasing is off, and as a picture was drawn it stays so", "samples" not in props and not os.path.exists(real(HOME + "data\\plain-try")), props)


def small():
    connected(first_size=False)
    check("an iPhone that was there before keeps its size, touches with it, and that is said", now_is("car", "size") == (2, 1) and picture_size() == Car.UNIT and told() == Car.OURS[:4], (props, told()))
    live((10, 56 + 188, 748, 480)); advance(200 if OLD else 50)      # until there is a picture, touches are looked for five times a second; DiPO.exe is told where it is at the next look, within 40 ms
    Car.touch(9, (10, 244), (757, 723)); advance(3); press(3, 1); advance(200)
    check("touches count from the small picture's corner", Car.touches == [(1, 0, 0), (0, 747, 479)], Car.touches)
    check("the unit's player gets every picture of its own size", len(Car.sent) - Car.played < 2 and Car.player in ("waits", "reads"), (Car.played, len(Car.sent)))
    Car.unplug(); advance(1500)
    check("the iPhone is pulled out: now the size is set", now_is("car", "size", "live") == (1, 2, 0) and picture_size() == Car.OURS and Decoder.freed == 1 and Car.says == [3], (props, Car.says))
    Car.connect(); check("and comes back with the full size, shown at once", until(lambda: props["pictureHeight"] == 856, 6000) and drawn["at"] == place_of(10, 56, 748, 856), props)


def menu():
    connected()
    w32(Car.QUEUE + 8, 4, 0, 0); soon_done.append((now + 40, lambda: w32(Car.QUEUE + 8, 8, 0, 2))); soon_done.append((now + 90, lambda: w32(Car.QUEUE + 8, 0, 0, 0)))
    live(); advance(1000)
    for name, first, wait in (("the reversing camera", 0, 5000), ("a call", 1, 3000), ("a message over the picture", 5, 2000))[:2 if OLD else 3]:      # a 3.0 has no number for a message
        n, freed = len(Car.says), Decoder.freed; Car.menu(first)
        if OLD: check(name + ": our picture is away at once, and the filters with it", until(lambda: Decoder.freed == freed + 1, 400), Decoder.freed)
        advance(wait)
        check(name + ": nothing is said, only \"CarPlay\" is noted", len(Car.says) == n and Car.get(Car.STATUS) == (5 if first == 5 else 3), (Car.says, Car.get(Car.STATUS)))
        Car.menu(Car.OTHER); given = len(Decoder.given); advance(4000)
        check("and after it the picture comes back", Car.says[n:] == [3] and len(Decoder.given) > given + 60 and Decoder.given[-1] in Car.sent[-3:], (Car.says[n:], len(Decoder.given) - given))
    Car.car_takes(0); advance(1500)
    check("the phone gives the screen back: the page is there again", props["live"] == 0 and Car.says[-1] == 3 and Decoder.freed == (3 if OLD else 1), (props, Car.says))
    advance(5000); check("and it stays", props["live"] == 0 and not Car.stream)
    live(); Car.menu(3); place(2); advance(1500)
    check("the unit's own CarPlay view comes: nothing is said against it", Car.says[-1] == 3 and Car.get(Car.STATUS) == 3 and Car.stream, Car.says)
    check("the menu was never asked to switch", not Car.asked_menu)


def jam():
    Car.plays = False
    connected(first_size=False); live((10, 56 + 188, 748, 480)); advance(30000)
    check("a player that does not read does not hold up the picture", len(Decoder.given) > 850 and Decoder.given == Car.sent[:len(Decoder.given)] and Car.lost < 3, (len(Decoder.given), len(Car.sent), Car.lost))
    check("said once", the_log().count("the ring is emptied") == 1)


def silent():
    Car.answers = False
    connected(); press(2, 1)
    check("DiPO.exe does not answer", until(lambda: props["live"] == -2, 8000), props)
    check("the screen's owner is as before, and the queue is free", Car.get(Car.SCREEN + 0x1C) == 0 and u32(Car.QUEUE + 16) == 0)
    advance(5000); check("it is not tried again by itself", the_log().count("the car has the screen: " if OLD else "asking the phone") == 1)      # a 3.0 is not even asked, as DiPO.exe did not take the first call


def nothing():
    Car.phone_sends = False
    connected(); press(2, 1)
    check("the phone sends nothing: three tries, then it is said", until(lambda: props["live"] == -3, 60000) and Car.says == [3, Car.OTHER] * 3, (props, Car.says))
    check("no decoder was asked for", Decoder.comp == 0)


def gone():
    connected(); live(); Car.lives = False; running.remove("DiPO.exe"); advance(3000)
    check("DiPO.exe ends", now_is("car", "live") == (0, 0) and Decoder.freed == 1, props)
    if OLD: check("the picture has lost its place before the filters go", Plane.at_close is None, Plane.at_close)
    Car.lives = True; running.insert(2, "DiPO.exe"); Car.stop(); Car.begin(); Car.connect()
    check("and is found again", until(lambda: props["car"] == 2 and props["size"] == 0, 5000), props)


def stale():
    connected(); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    check("the unit's own CarPlay view has the picture", Car.stream and Car.asked_menu)
    n = len(Car.says); press(2, 1)
    check("the menu never said that it is gone: the picture is asked for anew, as it has no beginning", until(lambda: props["live"] == 2, 40000) and Car.says[n:] == [3, Car.OTHER, 3], (props, Car.says))


def back():
    start(); Car.put(Car.CLIENT + 0x160, *Car.OURS); Car.connect(); advance(700); place(4); advance(500)
    check("the app ended meanwhile, and the iPhone has the full size", now_is("car", "size") == (2, 2), props)
    live()
    check("the menu does not switch to the unit's own CarPlay", len(Car.asked_phone) == 1 and not Car.asked_menu)


def busy():
    connected(); Car.slow = 9000; press(2, 1)
    check("DiPO.exe has something else to do for nine seconds", until(lambda: props["live"] == -2, 8000), props)
    advance(9000); Car.menu(2); advance(3000)
    check("late as it is, it does not ask the phone any more, and the unit's own CarPlay does not come up", not Car.asked_phone and not Car.asked_menu and Car.get(Car.SCREEN + 0x1C) == 0, (Car.asked_phone, Car.says))
    Car.busy = now + 9000; press(2, 1)
    check("nor when it does not even take the call", until(lambda: props["live"] == -2, 8000), props)
    advance(9000); Car.menu(Car.OTHER); advance(3000); check("again nothing comes up", not Car.asked_phone and not Car.asked_menu)
    live()


def lateend():
    """DiPO.exe has much to do as the app is closed, and takes in late that something else is on the screen"""
    connected(); live(); advance(1000); Car.slow = 600
    timers.clear(); threads.append(gui); gui.wake, gui.then = now, lambda: 0
    check("the program ends", until(lambda: "exit 0" in the_log(), 5000), the_log()[-300:]); check("but only once the decoder is closed", Decoder.freed == 1, the_log()[-600:])


def lastcall():
    """the app is closed while DiPO.exe has no time for as long as a call waits for its answer: the call has to be taken back before the program is gone"""
    connected(); live(); advance(1000); Car.busy = now + 4000; timers.clear(); threads.append(gui); gui.wake, gui.then, then = now, lambda: 0, now
    while gui in threads and now - then < 20000: advance(1)
    took = now - then
    for x in (threads, pending, born): x.clear()                               # they are gone with it
    advance(20000); check("DiPO.exe does not wait for a program that is gone", not Car.waits and u32(Car.QUEUE + 16) == 0, (Car.waits, u32(Car.QUEUE + 16)))
    check("and the end takes no longer than it may", took < 5500, took)


def secondchance():
    """DiPO.exe could not be written once, and is started anew by the unit"""
    start(); place(4); Car.writable = False; Car.put(Car.CLIENT + 0x160, *Car.UNIT); press(1, 1); advance(1500); check("it is out of reach", props["car"] == -1, props)
    Car.lives = False; running.remove("DiPO.exe"); advance(3000); Car.lives = Car.writable = True; running.insert(2, "DiPO.exe"); Car.begin()
    check("the next one is not", until(lambda: props["car"] == 1, 8000), props); press(1, 1); advance(1000); check("and gets the size", picture_size() == Car.OURS, picture_size())


def fullline():
    """a line of the log that is full before a number's turn comes"""
    start(arguments=" " + "x" * 1500); check("the program goes on", now_is("car") == (1,), props)


def stopcopy():
    """CarPlay is stopped while a picture is being copied out of the decoder's buffer"""
    connected(); live(); advance(2500); Held.wanted = True; check("one is being copied", until(lambda: Held.at, 2000)); press(2, 0); advance(1500)
    check("its buffer goes only after that", Decoder.freed == 1 and not Held.at and not Held.gone, (Decoder.freed, Held.at, Held.gone))


def swapped():
    """one iPhone is still connecting as the app leaves the screen, and another one is as it comes back"""
    def connects(): Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3)
    connected(first_size=False); Car.unplug(); advance(1500); press(2, 1); n = len(Car.says); connects(); advance(1000); check("the first one is waited for", len(Car.says) == n and props["live"] == 1, (Car.says[n:], props))
    place(2); advance(500); Car.unplug(); advance(7000); connects(); advance(200); place(4); press(2, 1); advance(2000)
    check("the second one is not asked at once either", len(Car.says) == n, Car.says[n:]); advance(5000); check("but after five seconds", len(Car.says) > n, Car.says[n:])


def leave():
    connected(); live()
    timers.clear(); threads.append(gui); gui.wake, gui.then = now, lambda: 0; advance(3000)
    check("the page is ended: the next iPhone gets the car's own size", picture_size() == Car.UNIT and told() == Car.UNIT[:4], (picture_size(), told()))
    check("and the program does end", "exit 0" in the_log() and gui not in threads)
    check("no mark is left", not os.path.exists(real(HOME + "data\\full-try")))


def own():
    connected(); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(3000)
    check("the unit's own CarPlay view asks for the large picture: its player gets none of it", Car.stream and len(Car.sent) > 50 and Car.played == 0 and Car.player == "waits", (len(Car.sent), Car.played, Car.player))


def told_the_cars(): return told() == Car.UNIT[:4]


def ownpage(tile=2):
    """the car's own CarPlay is opened from the home screen, and the app goes on running behind it"""
    connected(); live(); advance(2000); Car.menu(Car.OTHER); place(tile); advance(1500)
    check("the home screen: the full size stays", told() == Car.OURS[:4], told())
    Car.menu(3); advance(300)
    check("the car's own CarPlay is opened: iPhones get its size at once, even if the app is ended now", told_the_cars(), told())
    advance(1000); check("and that is kept for the next start", os.path.exists(real(HOME + "data\\theirs")) and not os.path.exists(real(HOME + "data\\full-try")))
    Car.unplug(); advance(1500); Car.menu(Car.OTHER); advance(1500); Car.connect(); advance(2000)
    check("the iPhone is unplugged and connected again: it has the car's size, touches with it", Car.size == Car.UNIT[:2] and picture_size() == Car.UNIT and told_the_cars(), (Car.size, picture_size(), told()))
    n, played = len(Car.sent), Car.played; Car.menu(3); advance(4000)
    check("and the car's own CarPlay shows it", Car.stream and len(Car.sent) - n > 50 and Car.played - played > 50 and Car.player in ("waits", "reads"), (Car.stream, len(Car.sent) - n, Car.played - played, Car.player))
    Car.menu(Car.OTHER); place(4); advance(1000)
    check("this app is in full view again: the next iPhone gets the full size", now_is("size") == (1,) and told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), (props, told()))
    Car.unplug(); advance(1500); Car.connect()
    check("and is shown in full", until(lambda: props["pictureHeight"] == 856, 9000) and Car.size == (748, 856) and picture_size() == Car.OURS, (props, Car.size))
    Car.menu(3); place(tile); advance(1500); end_it()
    check("the car's own CarPlay is opened again, and the app ends: its size is there", picture_size() == Car.UNIT and told_the_cars(), (picture_size(), told()))


def ownaway():
    """this app is closed and the iPhone is unplugged, in either order, and plugged in again. The car's own page does not come up, and this app is opened: it has the full size. In our car in run 66 (0.8.2). Where the car's own page does come up, the next one has its size"""
    connected(); live(); advance(1000); full = lambda: told() == Car.OURS[:4]
    drops = lambda: (Car.car_takes(0), advance(300), Car.unplug(), advance(1500))
    for first in (True, False):
        (drops(), place(2)) if first else (place(2), advance(1500), drops()); advance(4000); name = "unplugged, then closed" if first else "closed, then unplugged"
        check(name + ": the full size stays", full() and not os.path.exists(real(HOME + "data\\theirs")), told())
        Car.connect(); advance(8000); place(3); advance(400); place(4); press(2, 1)
        check("plugged in with this app closed, and opened later: shown in full", until(lambda: props["live"] == 2 and props["pictureHeight"] == 856, 9000) and Car.size == (748, 856), (props, Car.size)); advance(1000)
    place(2); advance(1500); drops(); Car.connect(); advance(900); Car.menu(3); advance(1000)
    check("the car's own page comes up by itself: from the next one on its size", told_the_cars() and os.path.exists(real(HOME + "data\\theirs")), told())
    Car.unplug(); advance(1500); n, played = len(Car.sent), Car.played; Car.connect(); advance(2000); Car.menu(Car.OTHER); advance(300); Car.menu(3); advance(4000)
    check("and it shows that", Car.size == Car.UNIT[:2] and Car.stream and len(Car.sent) - n > 50 and Car.played - played > 50, (Car.size, Car.stream, len(Car.sent) - n, Car.played - played))


def ownaside():
    """what does not count as closed: nothing has been plugged in yet, the camera or a call covers this app, or the iPhone stays there"""
    full = lambda: told() == Car.OURS[:4] if Car.get(Car.CLIENT + Car.AT_TOLD) else picture_size() == Car.OURS
    def shown(): Car.connect(); advance(1200); press(2, 1); check("an iPhone is shown in full", until(lambda: props["live"] == 2 and props["pictureHeight"] == 856, 9000), props)
    start(); place(4); advance(1000); place(2); advance(3000); check("the first one after the start: the size of the page that was used last, which was this one", full(), (told(), picture_size()))
    place(4); advance(500); shown(); advance(1000); Car.car_takes(0); advance(300); Car.unplug(); advance(1500)
    for word, name in ((0, "the camera"), (1, "a call")):
        Car.menu(word); place(2); advance(3000); check(name + " has the screen: the full size stays", full(), told()); Car.menu(Car.OTHER); place(4); advance(1000)
    shown(); place(2); advance(5000); check("closed with the iPhone still there: also", full(), told())


def ownbusy():
    """this app is closed while DiPO.exe is busy, so the "CarPlay" that the app has noted there itself stays for a while. That is not the menu's word"""
    connected(); live(); advance(1000); Car.slow = 7000; place(2); advance(5500)
    check("closed, and DiPO.exe has not come to the app's word yet", Car.get(Car.STATUS) == 3, Car.get(Car.STATUS)); check("the full size stays", told() == Car.OURS[:4], told())
    advance(4000); check("also afterwards, and for the next start", Car.get(Car.STATUS) == Car.OTHER and told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), (Car.get(Car.STATUS), told()))


def ownasked():
    """the car's own CarPlay has been opened with this app's tile behind it, and on the home screen again the page asks for the full size, as at a tap"""
    connected(); live(); advance(1000); Car.menu(Car.OTHER); place(3); advance(1500); Car.menu(3); advance(1500); Car.menu(Car.OTHER); advance(1500); check("the car's own CarPlay was open: iPhones get its size", told_the_cars(), told())
    press(1, 1); advance(1500); check("asked for: the full size, also at the next start", told() == Car.OURS[:4] and now_is("size") == (2,) and not os.path.exists(real(HOME + "data\\theirs")), (told(), props))
    Car.menu(3); advance(500); check("the car's own CarPlay is opened once more: its size, as ever", told_the_cars() and os.path.exists(real(HOME + "data\\theirs")), told())


def owntile():
    """the same with the app's tile, which is still open behind it"""
    ownpage(3)


def ownopen():
    """after the car's own CarPlay the iPhone is unplugged, this app is opened, and only then the iPhone is plugged in again. The app's page waits for that in its tile, and goes to full view by itself"""
    def opened(): place(3); advance(600); press(2, 1); advance(600)
    def shown(name):
        Car.connect(); until(lambda: props["car"] == 2, 5000); advance(400); place(4); press(2, 1)
        check(name, until(lambda: props["live"] == 2 and props["pictureHeight"] == 856, 9000) and Car.size == (748, 856) and picture_size() == Car.OURS, (props, Car.size, picture_size()))
    put(HOME + "data\\theirs"); start(); advance(1500); opened()
    check("opened with nothing plugged in: this app is the page that was used last", not os.path.exists(real(HOME + "data\\theirs")))
    shown("the iPhone that comes then has the full size"); advance(2000)
    Car.menu(Car.OTHER); place(3); advance(1500); Car.menu(3); advance(500); check("the car's own CarPlay is opened with the tile behind it: iPhones get its size", told_the_cars(), told())
    Car.unplug(); advance(1500); Car.menu(Car.OTHER); advance(2000); check("on the home screen again, the tile that had stayed open does not count", told_the_cars(), told())
    Car.menu(3); advance(500); place(2); advance(600); opened(); check("nor does one that is opened while the menu still says that the car's own CarPlay is there", told_the_cars(), told())
    Car.menu(Car.OTHER); advance(600); check("but as soon as it says something else", told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), told())
    if not OLD: shown("and so has the next one")                                # a 3.0 asks the phone twice then: DiPO.exe does it too, as the car's own page was opened without one


def ownstale():
    """the menu's last word was "CarPlay" already: it says it again, and DiPO.exe passes over it"""
    connected(); Car.menu(3); advance(1500); place(2); Car.menu(3); advance(500)
    check("full view is left, and the menu's word for it may still come", told() == Car.OURS[:4], told())
    advance(1000); check("none has come, so it is the car's own CarPlay: iPhones get its size", told_the_cars(), told())
    place(4); advance(1000); check("in full view again: ours", told() == Car.OURS[:4], told())
    place(2); advance(300); Car.menu(Car.OTHER); advance(4000)
    check("the home screen, whose word comes a moment later: the full size stays", told() == Car.OURS[:4] and not os.path.exists(real(HOME + "data\\theirs")), told())


def ownlast():
    """the app was behind the car's own CarPlay when the unit was turned off, and is started again there"""
    def behind(): global layout; layout = (0, 0, 0, 0, 0, 0, 2)
    put(HOME + "data\\theirs"); start(before=behind); Car.connect(); advance(2000); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(4000)
    check("the first iPhone has the car's size, and the car's own CarPlay shows it", Car.size == Car.UNIT[:2] and told_the_cars() and Car.played > 50, (Car.size, told(), Car.played))
    Car.menu(Car.OTHER); place(4); advance(1000)
    check("in full view the next one gets the full size", told() == Car.OURS[:4] and picture_size() == Car.UNIT and not os.path.exists(real(HOME + "data\\theirs")), (told(), picture_size()))
    check("a mark says that it is being tried, as after a start", os.path.exists(real(HOME + "data\\full-try")))
    advance(60000); check("and is gone after a minute", not os.path.exists(real(HOME + "data\\full-try")))


def owndown():
    """the unit went down with the full size within a minute of the last start. The app is started behind the car's own CarPlay this time, and opened later"""
    put(HOME + "data\\theirs"); put(HOME + "data\\full-try"); start(); place(4); advance(2000)
    check("the size is left alone in full view too", not Car.written and props["size"] == 0, (Car.written, props)); check("but only this once", not os.path.exists(real(HOME + "data\\full-try")))
    press(1, 1); advance(600); check("and a tap sets it", picture_size() == Car.OURS, picture_size())


def ownturn(tile=2):
    """to the car's own CarPlay and back, and the iPhone is not unplugged: it has the full size all the time"""
    connected(); live(); advance(1000)
    for word in (Car.OTHER, 3):                                                # what the menu says as this app is opened again. 3: nothing new
        Car.menu(Car.OTHER); place(tile); advance(1500); Car.menu(3); advance(3000)
        check("the car's own CarPlay is open, and its player gets none of the large pictures", told_the_cars() and Car.played == 0 and Car.player != "failed", (told(), Car.played, Car.player))
        if word != 3: Car.menu(word)
        place(4); press(2, 1); drawn.pop("at", None)
        check("back in this app: the whole picture", until(lambda: "at" in drawn and props["live"] == 2, 40000) and drawn["at"] == place_of(10, 56, 748, 856) and drawn.get("part", (1, 1)) == (1, 1), (drawn.get("at"), props))
        advance(1000); check("touches land where the finger is, and the next iPhone gets the full size too", tap() and picture_size() == Car.OURS and told() == Car.OURS[:4], (picture_size(), told()))


def ownback():
    """from the car's own CarPlay to this app and straight back, with an iPhone that has the car's size. The menu says "CarPlay" all the time. Not for a 3.0, see for_its_page()"""
    def shows(what, high=480): press(2, 1); check(what, until(lambda: props["live"] == 2, 40000) and props["pictureHeight"] == high, props)
    def who(): return props["live"], Car.stream, Car.get(Car.SCREEN + 0x1C)
    def its_page_has_it(live=0): n = Car.played; advance(3000); return who() == (live, True, 3) and Car.played > n + 60
    connected(first_size=False); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    check("the car's own CarPlay shows the iPhone", who() == (0, True, 3) and Car.played > 30, (who(), Car.played))
    shows("now this app does"); place(2); Car.menu(3)
    check("back to the car's own: that one has the picture at once", its_page_has_it(), who())
    place(4); shows("this app once more"); Car.menu(3); place(2)
    check("the same if the menu is quicker than the page", its_page_has_it(), who())
    place(4); shows("and once more"); place(3); Car.menu(3)
    check("and with the app's tile still open", its_page_has_it(2), who())
    place(4); shows("and again"); place(2); Car.menu(Car.OTHER); advance(1500)
    check("to another page: the car has its screen back", who() in ((0, False, 0), (0, False, 1)), who())
    place(4); advance(1000); Car.unplug(); advance(1500); Car.connect(); advance(1500); Car.menu(3); advance(500); shows("an iPhone with the full size", 856)
    place(2); Car.menu(3); advance(1500); check("that page could not show it, so the phone does not go on with it", who() in ((0, False, 0), (0, False, 1)), who())


def ownend():
    """the car ends the app as it opens its own CarPlay, and the menu's word was "CarPlay" all along. Not for a 3.0 either"""
    connected(first_size=False); Car.mem[Car.ASK_NOT] = 0; Car.menu(3); advance(2000)
    press(2, 1); check("the app shows it", until(lambda: props["live"] == 2, 40000), props)
    Car.menu(3); end_it(); check("the program has ended", "exit 0" in the_log() and gui not in threads)
    n = Car.played; advance(3000)
    check("the car's own CarPlay has the picture", Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and Car.played > n + 60, (Car.stream, Car.get(Car.SCREEN + 0x1C), Car.played - n))


def faster():
    connected(); signal = Car.signal

    def first():
        Car.signal = signal
        if Car.player == "waits": Car.player = "reads"; soon_done.append((now + .5, Car.play))
        else: signal()
    Car.signal = first; live(); advance(5000)
    check("the unit's player is faster once and fails: the picture stays all the same", Car.player == "failed" and drawn["n"] > 100 and Car.lost == 0, (Car.player, drawn, Car.lost))


def tap(x=300, y=400, told=True):
    Car.touches.clear(); Car.touch(1, (x, y), (x, y)); advance(3)
    if told: press(3, 1)
    advance(700); return Car.touches == [(1, x - 10, y - 56), (0, x - 10, y - 56)]


def clock():
    global now
    connected(); live(); got = []
    for wait in (1, 30000, 34000, 40000, 66000, 100, 20000, 131000): now += wait; advance(300); got.append(tap())      # skipped, not run through
    check("taps arrive at any time, though the unit's touch times begin anew every 65.5 seconds", all(got), got)
    place(3); advance(1500); place(4); until(lambda: props["live"] == 2, 5000); advance(100); check("and after the home screen", tap())
    Car.unplug(); advance(1500); Car.connect(); advance(1500); press(2, 1); until(lambda: props["live"] == 2, 5000); advance(200 * OLD); check("and after the iPhone was unplugged", tap())


def swipes():
    connected(); live(); advance(500); named = lambda: len(Car.fingers)
    way = [(600 - 10 * i, 500) for i in range(40)]; Car.touch(1, *way); advance(1000)
    check("a swipe that the page is not told of arrives whole, and once", Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(way)] and named() == 1, Car.touches)
    check("a tap that the page is not told of does not: it may be the unit's own", not tap(told=False) and named() == 1, Car.touches)
    Car.touch(1, *[(700, 20 + 10 * i) for i in range(40)]); advance(1000)
    check("nor a swipe that comes in from outside the picture", named() == 1, Car.touches)
    Car.touch(1, *[(700, 20 + 2 * i) for i in range(120)]); advance(2000)
    check("nor a long one, of which more than sixty points have come", named() == 1, (Car.fingers, len(Car.touches)))
    advance(5000); press(3, 1); advance(1000)
    check("and those are not passed on later", named() == 1, Car.touches)
    Car.touches.clear(); Car.touch(1, *[(600 - 2 * i, 500) for i in range(120)]); advance(2000); check("a long one that begins on the picture is whole", len(Car.touches) == 120 and named() == 2, (Car.fingers, len(Car.touches)))
    check("then a tap as ever", tap())
    said = re.findall(r"\[touch\] finger .*", the_log())
    check("the log, which other apps can read, does not tell where a finger was", said and not any(re.search(r"\d,\d", s) for s in said), said)


def pinch_on(first=False):
    Dim.begin(); start(before=lambda: first and Car.connect()); place(4); advance(900); Dim.server(); advance(300)
    check("off: nothing is put into the library", u32(Dim.SERVER + 0x1C) == Dim.LIB + Dim.at["copy"] and Dim.room_at == Dim.ROOM and now_is("pinch") == (0,), props)
    if first: Dim.hello(); check("the library as it is", Dim.ask_info() == Dim.OWN[:Dim.at["own_bytes"]])
    press(6, 2); advance(500)
    if STORY != "pinchother": check("on: it is in the library's server", u32(Dim.SERVER + 0x1C) >= Dim.ROOM and u32(Dim.SERVER + 0x24) >= Dim.ROOM, props)


def pinch_phone():
    """an iPhone, up to its picture. Gives how the touch screen was described to it"""
    Dim.hello(); said = Dim.ask_info(); Car.connect(); advance(1200); live(); advance(500); Dim.reports.clear(); Car.touches.clear()
    check("the code that was put there never left its own memory and the library's", not Dim.strayed, Dim.strayed[:5]); return said


def two(first, other, told=True):
    """two fingers, ten milliseconds from point to point; each has let go with its last one"""
    Dim.reports.clear(); Car.touches.clear(); Car.touch(1, *first); soon_done.append((now + 40, lambda: Car.touch(2, *other))); advance(3)
    if told: press(3, 1)
    advance(10 * max(len(first), len(other)) + 600); return Dim.heard()


def fields(b):
    """a touch screen's description, as far as it is needed: for each finger what its report has, in bits"""
    fingers, at, bits, used = [], 0, 0, []
    while at < len(b):
        n = b[at] & 3; tag, v = b[at] & 0xFC, int.from_bytes(b[at + 1:at + 1 + n], "little"); at += 1 + n
        if tag == 0x08: used.append(v)
        elif tag == 0xA0: fingers += [[]] if v == 2 else []; used = []
        elif tag == 0x74: bits = v
        elif tag == 0x80: fingers[-1] += [(used[0] if used else 0, bits)]; used = used[1:]
    return fingers


def pinch():
    pinch_on(); said = pinch_phone()
    one = [(0x38, 8), (0x33, 1), (0, 7), (0x30, 16), (0x31, 16)]; check("the iPhone is told of two fingers, each with number, touch, x and y", fields(said) == [one, one], fields(said))
    check("and the page says so", until(lambda: props["pinch"] == 3, 1000), props)
    a, b = [(300 - 3 * i, 500) for i in range(50)], [(400 + 3 * i, 520 + i) for i in range(50)]; got = two(a, b); both = [g for g in got if g[1][0]]
    check("two fingers that move apart arrive, both in the same report", len(got) == 50 and len(both) >= 45, (len(got), len(both)))
    off = [max(abs(g[0][1] - (a[i][0] - 10)), abs(g[1][1] - (b[i - 4][0] - 10)), abs(g[1][2] - (b[i - 4][1] - 56))) for i, g in enumerate(got) if g[1][0]]      # the second one came four steps later
    check("each where it is at that very step", max(off) <= 1, off)
    check("both let go together", got[-1][0][0] == got[-1][1][0] == 0, got[-1])
    got = two([(300, 300 + 5 * i) for i in range(30)], [(2, 2)] * 30)      # the other one is outside the picture
    check("one finger arrives as one, whatever is outside the picture", [g[0] for g in got] == [(int(i < 29), 290, 244 + 5 * i) for i in range(30)] and not any(g[1][0] for g in got), got[:3])
    check("then a tap", tap()); n = len(Dim.reports); check("in the same form", all(len(r) == 12 for r in Dim.reports) and n)
    press(6, 1); advance(300); check("turned off: this iPhone keeps two until it has gone", now_is("pinch") == (0,) and fields(Dim.ask_info()) == [one, one] and tap() and len(Dim.reports[-1]) == 12)
    got = two([(300, 500 + i) for i in range(30)], [(400, 520 + i) for i in range(30)]); check("but the second one is not told any more", len(got) == 30 and not any(g[1][0] for g in got), got[:3])
    Car.unplug(); advance(1000); Dim.listens = False; Dim.server(); advance(300)
    check("the next one is told of one, as ever, and has its reports as ever", pinch_phone() == Dim.OWN[:Dim.at["own_bytes"]] and tap() and [len(r) for r in Dim.reports] == [5, 5], Dim.reports)
    press(6, 2); advance(300); check("on again: this one has to be connected again", until(lambda: props["pinch"] == 2, 7000), props); check("and is not told otherwise meanwhile", Dim.ask_info() == Dim.OWN[:Dim.at["own_bytes"]] and tap() and len(Dim.reports[-1]) == 5)
    check("nothing of the library's is let go too often", all(v[1] >= 0 for v in Dim.things.values()))


def pinchpulled():
    """the iPhone is unplugged during a touch with two fingers: what DiPO.exe's pointers lead to is gone, one after the other, while a report is on its way. A place that is not there ends the emulated program, as it would DiPO.exe"""
    pinch_on(); pinch_phone(); GONE = 0x0DEAD000; client = Dim.LIB + Dim.at["client"]
    Car.touch(1, *[(300, 500)] * 60); soon_done.append((now + 40, lambda: Car.touch(2, *[(400, 520)] * 56))); advance(3); press(3, 1); advance(150); check("two fingers are there", Dim.heard()[-1][1][0] == 1, Dim.heard()[-1:])
    places = [("the library's client", None, 0), ("its settings", Car.CLIENT + Car.AT_SETTINGS, GONE), ("the thread for touches", Car.INPUT + 8, 0), ("its memory", Car.INPUT + 8, GONE), ("the list of touches", Car.THREAD + 0x108, GONE), ("its end", Car.THREAD + 0x108, (GONE, GONE + 40)), ("all touches", Car.THREAD + 0x108, (Car.LIST, Car.LIST))]
    for name, at, v in places:
        v = v if isinstance(v, tuple) else (v,); was = u32(client) if at is None else [Car.get(at + 4 * i) for i in range(len(v))]
        w32(client, 0) if at is None else Car.put(at, *v)
        Dim.reports.clear(); Dim.finger(1, 290, 444)
        w32(client, was) if at is None else Car.put(at, *was)
        got = Dim.heard(); check("%s: gone, and the first finger arrives as ever" % name, len(got) == 1 and got[0][0] == (1, 290, 444), got)
    advance(1200); check("then two fingers as before", any(g[1][0] for g in two([(300, 500 + i) for i in range(30)], [(400, 520 + i) for i in range(30)]))); check("and a tap", tap())
    end_it(); check("the app has ended: where the picture is is known in the library all the same", "exit 0" in the_log())


def pinchuntied():
    """the library's touch screen belongs to no connection as the iPhone asks: it hears of one finger, touches go on, and the log says why"""
    pinch_on(); Dim.hello(); w32(Dim.TOUCH + Dim.at["context"], 0); own = Dim.OWN[:Dim.at["own_bytes"]]
    check("it is told of one finger", Dim.ask_info() == own); advance(500)
    check("the log says what was missing", "not tied to this connection" in the_log(), the_log()[-300:])
    check("the next connection is as it should be, and has two", len(fields(pinch_phone())) == 2)


def pinchlate():
    pinch_on(first=True); press(2, 1); check("its picture comes", until(lambda: props["live"] == 2, 6000), props); check("an iPhone that was there before is to be connected again", until(lambda: props["pinch"] == 2, 8000), props)
    check("it has its one finger as ever", tap(400, 500) is not None and [len(r) for r in Dim.reports] == [5, 5], Dim.reports)
    Car.unplug(); advance(1000); Dim.listens = False; Dim.server(); advance(300); check("the next connection has two", len(fields(pinch_phone())) == 2 and until(lambda: props["pinch"] == 3, 1000), props)


def pinchother():
    pinch_on(); check("another DipoClient.dll is not touched", now_is("pinch") == (-1,) and Dim.room_at == Dim.ROOM and u32(Dim.SERVER + 0x1C) == Dim.LIB + Dim.at["copy"], props)
    check("and touches go on as ever", pinch_phone() == Dim.OWN[:Dim.at["own_bytes"]] and tap())


def together():
    """two fingers that go to the side together are the iPhone's, like any others: both arrive to the end, and the page stays"""
    pinch_on(); pinch_phone()
    for way in (1, -1):
        got = two([(400 + way * 8 * i, 500) for i in range(40)], [(300 + way * 8 * i, 560) for i in range(40)]); both = [g for g in got if g[1][0]]
        check("both arrive, all the way", len(got) == 40 and len(both) >= 34 and all(g[0][0] for g in got[:-1]) and got[-1][0][0] == got[-1][1][0] == 0, (len(got), len(both), got[-2:]))
    check("full view stays, and a tap arrives", props["layoutState"] == 4 and props["live"] == 2 and tap(), props)


def otherleft():
    """one of two fingers lets go: the other one, still moving, is no swipe of its own"""
    connected(); live(); advance(500); Car.touch(1, *[(300, 400)] * 20); soon_done.append((now + 40, lambda: Car.touch(2, *[(500 - 5 * i, 600) for i in range(60)]))); advance(3); press(3, 1); advance(1500)
    check("the first one arrives, and nothing else", Car.fingers == [1] and Car.touches == [(1, 290, 344)] * 19 + [(0, 290, 344)], (Car.fingers, len(Car.touches)))
    way = [(600 - 10 * i, 500) for i in range(40)]; Car.touches.clear(); Car.touch(3, *way); advance(1000); check("the next swipe does", Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches); check("and a tap", tap())


def oldtouches():
    """DiPO.exe keeps sixty touches that were not for the picture, and nobody touches the screen: they are not copied again and again"""
    connected(); live(); advance(500); Car.touch(1, *[(5, 20 + i) for i in range(70)]); advance(3000); check("it keeps sixty", Car.get(Car.THREAD + 0x10C) - Car.get(Car.THREAD + 0x108) == 1200)
    Car.copied.clear(); advance(1000); n = sum(x >= 100 and x % 20 == 0 for x in Car.copied)
    check("none of them is copied in a second", n == 0, "%d times, %d bytes in %d reads in all" % (n, sum(Car.copied), len(Car.copied))); print("       read: %d bytes in %d reads" % (sum(Car.copied), len(Car.copied)))
    way = [(600 - 10 * i, 500) for i in range(40)]; Car.touch(1, *way); advance(1000)
    check("a swipe is seen all the same, though the list was full, and arrives whole", Car.touches == [(int(i < 39), x - 10, y - 56) for i, (x, y) in enumerate(way)], Car.touches); check("then a tap", tap())


def broken():
    connected(); live(); advance(2000); Car.stop(); n = len(Car.sent); advance(300)
    check("the stream ends by itself: the page says that it asks again", props["live"] == 1 and props["pictureHeight"] == 0, props)
    check("and the picture is back soon, with touches", until(lambda: props["live"] == 2, 4000) and len(Car.sent) > n and tap(), props)
    Car.phone_sends = False; Car.stop(); advance(3000); Car.unplug(); advance(2000); Car.phone_sends = True; Car.connect()
    check("the iPhone's connection ends too: once it is back, so is the picture, without a tap", until(lambda: props["live"] == 2, 8000), props)


def early():
    begin = Car.begin
    Car.begin = lambda: (begin(), Car.put(Car.SESSION, 2))          # the first iPhone is just connecting, and has not been told a size
    start(); check("the full size is set at once, without a tap", picture_size() == Car.OURS, picture_size())
    Car.connect(); advance(1200); check("so the first iPhone after the unit's start has the full size", Car.size == (748, 856) and now_is("car", "size") == (2, 2), (Car.size, props))
    place(4); live()
    check("a mark says that it is being tried", os.path.exists(real(HOME + "data\\full-try")))
    advance(60000); check("and is gone after a minute", not os.path.exists(real(HOME + "data\\full-try")))


def again():
    put(HOME + "data\\full-try"); put(HOME + "data\\plain-try"); [put(HOME + "data\\out\\view-000%d.log" % i, b"run %d" % i) for i in (1, 4, 5)]; os.makedirs(real("\\UH3\\CarPlay-logs")); put(SHARED_LOGS + "\\view.log", b"the run before"); start(); advance(1000)
    check("the unit went down within a minute of the last start: the size is left alone", not Car.written and props["size"] == 0, Car.written)
    check("nothing was drawn without anti-aliasing at the last start: it is on, and stays so", props.get("samples") == 8 and os.path.exists(real(HOME + "data\\plain-try")), props)
    check("but only this once", not os.path.exists(real(HOME + "data\\full-try")))
    press(1, 1); advance(600); check("and a tap sets it", picture_size() == Car.OURS)
    advance(12000); to = real("\\UH3\\CarPlay-logs"); check("the logs that are kept go to the stick, the older ones too", sorted(os.listdir(to)) == ["view-000%d.log" % i for i in (4, 5, 6)] and open(to + "/view-0005.log").read() == "run 5", os.listdir(to))
    shared = {f: open(os.path.join(real(SHARED_LOGS), f), encoding="latin-1", newline="").read() for f in os.listdir(real(SHARED_LOGS))}; own = open(real(HOME + "data\\out\\view-0006.log"), encoding="latin-1", newline="").read()
    check("the folder that all apps share has the same lines, and the run before", sorted(shared) == ["view.1.log", "view.log"] and shared["view.1.log"] == "the run before" and shared["view.log"].startswith("==== ") and shared["view.log"].partition("\n")[2] == own, {f: t[:200] for f, t in shared.items()})


def tile():
    connected(); live(); advance(1000); place(3); drawn.pop("at", None); n = len(Decoder.given); advance(3000)
    check("on the home screen its lower part goes on, all over the tile and in the same scale", drawn.get("at") == place_of(8, 320, 748, 576) and abs(drawn["part"][1] - 576 / 856) < 1e-6 and now_is("live", "pictureHeight") == (2, 856), (drawn.get("at"), props))
    check("without a new beginning", Car.says == [3] and len(Decoder.given) > n + 150 and Decoder.freed == 0, (Car.says, len(Decoder.given) - n))
    fingers = len(Car.fingers); Car.touch(1, (300, 600), (300, 600)); advance(3); press(3, 1); advance(300)
    Car.touch(1, *[(300, 520 + 8 * i) for i in range(40)]); advance(500)
    check("no touch there is passed on: the unit turns its pages with them", len(Car.fingers) == fingers and not Car.touches, Car.touches)
    place(4); advance(1000); check("nor in full view later", len(Car.fingers) == fingers, Car.touches)
    check("full view has the full size, and touches", drawn["at"] == place_of(10, 56, 748, 856) and drawn["part"] == (1, 1) and tap() and Car.says == [3], (drawn["at"], Car.says))
    Car.menu(0); place(3); advance(2000); Car.menu(Car.OTHER); check("after the reversing camera it comes back in the tile too", until(lambda: Car.says == [3, 3], 5000), Car.says)
    place(2); advance(1500); check("closed, the car has its screen back", props["live"] == 0 and Car.says[-1] == 6 and Decoder.freed == 1, Car.says)
    place(3); advance(1500); Car.menu(3); advance(600); place(3); n = len(Car.says); advance(6000)
    check("in the tile nothing is said against the unit's own CarPlay view", len(Car.says) == n, Car.says[n:])


def smalltile():
    connected(first_size=False); live((10, 56 + 188, 748, 480)); place(3); drawn.pop("at", None); advance(1000)
    check("a picture of the car's own size is there as a whole", drawn.get("at") == place_of(8, 320, 748, 480) and drawn["part"] == (1, 1), drawn)


def connecting():
    connected(first_size=False); Car.unplug(); advance(1500); place(4 if OLD else 3); press(2, 1); n = len(Car.says)
    Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); advance(2000)
    check("an iPhone that is still connecting is not asked for its screen yet, and the page says that it is coming", len(Car.says) == n and now_is("car", "live") == (2, 1), (Car.says, props))
    Car.put(Car.SESSION, 4); Car.first_word(); check("once it is connected, it is", until(lambda: props["live"] == 2, 6000) and Car.says[n:] == [3] and not Car.asked_menu, (Car.says, props))
    Car.unplug(); advance(1500); Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); advance(1000); Car.unplug(); advance(1000)
    check("unplugged meanwhile: nothing is asked", now_is("car", "live") == (1, 0) and Car.says[n:] == [3], (props, Car.says))
    n = len(Car.says); Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); advance(7000)
    check("one that never gets further is asked after five seconds", Car.says[n:n + 1] == [3], Car.says[n:])


def lateword():
    Car.word_after = 2500; connected(first_size=False); Car.unplug(); advance(1500); place(4); press(2, 1); n = len(Car.says)
    Car.connect(); advance(2500); check("connected, but the iPhone's first word has not come: it is not asked", len(Car.says) == n and props["live"] == 1, (Car.says, props))
    check("it is as soon as that has come, and the unit's own page is not", until(lambda: props["live"] == 2, 3000) and Car.says[n:] == [3] and not Car.asked_menu, (Car.says, props, Car.asked_menu))
    Car.word_after = 1e9; Car.unplug(); advance(1500); n = len(Car.says); Car.connect(); advance(4500); check("one whose word never comes", len(Car.says) == n)
    check("is asked after five seconds", until(lambda: props["live"] == 2, 3000), props)


def replug():
    connected(); live(); advance(2000); Car.put(Car.SCREEN + 0x1C, 0); Car.stop(); advance(500); Car.unplug(); advance(2000)
    check("the iPhone is unplugged, and the page does not want its picture", props["live"] == 0, props); n = len(Car.says)
    Car.word_after = 900; Car.connect(); advance(750); press(2, 1); advance(300)      # as in a car: the page asks 0.45 seconds after it has connected
    check("the page asks before the iPhone's first word: it waits", len(Car.says) == n and props["live"] == 1, (Car.says[n:], props))
    check("and has the picture after that", until(lambda: props["live"] == 2, 3000) and Car.says[n:] == [3] and not Car.asked_menu, (Car.says[n:], Car.asked_menu, props))


def sametime():
    """the camera at the very moment that the phone is asked: before, between and after all that take() does"""
    connected(); live(); advance(2000)
    for name, first in (("camera", 0), ("a dark screen", 4)):
        for ms in range(0, 24, 2):
            Car.menu(6 if Car.get(Car.STATUS) != 6 else 2); n = len(Car.says)      # the car takes the screen: half a second later the phone is asked again
            until(lambda: len(Car.says) > n, 3000); advance(ms); Car.menu(first); advance(1500)
            quiet = not Car.stream; Car.menu(3); advance(3000)
            check("%s %d ms after the phone was asked" % (name, ms), quiet and not Car.asked_menu and Car.stream and props["live"] == 2 and Car.get(Car.SCREEN + 0x1C) == 3, (quiet, Car.asked_menu, props, Car.says[n:]))
    def half(first, owner): Car.car_takes(owner); Car.event(lambda: Car.put(Car.STATUS, first))      # DiPO.exe has done what belongs to the word, and notes it after our write
    for name, does in (("the camera's word is written over", lambda: Car.said(0)), ("a dark screen's word", lambda: Car.said(4)), ("the camera's word comes just after", lambda: half(0, 2))):
        for after in (3, 6):
            Car.menu(6 if Car.get(Car.STATUS) != 6 else 2); Car.between.append(does); until(lambda: not Car.between, 3000); advance(1500); quiet = not Car.stream
            Car.menu(after); advance(3000)
            check("%s; then %d" % (name, after), quiet and not Car.asked_menu and Car.stream and props["live"] == 2 and Car.get(Car.SCREEN + 0x1C) == 3, (quiet, Car.asked_menu, props, Car.get(Car.STATUS)))
    check("that is noticed", the_log().count("at the same moment") == 6, the_log().count("at the same moment"))


def rival():
    owned.append("CarPlayCoreOwner"); start(); place(4); press(1, 1); press(2, 1); advance(3000)
    check("next to another app on this core nothing is touched", now_is("car", "size", "live") == (-3, 0, 0) and not Car.written and not Car.says, (props, Car.written))
    owned.clear(); running.append("Lysview.exe"); advance(5000)
    check("nor next to Lysview, which does not know of the name", props["car"] == -3 and not Car.written, props)
    running.remove("Lysview.exe"); check("once it is gone, all is as ever", until(lambda: props["car"] == 1 and picture_size() == Car.OURS, 6000), props)


def other():
    start(); place(4); advance(300); Car.connect(); press(1, 1); press(2, 1); advance(3000)
    check("the page is told its number, to be reported", props.get("sum") and "is another one: %x." % (props["sum"] & 0xFFFFFFFF) in the_log(), props)
    check("another DiPO.exe is not touched", now_is("car", "size", "live") == (-2, 0, 0) and not Car.written and not Car.says, (props, Car.written))

    spec = importlib.util.spec_from_file_location("read_dipo", os.path.join(ROOT, "tools", "read_dipo.py")); tool = importlib.util.module_from_spec(spec); spec.loader.exec_module(tool)
    code = tool.sum_of(tool.bare(Car.get(a), a) for a in range(tool.CODE, tool.CODE_END, 4)); got = [props.get(k, 0) & 0xFFFFFFFF for k in ("like", "moved", "ui", "code")]
    like = (0, 0, 0) if STORY == "othernone" else (0xD9E75D0D, -32 & 0xFFFFFFFF, 0) if OLD else (0x4971FD1F, (-48 if NEW else -32) & 0xFFFFFFFF, 0xBF120)      # _new: its places are 16 lower already
    check("and what a row for it needs", got == [*like, code], ([hex(g) for g in got], hex(code)))


def othernone():
    """another DiPO.exe, whose code does not have our places, wherever they are moved"""
    other()


def wrongplaces():
    start(); place(4); advance(300); Car.connect(); press(1, 1); press(2, 1); advance(3000)
    check("a DiPO.exe whose code does not use our places is not touched, though its sum is known", now_is("car", "size", "live") == (-2, 0, 0) and not Car.written and not Car.says and "it does not use %x" % Car.STREAM in the_log(), (props, Car.written))


def closed():
    start(); place(4); press(1, 1); press(2, 1); advance(3000)
    check("no way in", props["car"] == -1 and not Car.written, props)


def refused():
    start(); place(4); press(1, 1); advance(600)
    check("nothing can be written: said, and nothing more is tried", now_is("car", "size") == (-1, 0), props)
    Car.connect(); advance(700); press(2, 1); advance(3000); check("not by Show CarPlay either", not Car.says and props["live"] == 0)


def look_at(n):
    """the driver display beside what ffmpeg made of picture n, blurred to 16 x 12 dots of brightness: tests/data/map.txt"""
    at = Dim.shown(); s = Dim.screen(at); y = 40
    def light(x0, y0): b = [s[4 * ((y + y0 + j) * 640 + x0 + i):][:3] for j in range(0, 32, 4) for i in range(0, 40, 4)]; return sum((29 * p[0] + 150 * p[1] + 77 * p[2]) / 256 for p in b) / len(b)
    is_ = [light(x, r) for r in range(0, 384, 32) for x in range(0, 640, 40)]
    want = [int(v) for v in open(os.path.join(ROOT, "tests", "data", "map.txt")).read().splitlines()[n].split()]
    return max(abs(a - b) for a, b in zip(is_, want))


def map_on(rate, way=0, paired=1, **more):
    Dim.begin(); start(); place(4); advance(300); Dim.server(); advance(500)
    check("off: nothing of the unit is touched for a map", not Dim.led and u32(Dim.SERVER + 0x1C) == Dim.LIB + Dim.at["copy"] and Dim.room_at == Dim.ROOM and now_is("dim", "dimRate") == (0, 0), props)
    if way: press(5, way)
    press(4, rate); advance(600)
    check("on: it waits for the iPhone, and is in the library's server", now_is("dim", "dimRate") == (1, rate) and u32(Dim.SERVER + 0x1C) >= Dim.ROOM and u32(Dim.SERVER + 0x24) >= Dim.ROOM, props)
    Dim.connect(paired, **more); Car.connect()
    check("the code that was put there never left its own memory and the library's", not Dim.strayed, Dim.strayed[:5])
    screen = Dim.told["displays"][-1]
    check("the iPhone is told of a second screen, %d a second" % (15 if OLD else rate), len(Dim.told["displays"]) == 2 and (screen["widthPixels"], screen["heightPixels"], screen["maxFPS"], screen["features"]) == (640, 384, 15 if OLD else rate, 0), Dim.told)
    check("it is said to be the kind of screen whose stream is 111, as an adapter for CarPlay without a cable may go by that", screen.get("type") == 111, screen)
    check("with its safe area, inside it", (v := screen["viewAreas"][0]) and v["safeArea"]["originXPixels"] + v["safeArea"]["widthPixels"] <= 640 and v["safeArea"]["originYPixels"] + v["safeArea"]["heightPixels"] <= 384 and screen["initialViewArea"] == 0, screen)
    check("and may ask for a map", Dim.told["extendedFeatures"] == ["altScreen", "viewAreas"] and Dim.features["enabledFeatures"] == ["altScreen", "viewAreas"], (Dim.told, Dim.features))
    check("the stream it asks for has an answer, and the middle screen's is left to the library", Dim.answer.get("streams") == [{"type": 111, "dataPort": 7011}], Dim.answer)


def map():
    map_on(60, pictures=100); advance(1200); live()
    check("the map is on the driver display", until(lambda: props["dim"] == 5, 3000) and Dim.on_ours(), (props, hex(Dim.shown())))
    until(lambda: Dim.given == 100, 9000); advance(400)
    check("decoded on the processor: the last picture is on show, as ffmpeg has it", look_at(99) < 4, look_at(99))
    edges = Dim.screen(Dim.shown()); check("above and below it is black", not any(edges[i] for i in range(0, 640 * 40 * 4, 4)) and not any(edges[i] for i in range(640 * 424 * 4, len(edges), 4)))
    check("the car's own pictures were not drawn in", all(Dim.screen(a) == b"\x77" * (640 * 480 * 4) for a in Dim.CAR))
    FIRST, SECOND = (0, 1) if OLD else (0x220, 0x224); times = [t for t, a, _ in Dim.led if a == FIRST]
    if OLD: check("15 are drawn a second, never two within two of the display's pictures", len(times) >= 90 and min(b - a for a, b in zip(times[1:], times[2:])) >= 30, (len(times), min((b - a for a, b in zip(times, times[1:])), default=0)))
    else: check("up to 60 are drawn a second, never two within the display's own time", len(times) > 60 and min(b - a for a, b in zip(times, times[1:])) >= 15, (len(times), min((b - a for a, b in zip(times, times[1:])), default=0)))
    check("only the two addresses of the map's layer are written", {a for _, a, _ in Dim.led} == {FIRST, SECOND}, {hex(a) for _, a, _ in Dim.led})
    check("the iPhone is told once to show the map, and never asked for a whole picture", [c["type"] for c in Dim.commands] == ["showUI"], Dim.commands)
    check("nothing of the library's is left behind or let go too often", all(v[1] >= 0 for v in Dim.things.values()))
    check("the middle screen has its 60 a second all the while", re.search(r"\[speed\] a second: (59|60) came, (59|60) decoded, (59|60) drawn" if not OLD else r"\[speed\] a second: (59|60) came, \d+ decoded, (59|60) drawn", (advance(11000), the_log())[1]), the_log()[-900:])
    if not OLD: n = len(re.findall(r"\[video\] picture \d+, ", the_log())); check("only the first pictures of a stream have a line of their own in the log", 0 < n <= 6, n)      # two streams, three each. In a car it was one for each picture of the map, 88 % of the log
    check("the log says what the map takes", re.search(r"\[map\] a second: \d+ came, \d+ ready, \d+ drawn", the_log()), the_log()[-900:])
    press(4, 0); advance(500)
    check("off: the driver display is the car's again, as it was", Dim.untouched() and Dim.pieces == 0 and now_is("dim") == (0,), (hex(Dim.shown()), Dim.pieces, props))
    check("CarPlay goes on", props["live"] == 2)


def zooms(): return [c["params"].get("zoomDirection") for c in Dim.commands if c["type"] == "changeMapZoomLevel"]


def maplook():
    """what was chosen for the map in an earlier run counts from the first word on, and the zoom follows step by step"""
    put(HOME + "data\\map-look"); open(real(HOME + "data\\map-look"), "wb").write(bytes((0, 2, 1, 0xFD)))
    map_on(60, pictures=40); advance(1200); live(); screen = Dim.told["displays"][-1]
    check("a file of 0.8.3, which had no size: it is read, and the size is as ever", (screen["widthPhysical"], screen["heightPhysical"]) == (115, 69)); check("the page knows of it", now_is("mapCard", "mapArrival", "mapZoom") == (2, 1, -3) and not props.get("mapShow"), props)
    check("the address says so", screen["initialURL"] == "maps:/car/instrumentcluster?showETA=no&maneuverLayout=rightAligned", screen["initialURL"])
    until(lambda: props["dim"] == 5, 3000); at = now; advance(3000); check("the zoom waits until the map has been there for a while", zooms() == [], Dim.commands)
    check("then it goes three steps further away", until(lambda: len(zooms()) == 3, 9000) and zooms() == [1, 1, 1], zooms()); advance(4000); check("and no more", len(zooms()) == 3, zooms())
    check("of the map's screen, not the middle one", all(c["params"]["uuid"] == screen["uuid"] for c in Dim.commands), Dim.commands)
    Dim.alive = False; Car.unplug(); advance(1000); Dim.commands.clear(); Dim.server(); advance(200); Dim.connect(); Car.connect(); until(lambda: props["dim"] == 5, 6000)
    check("the next connection begins anew, so the steps do too", until(lambda: len(zooms()) == 3, 12000) and zooms() == [1, 1, 1], zooms())


def maplooklive():
    """chosen while the map is there"""
    map_on(60, pictures=40); advance(1200); live(); until(lambda: props["dim"] == 5, 3000); advance(9000)
    check("nothing chosen: as it always was, and no zoom", Dim.told["displays"][-1]["initialURL"] == "maps:/car/instrumentcluster?showETA=yes&maneuverLayout=topAligned" and [c["type"] for c in Dim.commands] == ["showUI"], (Dim.told, Dim.commands))
    def address(): advance(600); return Dim.commands[-1]["params"].get("url", "")
    press(7, 1); check("the map alone", address() == "maps:/car/instrumentcluster/map?showETA=yes&maneuverLayout=topAligned", Dim.commands[-1])
    press(7, 2); check("the next turn alone", address() == "maps:/car/instrumentcluster/instructioncard?showETA=yes", Dim.commands[-1])
    press(7, 0); press(8, 3); check("both, and the iPhone says where", address() == "maps:/car/instrumentcluster?showETA=yes", Dim.commands[-1])
    n = len(Dim.commands); press(8, 3); press(8, 4); press(7, -1); press(10, 6); advance(2000); check("the same again, and what there is not: nothing is said", len(Dim.commands) == n and now_is("mapShow", "mapCard") == (0, 3) and not props.get("mapZoom"), (Dim.commands[n:], props))
    press(10, 2); advance(3000); check("two steps closer, and the address is not said again", zooms() == [0, 0] and len(Dim.commands) == n + 2, Dim.commands[n:])
    press(10, -1); advance(4000); check("from there three further away", zooms() == [0, 0, 1, 1, 1], zooms())
    press(4, 0); advance(500); press(8, 1); press(4, 60); until(lambda: props["dim"] == 5, 3000); check("chosen while the map was off: said once it is on", address().endswith("leftAligned"), Dim.commands[-1])
    n = len(Dim.commands); press(11, 2); press(11, 3); advance(1500); check("the border is for the next connection: nothing is said now", len(Dim.commands) == n and props["mapSize"] == 2, (Dim.commands[n:], props))
    check("kept for the next start", open(real(HOME + "data\\map-look"), "rb").read() == bytes((0, 1, 0, 0xFF, 2)))
    check("the map goes on, and CarPlay too", now_is("dim", "live") == (5, 2) and Dim.on_ours(), props)
    def size(): s = Dim.told["displays"][-1]; v = s["viewAreas"][0]["safeArea"]; return s["widthPhysical"], s["heightPhysical"], s["widthPixels"], s["heightPixels"], v["originXPixels"], v["originYPixels"], v["widthPixels"], v["heightPixels"]
    was = size(); Dim.alive = False; Car.unplug(); advance(1000); Dim.server(); advance(200); Dim.connect(pictures=5); Car.connect()
    check("the next connection: a larger display with as many dots", was == (115, 69, 640, 384, 96, 16, 448, 352) and size() == (172, 103, 640, 384, 96, 4, 448, 364), (was, size()))


def mapnamed():
    """what an adapter says of itself is in the log, for quirks.c. Its name and its address are somebody's own, and are not"""
    Dim.says = {"model": "Test1,1", "osBuildVersion": 'a "b"\n', "sourceVersion": "9" * 60, "name": "Somebody's iPhone", "macAddress": "12:34:56:78:9A:BC"}
    map_on(60); advance(1200); live(); check("the map comes as ever", until(lambda: props["dim"] == 5, 3000), props)
    said = re.findall(r"\[device\] model.*", the_log())
    if OLD: check("a 3.0's library is not known well enough to ask: nothing is said, and nothing else is different", not said, said)
    else: check("said once: what cannot be read is left out, and so is what is too long", len(said) == 1 and 'model "Test1,1", build "a ?b??", version "": not one with quirks of its own' in said[0], said)
    check("the page has it too, and it stays when that is unplugged", (Car.unplug(), advance(2000)) and ('model "Test1,1"' in props.get("device", "")) == (not OLD), props)
    check("nothing of the owner's is in the log", "Somebody" not in the_log() and "12:34" not in the_log())


def mapunnamed():
    """a 3.2's library that differs only in the places for that: nothing is asked, and the map is there all the same"""
    Dim.says = {"model": "Test1,1"}; map_on(60); advance(1200); live(); check("the map comes as ever", until(lambda: props["dim"] == 5, 3000), props)
    check("no name", "[device]" not in the_log() and "what a phone says of itself cannot be read" in the_log(), the_log()[-600:])


def mapthreads():
    """the map is turned off and on: its threads leave nothing behind"""
    def turn(on): press(4, on); check("the map is " + ("on" if on else "off"), until(lambda: props["dim"] == (5 if on else 0), 4000), props); advance(600)
    map_on(60); advance(1200); live(); until(lambda: props["dim"] == 5, 3000); advance(500); n = sum(f == "thread" for f in files.values())
    for _ in range(4): turn(0); turn(60)
    left = sum(f == "thread" for f in files.values()); check("no handle more than before", left <= n, (n, left))


def mapchip():
    map_on(30, way=1); advance(1200)
    check("decoded by the video chip instead", until(lambda: props["dim"] == 5, 4000) and Decoder.use == "used", props)
    n = len(Dim.led); advance(2000); check("30 a second are drawn", 100 <= len(Dim.led) - n <= 130, len(Dim.led) - n)      # two addresses each
    Dim.alive = False; Car.unplug(); advance(1000)
    check("unplugged: the car has its display back", Dim.untouched() and now_is("dim") == (1,), props)
    Dim.server(); advance(200); Dim.connect(); Car.connect(); check("the next connection has the map again", until(lambda: props["dim"] == 5, 6000), props)


def mapcamera():
    """from the log of a car: after the camera all pictures of a second come at once, and the decoder needs up to 0.2 s for the first ones"""
    def jam(yes):
        if OLD: Plane.deaf = yes; yes or Plane.show()
        else: Decoder.delay = 390 * yes
    map_on(30); advance(1200); live(); check("the map is there", until(lambda: props["dim"] == 5, 3000), props); advance(4000)
    for wait in (2700, 6000):
        n = the_log().count("[ring] settings in"); Car.menu(0); advance(wait); Car.menu(3)
        back = until(lambda: the_log().count("[ring] settings in") > n, 6000); jam(True); advance(390); jam(False); advance(2000)
        check("the camera for %d ms, and its end with a jam: the map stays" % wait, back and "falls behind" not in the_log() and now_is("dim", "live") == (5, 2), (back, props, the_log()[-500:]))


def mapkeys():
    map_on(30, paired=0, pictures=20); advance(2500)
    check("an iPhone with the older kind of key", props["dim"] == 5 and look_at(19) < 4, (props, look_at(19)))


def mapslow():
    def slowly(yes):
        if OLD: Plane.deaf = yes; yes or Plane.show()        # what has come waits for the decoder
        else: Decoder.delay = 25 * yes
    map_on(30); advance(1200); live(); check("the map is there", until(lambda: props["dim"] == 5, 3000), props)
    advance(4000); slowly(True); then = now; behind = until(lambda: props["dim"] == -5, 3000); slowly(False); advance(100)
    check("the middle screen falls behind: the map goes, the car has its display back", behind and Dim.untouched(), props)
    check("before any of the middle screen's pictures is lost", "a picture is lost" not in the_log() and Car.says == [3], (Car.says, now - then))
    n = len(Dim.led); advance(3000); check("and it stays away, while CarPlay goes on", len(Dim.led) == n and now_is("dim", "live") == (-5, 2), props)
    slowly(True); until(lambda: "not decoded any more either" in the_log(), 1500); slowly(False); advance(2000)
    check("once more: it is not decoded any more either, and CarPlay goes on", "not decoded any more either" in the_log() and props["live"] == 2 and "a picture is lost" not in the_log(), the_log()[-600:])
    Dim.alive = False; Car.unplug(); advance(1000); Dim.server(); advance(200); Dim.connect(); Car.connect(); advance(1200); press(2, 1)
    check("the iPhone's next connection has it again", until(lambda: props["dim"] == 5, 6000), props)


def mapother():
    Dim.begin(); start(); place(4); Dim.server(); press(4, 30); advance(1500)
    check("another DipoClient.dll is not touched", now_is("dim") == (-3,) and Dim.room_at == Dim.ROOM and u32(Dim.SERVER + 0x1C) == Dim.LIB + Dim.at["copy"], props)


def mapdown():
    [put(HOME + "data\\" + f) for f in ("dim-60", "map-try", "map-try-2")]; Dim.begin(); start(); place(4); Dim.server(); advance(1500)
    check("the unit went down twice as the iPhone connected: the map is left off", now_is("dim") == (-1,) and Dim.room_at == Dim.ROOM and not os.path.exists(real(HOME + "data\\dim-60")), props)


def lose():
    """the app is behind by more than the ring has: the pictures in between are gone"""
    at = Dim.ROOM + bytes(uc.mem_read(Dim.ROOM, 8192)).index(Dim.settings) + 512; w32(at, u32(at) + 0x200000)
def lost_one(answers):
    map_on(60); advance(1200); live(); until(lambda: props["dim"] == 5, 3000); advance(1500)
    Dim.answers = answers; lose(); check("a picture of the map is gone: that is noticed", until(lambda: "a whole one is needed" in the_log(), 500), the_log()[-600:])
def asked_for(): return [c for c in Dim.commands if c["type"] == "forceKeyFrame"]


def mapback():
    lost_one("map")
    check("the map comes back, without a new connection", until(lambda: props["dim"] == 5 and Dim.on_ours(), 4000), props); advance(300)
    check("asked once, and for the map's screen", asked_for() == [{"type": "forceKeyFrame", "params": {"uuid": Dim.told["displays"][-1]["uuid"]}}] and "a whole picture came" in the_log(), Dim.commands)
    check("the code that asks never left its own memory and the library's", not Dim.strayed, Dim.strayed[:5])
    advance(1500); lose(); check("and a second time", until(lambda: len(asked_for()) == 2, 5000) and (advance(500), props["dim"])[1] == 5, (props, Dim.commands))
    check("CarPlay goes on, and nothing is left behind", props["live"] == 2 and "a picture is lost" not in the_log() and not os.path.exists(real(HOME + "data\\key-try")), props)
    lose(); advance(50); Dim.alive = False; Car.unplug(); n = len(asked_for()); advance(5000); check("an iPhone that is gone is not asked", len(asked_for()) == n, asked_for())


def mapwrong():
    lost_one("middle")
    check("a picture of the middle screen comes instead: it says to connect again", until(lambda: props["dim"] == 2, 4000) and "of the middle screen instead" in the_log(), props)
    advance(8000); check("it was asked once, and never again", len(asked_for()) == 1, len(asked_for()))
    check("the car has its display back, and CarPlay goes on", Dim.untouched() and props["live"] == 2, props)


def mapdeaf():
    lost_one("nothing")
    check("no whole picture comes: it says to connect again", until(lambda: props["dim"] == 2, 9000), props)
    advance(8000); check("it was asked three times, and no more", len(asked_for()) == 3 and props["live"] == 2, len(asked_for()))
    Dim.answers = "map"; Dim.alive = False; Car.unplug(); advance(1000); Dim.server(); advance(200); Dim.connect(); Car.connect()
    check("the next connection has the map again", until(lambda: props["dim"] == 5, 6000), props)


# the map's connection ends while CarPlay runs: the log says how, and when
def map_ends(what, how, does):
    n = len(the_log()); then = now; does(); advance(500)
    said = re.findall(r"\[map\] its connection ended at (\d+)\.(\d{3}): (.*)", the_log()[n:])
    check(what, len(said) == 1 and re.search(how, said[0][2]) and -1 <= int(said[0][0]) * 1000 + int(said[0][1]) - then <= 260, (said, then))
    check("the car has its display back, and CarPlay goes on", Dim.untouched() and props["live"] == 2, props)


def map_again():
    Dim.alive = False; Dim.broken = 0; Dim.sent.clear(); Car.unplug(); advance(1000); Dim.server(); advance(200); Dim.connect(); Car.connect(); advance(1200); press(2, 1)
    check("the next connection has the map", until(lambda: props["dim"] == 5 and props["live"] == 2, 6000), props); advance(500)


def map_breaks(error=0, part=b""): Dim.sent.clear(); part and Dim.sent.append(part); Dim.broken = error; Dim.alive = False


def mapended():
    """the iPhone, the network or the next connection ends it"""
    map_on(30); advance(1200); live(); check("the map is there", until(lambda: props["dim"] == 5, 3000), props); advance(500)
    check("nothing is said of an end before there is one", "its connection ended" not in the_log())
    n = len(the_log()); Car.unplug(); advance(1000); Dim.server(); advance(200); Dim.connect(); Car.connect(); advance(1200); press(2, 1)
    check("an iPhone that connects anew, with the old connection still open: that one is ours to close", until(lambda: props["dim"] == 5 and props["live"] == 2, 6000) and len(re.findall(r"its connection ended at \S+ we closed it, as the iPhone asked for the next one", the_log()[n:])) == 1, the_log()[n:][-700:]); advance(500)
    map_ends("the iPhone closes it", r"^the iPhone has closed it, 0 bytes of a piece had come", map_breaks); map_again()
    map_ends("the network breaks off", r"^the network's error 10054, 0 bytes of a piece had come", lambda: map_breaks(10054))


def mapbroken():
    """it ends in the middle of a piece, or with one that is not as it can be"""
    map_on(30); advance(1200); live(); check("the map is there", until(lambda: props["dim"] == 5, 3000), props); advance(500)
    map_ends("in the middle of a piece", r"^the network's error 10053, 40 bytes of a piece had come", lambda: map_breaks(10053, b"\1" * 40)); map_again()
    map_ends("a piece that does not fit", r"^we closed it: a piece of 9437184 bytes, of kind 0", lambda: Dim.sent.insert(0, struct.pack("<IB", 9 << 20, 0) + b"\0" * 123)); map_again()
    map_ends("a picture whose signature is wrong", r"^we closed it: a picture could not be opened", lambda: Dim.sent.append(struct.pack("<IB", 48, 0) + b"\0" * 123 + b"x" * 48)) if Dim.sealed else None


def maptaken():
    map_on(30); advance(1200); until(lambda: props["dim"] == 5, 3000); advance(500)
    slowest = 0
    if OLD:                                                # its driver has to be asked, and a car that insists gets its layer
        for i in range(5):
            Dim.lead_to(*Dim.CAR); then = now
            while Dim.shown() in Dim.CAR and now - then < 1000: advance(5)
            slowest = max(slowest, now - then); advance(300)
        check("the car takes its layer back: each time it is ours again soon", slowest <= 130 and props["dim"] == 5, slowest)
        Dim.lead_to(*Dim.CAR); advance(500); check("the sixth time within a minute it can have it, as it was", Dim.untouched(), hex(Dim.shown())); return
    for i in range(130):
        Dim.lead_to(*Dim.CAR); then = now
        while Dim.shown() in Dim.CAR and now - then < 500: advance(5)
        slowest = max(slowest, now - then); advance(150)
    check("the car takes its layer back, again and again: each time it is ours within a moment", slowest <= 20 and props["dim"] == 5, slowest)
    check("which the log says, but not every time", 5 <= len(re.findall("the car has set the layer up again", the_log())) <= 12, len(re.findall("the car has set the layer up again", the_log())))
    check("the car's own pictures were not drawn in", all(Dim.screen(a) == b"\x77" * (640 * 480 * 4) for a in Dim.CAR))
    Car.put(0xD03B0, 0x206000); Car.put(0x206008, 1); advance(300); check("the iPhone guides a route", now_is("route") == (1,), props)
    Car.put(0x206008, 2); advance(300); check("the car's own navigation has taken over", now_is("route") == (2,) and "guided by the car's own navigation" in the_log(), props)
    press(4, 0); advance(500); check("off: the display is as it was", Dim.untouched(), hex(Dim.shown()))


def maptries():
    put(HOME + "data\\key-try"); put(HOME + "data\\dim-60"); Dim.begin(); start(); place(4); Dim.server(); advance(1000)
    check("the last start ended while it asked for a whole picture: noted, so it does not ask", os.path.exists(real(HOME + "data\\key-bad")) and not os.path.exists(real(HOME + "data\\key-try")))
    check("it is remembered from the last start", now_is("dim", "dimRate") == (1, 60) and u32(Dim.SERVER + 0x1C) >= Dim.ROOM, props)
    for _ in range(5):
        if OLD: Dim.session(0)
        if len(Dim.info()["displays"]) < 2: break
        advance(6000)
    check("an iPhone that never gets connected with it: turned off by itself", now_is("dim") == (-1,) and len(Dim.info()["displays"]) == 1, props)


def mapflaps():
    """a wireless adapter that keeps losing the iPhone: the map comes each time, and is not to be turned off for good, for the cable too"""
    put(HOME + "data\\dim-60"); Dim.begin(); start(); place(4); Dim.server(); advance(1000)
    for n in range(6):
        Dim.connect(pictures=5); Car.connect()
        check("connection %d: the map comes" % (n + 1), until(lambda: props["dim"] == 5 and Dim.on_ours(), 8000), (props, the_log()[-600:]))
        advance(3000); Dim.alive = False; Car.unplug(); advance(4000); Dim.server(); advance(200)
    check("it is still on, and is at the next start", props["dim"] > 0 and os.path.exists(real(HOME + "data\\dim-60")), props)


def mapover():
    """a 3.0: the session ends while something for the iPhone waits in the library's queue"""
    map_on(60); advance(1500); live(); until(lambda: props["dim"] == 5, 3000); advance(500); check("told once to show the map, from the library's own queue", [c["type"] for c in Dim.commands] == ["showUI"], Dim.commands)
    Dim.lag = 700; lose(); check("a whole picture is wanted", until(lambda: "is asked for a whole picture" in the_log(), 4000)); advance(300)
    n = len(Dim.commands); Dim.over(); Dim.alive = False; Car.unplug(); advance(2000)
    check("the session is over before its turn comes: nothing is sent, and the car has its display back", len(Dim.commands) == n and Dim.untouched(), (Dim.commands[n:], props))
    Dim.lag = 0; Dim.server(); advance(200); Dim.connect(); Car.connect(); check("the next connection has the map again", until(lambda: props["dim"] == 5, 6000) and Dim.on_ours(), props)
    check("and the queue is kept once, not twice", u32(Dim.QUEUE + 4) == 2, u32(Dim.QUEUE + 4))


def mapforced():
    """a 3.0: the last start was ended by force while the layer was led to its pictures"""
    Dim.begin(); at = Dim.SPARE[1]; was = Dim.CAR; Dim.lead_to(at, at); w32(at + 1228800, 0x4E4F5445, *was, was[0] ^ was[1])
    put(HOME + "data\\dim-60"); start(); place(4); advance(300); Dim.server(); advance(500); Dim.connect(); Car.connect()
    check("the car's own map is given back first, then ours is there", until(lambda: props["dim"] == 5 and Dim.on_ours(), 5000) and (advance(500), "ended while the layer was led aside" in the_log())[1], (props, the_log()[-900:]))
    press(4, 0); advance(500); check("off: the layer is the car's", Dim.reg == Dim.before, hex(Dim.shown()))


def mapnospare():
    """a 3.0 that needs all its layers: memory from the unit's library"""
    Dim.begin(); Dim.reg[0x273] = 0x71; Dim.before = dict(Dim.reg); put(HOME + "data\\dim-60"); start(); place(4); advance(300); Dim.server(); advance(500); Dim.connect(); Car.connect()
    check("the map is there, in memory of its own", until(lambda: props["dim"] == 5 and Dim.shown() in (Dim.PIECE, Dim.PIECE + 0x12D000), 5000) and Dim.pieces == 1, (props, hex(Dim.shown())))
    press(4, 0); advance(500); check("off: all is given back", Dim.untouched() and Dim.pieces == 0, (hex(Dim.shown()), Dim.pieces))


def mapneeds():
    """a 3.0: the car wants the layer whose memory we have"""
    map_on(60); advance(1200); check("the map is there", until(lambda: props["dim"] == 5 and Dim.on_ours(), 3000)); Dim.reg[0x273] = 0x71; Dim.before[0x273] = 0x71; advance(400)
    check("it is given back at once, as it was", Dim.untouched(), hex(Dim.shown()))


def page_asks(): until(lambda: props["car"] == 2, 3000); advance(450); press(2, 1)      # as the app's page does it, by itself
def comes(name):
    """the one that connects is shown in full view, and the car's own CarPlay page is not called up, which would end this app"""
    check(name + ": the menu is not asked to switch", until(lambda: props["live"] == 2 and "at" in drawn, 5000) and not Car.asked_menu, (props, Car.asked_menu, drawn))
    check(name + ": the picture is in its place, in the full size", drawn.get("at") == place_of(10, 56, 748, 856) and now_is("live", "pictureHeight") == (2, 856), (drawn, props))
def pulled(runs=False):
    """unplugged. In a car the screen goes first, and the page's wish ends with that: it asks again when the next one has come. runs: the stream goes on until the phone is gone, as in three of nine times there"""
    Car.put(Car.SCREEN + 0x1C, 0); runs or Car.stop(); advance(250); Car.unplug(); advance(2000); drawn.pop("at", None); Car.asked_menu.clear(); Car.asked_phone.clear(); return len(Car.says)


def secondword():
    """an iPhone says once more that the car has the screen, after it was asked and before it takes it. Its taking the screen is no news all the same: the menu would switch to the car's own CarPlay page, and this app be ended"""
    connected(); live(); advance(1000)
    for after in (1, 44, 150, 285):
        pulled(); Car.once_more_after = after; Car.connect(); page_asks(); comes("%d ms after it was asked" % after); check("it was asked once", len(Car.asked_phone) == 1, Car.asked_phone); advance(1000)
    Car.once_more_after = None; pulled(); Car.connect(); page_asks(); until(lambda: Car.asked_phone, 3000); advance(30)
    w32(Car.QUEUE + 20, 0, 2); Car.car_takes(0); advance(30); check("the menu says something else at that moment, and the car takes the screen: that stays noted", Car.get(Car.SCREEN + 0x1C) == 0, Car.get(Car.SCREEN + 0x1C))
    Car.put(Car.STATUS, 2); advance(200); check("also when its word is noted", Car.get(Car.SCREEN + 0x1C) == 0 and Car.get(Car.STATUS) == 2, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS)))
    for after in (1, 17, 38):
        pulled(); Car.connect(); page_asks(); until(lambda: Car.asked_phone, 3000); advance(after); soon_done.clear(); Car.hum(); Car.unplug(); advance(1000)
        check("unplugged %d ms after it was asked: nothing stays noted" % after, Car.get(Car.SCREEN + 0x1C) == 0, Car.get(Car.SCREEN + 0x1C))


def not_asked(n): return Car.says[n:] == [3] and not Car.asked_phone      # DiPO.exe is told that CarPlay is on the screen, but asks the phone for nothing
def who_has(): return Car.stream, Car.get(Car.SCREEN + 0x1C), props["live"]
KEEPS = (True, 3, 0)                                                          # an adapter has the screen, though nobody shows its picture
def unasked():
    """an adapter for CarPlay without a cable in the iPhone's place, which does not wait to be asked for its screen. That was news: the menu switched to the car's own CarPlay page, and this app was ended"""
    connected(); live(); advance(1000); n = pulled()
    check("the iPhone is gone, and the app is in full view", now_is("car", "live") == (1, 0) and Car.get(Car.SCREEN + 0x1C) == 0, props)
    Car.unasked(); page_asks(); comes("it takes the screen by itself")
    check("the phone was not asked for that", not_asked(n), (Car.says[n:], Car.asked_phone)); m = the_log().count("once more:")
    advance(15000); check("the picture stays, from the stream's first one on", props["live"] == 2 and Car.stream and the_log().count("once more:") == m, (props, the_log()[-900:]))
    check("fingers go to the right place", tap(), Car.touches)
    n = pulled(); check("unplugged: the screen is noted as the car's", Car.get(Car.SCREEN + 0x1C) == 0 and props["live"] == 0, (Car.get(Car.SCREEN + 0x1C), props))
    for ms in (60, 120, 230, 600): Car.unasked(after=ms); page_asks(); comes("%d ms after it has connected" % ms); n = pulled()
    Car.connect(); place(2); press(2, 0); advance(600); Car.mem[Car.ASK_NOT] = 0; m = len(Car.sent); Car.menu(3); advance(4000)
    check("the car's own page has had a stream meanwhile", Car.stream and len(Car.sent) > m + 60, len(Car.sent) - m)
    Car.menu(Car.OTHER); advance(500); n = pulled(); place(4); press(2, 1); advance(600)
    Car.unasked(); page_asks(); comes("after that"); check("and the phone was not asked for it either", not_asked(n), (Car.says[n:], Car.asked_phone))


def unaskedquick():
    """the moment in which it is connecting (3) is short, or falls between two looks. And the page has asked long ago"""
    connected(); live(); advance(1000)
    for lasts, after, first in ((40, 60, None), (0, 120, None), (0, 60, 20), (284, 120, 0), (0, 120, 60)):
        n = pulled(); Car.unasked(first, after, lasts); page_asks(); comes("connecting for %d ms, %d until it takes the screen" % (lasts, after)); check("and the phone was not asked", not_asked(n), (Car.says[n:], Car.asked_phone)); advance(1000)
    for ms in (0, 130, 1900): pulled(); press(2, 1); advance(300); Car.unasked(after=max(ms, 120), lasts=40); comes("the page has asked before it came, %d ms" % ms); advance(1000)


def unaskedfirst():
    """it is the first that connects after the unit's start. DiPO.exe starts its thread for touches as it notes "CarPlay" for the first time, and only then leaves the phone its screen while the car shows a popup"""
    start(); place(4); press(2, 1); advance(900)
    for name in ("the first one", "the next one"):
        n = pulled(); Car.unasked(); page_asks(); comes(name); advance(1000)
        check(name + ": a tap arrives, and the phone was not asked", tap() and not_asked(n), (Car.touches, Car.asked_phone, Car.says[n:]))
        check(name + ": what the menu says next is news again", Car.get(Car.STATUS) == Car.OTHER, Car.get(Car.STATUS))
        m = len(Car.sent); Car.menu(5); advance(1500); check(name + ": a popup of the car leaves the picture alone", Car.stream and props["live"] == 2 and len(Car.sent) > m + 20 and Car.get(Car.SCREEN + 0x1C) == 3, (Car.stream, props, len(Car.sent) - m))
        Car.menu(Car.OTHER); advance(1500); check(name + ": and after it the picture is there", Car.stream and props["live"] == 2 and Car.get(Car.SCREEN + 0x1C) == 3, (Car.stream, props, Car.get(Car.SCREEN + 0x1C))); check(name + ": as are touches", tap(), Car.touches)
    pulled(); Car.unasked(); page_asks(); comes("once more"); Car.menu(0); advance(1500); check("the camera takes the screen all the same", not Car.stream and Car.get(Car.SCREEN + 0x1C) == 2, (Car.stream, Car.get(Car.SCREEN + 0x1C)))
    Car.menu(3); advance(3000); check("and the picture is there after it, with touches", props["live"] == 2 and Car.stream and not Car.asked_menu and tap(), (props, Car.stream, Car.asked_menu, Car.touches))


def unaskedtile():
    """as the app's page does it: opened with nothing plugged in, it waits in its tile, and goes to full view 0.4 seconds after something has connected"""
    connected(); live(); advance(1000)
    def opened(): n = pulled(); place(3); press(2, 1); advance(800); return n
    def to_full(): until(lambda: props["car"] == 2, 3000); advance(400); place(4); advance(600)      # until the picture is drawn in the new place, and touches fit it
    for ms in (60, 120, 230):
        name = "%d ms after it has connected" % ms; n = opened(); Car.unasked(after=ms); to_full(); comes(name)
        check(name + ": the phone was not asked, and a tap arrives", not_asked(n) and tap(), (Car.says[n:], Car.asked_phone, Car.touches))
    n = opened(); Car.connect(); to_full(); comes("an iPhone"); check("which is asked once, as ever", Car.says[n:] == [3] and len(Car.asked_phone) == 1, (Car.says[n:], Car.asked_phone))
    n = opened(); Car.unasked(); check("the page stays in its tile: the picture is there, and the menu is not asked to switch", until(lambda: props["live"] == 2 and "at" in drawn, 5000) and not_asked(n) and not Car.asked_menu, (props, Car.asked_menu, Car.says[n:]))
    advance(4000); check("and it stays", props["live"] == 2 and Car.stream and not Car.asked_menu, (props, Car.stream, Car.asked_menu))
    opened(); Car.unasked(); advance(900); place(2); press(2, 0); advance(3000)
    check("the tile goes before it connects: it has the car's own page then, as without this app", len(Car.asked_menu) == 1 and Car.stream and Car.get(Car.SCREEN + 0x1C) == 3, (Car.asked_menu, Car.stream, Car.get(Car.SCREEN + 0x1C)))


def unaskedopen():
    """after the car's own CarPlay the adapter is unplugged, this app is opened, and only then the adapter is plugged in again: it has the full size"""
    put(HOME + "data\\theirs"); start(); press(2, 1); advance(1500); Car.unasked(); until(lambda: props["car"] == 2, 5000); advance(400); place(4); advance(600)
    comes("it takes the screen while the app waits in its tile"); check("and was told the full size", Car.size == (748, 856), Car.size)


def unaskedlate():
    """one that says first, as an iPhone does, that the car has the screen, and takes it then"""
    connected(); live(); advance(1000); pulled()
    for ms in (80, 130, 300, 700, 1000): Car.unasked(first=60, after=ms); page_asks(); comes("%d ms after it has connected" % ms); pulled()
    Car.connect(); n = len(Car.says); page_asks(); comes("an iPhone after that"); check("which is asked once, as ever", Car.says[n:] == [3], Car.says[n:])


def unaskedbusy():
    """DiPO.exe cannot be called when the phone is to be asked: the screen does not stay noted as the phone's, or the car's own page would be black after that"""
    connected(); live(); advance(1000); pulled(); Car.connect(); page_asks(); check("it is noted so while the iPhone connects", Car.get(Car.SCREEN + 0x1C) == 3)
    Car.answers = False; w32(Car.QUEUE + 16, 2); check("no answer: said, and the screen is the car's", until(lambda: props["live"] == -2, 30000) and Car.get(Car.SCREEN + 0x1C) == 0, (props, Car.get(Car.SCREEN + 0x1C)))
    advance(6000); check("and that stays", Car.get(Car.SCREEN + 0x1C) == 0, Car.get(Car.SCREEN + 0x1C))


def unaskedleft():
    """full view is left while it connects, or before the page has asked for its picture. It keeps the screen then, and the car's own page has the picture as soon as it is opened"""
    connected(); live(); advance(1000)
    pulled(); place(4); press(2, 1); Car.unasked(); advance(900); place(2); press(2, 0); advance(3000)
    check("before it connects: it has the car's own page then, as without this app", len(Car.asked_menu) == 1 and Car.stream and Car.get(Car.SCREEN + 0x1C) == 3, (Car.asked_menu, Car.stream, Car.get(Car.SCREEN + 0x1C)))
    for ms, name in ((1900, "while it connects"), (2030, "just before it takes the screen"), (2130, "just after that"), (2300, "as its stream begins"), (2700, "a moment later")):
        Car.menu(Car.OTHER); Car.unplug(); place(4); advance(700); Car.connect(); advance(1200); live(); advance(1000); pulled(); Car.unasked(); advance(ms - 100); place(2); press(2, 0); advance(3000)
        check(name + ": it keeps the screen, though nobody shows the picture, and nothing is opened", who_has() == KEEPS and not Car.asked_menu, (who_has(), Car.asked_menu))
        Car.menu(3); advance(3000); check(name + ": and the car's own page has it when it is opened", Car.stream and Car.get(Car.SCREEN + 0x1C) == 3, who_has())
    Car.menu(Car.OTHER); Car.unplug(); place(4); advance(700); Car.connect(); advance(1200); live(); advance(1000); pulled(); Car.unasked(); advance(2500); check("the page does not ask for it: it is waited for", Car.stream and not Car.asked_menu)
    advance(4000); check("not for ever: it is known as an adapter then, and keeps the screen", who_has() == KEEPS and not Car.asked_menu, (who_has(), Car.asked_menu)); live()


def lets_go(takes=500, ends=0):
    """an adapter shows a picture of its own until its iPhone is there. Then it lets go of the screen, and takes it again for the iPhone's: 0.3 to 1.2 s later in the logs of a car, where the old stream was over at once or a moment later"""
    drawn.pop("at", None); Car.put(Car.SCREEN + 0x1C, 0)
    if ends: soon_done.append((now + ends, Car.stop))
    else: Car.stop()
    if takes is not None: soon_done.append((now + takes, Car.phone_takes))
def unaskedagain():
    """the adapter's own picture is there, then its iPhone comes"""
    connected(); live(); advance(1000)
    for i, (stays, takes, ends) in enumerate(((2020, 250, 0), (3700, 150, 60), (3770, 484, 30), (300, 812, 0), (25000, 1166, 100))):      # the first one that is unplugged is an iPhone, the others are adapters
        name = "after %d ms, for %d ms" % (stays, takes); n = pulled(runs=i < 2)
        check("unplugged%s: the screen is the car's" % (", and the stream ends last" if i < 2 else ""), now_is("car", "live") == (1, 0) and Car.get(Car.SCREEN + 0x1C) == 0 and Car.says[n - 1:] == [3], (props, Car.get(Car.SCREEN + 0x1C), Car.says)); Car.unasked(); page_asks(); comes("its own picture"); advance(stays); m = the_log().count("once more:"); lets_go(takes, ends)
        advance(100); comes(name); check(name + ": and is drawn again", until(lambda: "at" in drawn and Car.stream, 3000), drawn); advance(300)
        check(name + ": the phone was not asked", Car.says[n:] == [3, 3] and not Car.asked_phone, (Car.says[n:], Car.asked_phone)); advance(4000)
        check(name + ": the picture stays, and a tap arrives", props["live"] == 2 and Car.stream and tap() and the_log().count("once more:") == m, (props, Car.stream, Car.touches))
    lets_go(); advance(1500); comes("and once more"); place(3); lets_go(); advance(1500); check("in the tile too", until(lambda: props["live"] == 2 and Car.stream and "at" in drawn, 5000) and not Car.asked_menu, (props, Car.asked_menu)); place(4); advance(600)
    for i in range(5): lets_go(484); advance(1000); check("five times in a row", props["live"] == 2 and Car.stream and not Car.asked_menu, (i, props, Car.stream, Car.asked_menu))
    lets_go(None); advance(3000); check("nobody comes: it is waited for", props["live"] == 2 and not Car.stream and not Car.asked_phone, (props, Car.asked_phone))
    advance(3000); check("but not for ever: the screen is the car's, and there is a button", props["live"] == 0 and Car.get(Car.SCREEN + 0x1C) == 0 and not Car.asked_phone, (props, Car.get(Car.SCREEN + 0x1C), Car.asked_phone))
    n = len(Car.says); press(2, 1); comes("the button"); check("which asks the phone", Car.says[n:] == [3] and len(Car.asked_phone) == 1, (Car.says[n:], Car.asked_phone))


def unaskedthere():
    """the adapter had connected before this app was opened, and its iPhone comes only now"""
    start(); place(4); Car.unasked(); advance(4000); Car.menu(3); advance(500); Car.menu(Car.OTHER); advance(500); Car.asked_menu.clear(); press(2, 1); comes("asked, as an iPhone"); Car.asked_phone.clear()
    advance(3000); lets_go(); advance(1500); comes("its iPhone's picture"); check("the phone was not asked for that", Car.stream and not Car.asked_phone, Car.asked_phone)
    advance(3000); lets_go(350, 60); advance(1500); comes("and once more"); check("and is there", Car.stream, who_has())


def unaskedaway():
    """something else happens while the adapter's next picture is waited for"""
    connected(); live(); advance(1000)
    def there(): Car.menu(Car.OTHER); pulled(); place(4); press(2, 1); advance(700); Car.unasked(); page_asks(); comes("its own picture"); advance(2500)
    there(); lets_go(None); advance(200); Car.unplug(); advance(300); check("it is unplugged: the screen is the car's", now_is("car", "live") == (1, 0) and Car.get(Car.SCREEN + 0x1C) == 0, (props, Car.get(Car.SCREEN + 0x1C)))
    Car.insists = 520
    for ms in (20, 100, 380, 450):                           # and the unit takes 100 for that: with the last one it has just taken the screen again, and does so once more
        there(); lets_go(500); advance(ms); place(2); press(2, 0); advance(3000)
        check("the page goes after %d ms: it keeps the screen, though nobody shows the picture, and nothing is opened" % ms, not Car.asked_menu and who_has() == KEEPS, (Car.asked_menu, who_has()))
    for ms in (20, 100, 480, 510):
        there(); lets_go(500); advance(ms); Car.menu(3); advance(10); place(2); press(2, 0); advance(3500)
        check("the car's own page is opened after %d ms: it has the picture" % ms, who_has() == KEEPS, who_has())
    Car.insists = None; there(); place(2); press(2, 0); advance(7000); check("the page goes, and it does not take the screen again: that is the car's", who_has() == (False, 0, 0) and not Car.asked_menu, (who_has(), Car.asked_menu))
    there(); lets_go(None); advance(200); Car.menu(0); advance(2000); check("the camera comes: it has the screen", Car.get(Car.SCREEN + 0x1C) == 2, who_has()); Car.menu(3); advance(3000); check("and after it the picture is there, asked for as ever", props["live"] == 2 and Car.stream and not Car.asked_menu, (who_has(), Car.asked_menu))
    there(); lets_go(None); advance(400); place(2); press(2, 0); advance(600); place(4); press(2, 1); check("the page has gone and is there again: it does not wait for that any more, but asks", until(lambda: props["live"] == 2 and Car.stream, 3000) and len(Car.asked_phone) == 1, (props, Car.asked_phone))


def unaskedown():
    """the car's own CarPlay page is opened while an iPhone connects: it has its picture, though the screen was noted as the phone's. The menu's word for it comes just before this page has gone, or just after"""
    connected(); live(); advance(1000); bad = []
    for where, before, times in ((4, 10, sorted({*range(250, 2000, 50), *range(440, 480, 2)})), (4, -2, range(250, 1150, 25)), (4, -12, range(262, 1150, 50)),      # an iPhone's first word comes at 470
                                 (3, 10, range(250, 1400, 50)), (3, -2, range(262, 1150, 50)), (3, -12, range(275, 1150, 100))):      # and from the tile
        for ms in times:
            pulled(); place(where); press(2, 1); advance(300); Car.connect(); advance(150); Car.put(Car.SESSION, 3); advance(ms - 150 - 110)
            if before > 0: Car.menu(3); advance(before)
            place(2); press(2, 0)
            if before < 0: advance(-before); Car.menu(3)
            advance(3500)
            if who_has() != KEEPS: bad.append((where, before, ms, who_has()))
            Car.menu(Car.OTHER); advance(700)
    check("whenever that is", not bad, bad)


def adapter_there(known=True):
    """an adapter shows its iPhone's picture in full view. Not known: it had connected before this app was opened, and was asked like an iPhone"""
    pulled(); place(4); press(2, 1); advance(700)
    if known: Car.unasked(); page_asks(); comes("an adapter"); advance(2500); return
    press(2, 0); place(2); Car.unasked(); advance(2500); Car.menu(3); advance(1500); insists, Car.insists = Car.insists, None; Car.menu(Car.OTHER); advance(700); Car.insists = insists
    Car.asked_menu.clear(); place(4); press(2, 1); comes("an adapter that was there before"); advance(2500)
def shuts(way=0):
    """this app is closed on the home screen. The page's word for it comes with its new place, just before or just after"""
    if way == 0: place(3); advance(1500); place(2); press(2, 0)
    elif way == 1: place(3); advance(1500); press(2, 0); place(2)
    elif way == 2: press(2, 0); place(2)
    else: place(2); press(2, 0)
def is_quiet(name): check(name + ": the menu is not asked to switch to the car's own page", not Car.asked_menu, (Car.asked_menu, Car.says[-4:], who_has()))
def opens_again(name, within=4500):
    """as the app's page does it: it asks half a second after it is on the screen, unless there is a picture"""
    drawn.pop("at", None); then = now; place(3); advance(400); place(4)
    if props["live"] < 1: press(2, 1)
    check(name + ": the picture is there again, in full", until(lambda: props["live"] == 2 and drawn.get("at") == place_of(10, 56 + (856 - Car.size[1]) // 2, 748, Car.size[1]), within), (props, drawn, Car.says[-4:], now - then)); is_quiet(name)
def unaskedshut(known=True):
    """this app is closed, and the car takes the screen. The adapter takes it again by itself half a second after that: the menu switched to the car's own CarPlay page then, and this app was ended. In a car, both times that it was closed on the home screen"""
    connected(); live(); advance(1000)
    for i, after in enumerate((520, 550, 300, 400, 480, 700)):
        Car.insists = after; adapter_there(known); shuts(i % 4); advance(4000); name = "closed, and it takes the screen again after %d ms" % after
        is_quiet(name); check(name + ": it has the screen, and nobody else knows better", who_has() == KEEPS, who_has())
        check(name + ": and the unit's player gets none of the large pictures", Car.size == Car.OURS[:2] and Car.played == 0 and Car.player == "waits" and Car.lost == 0, (Car.size, Car.played, Car.player, Car.lost))
        opens_again(name + ". Opened again"); advance(1500); check("with touches", tap(), Car.touches)
        for j in range(3): shuts(3 - i % 4); advance((600, 1700, 9000)[j]); opens_again("and once more, after %d ms" % (600, 1700, 9000)[j]); advance(1000)
def unaskedshutold():
    """the same with one that was there before this app: nothing is known of it"""
    unaskedshut(False)


def unaskedshutown():
    """the car's own CarPlay page is opened after this app was closed. With the car's size it shows the picture, as its player has read along"""
    put(HOME + "data\\theirs"); start(); Car.insists = 520
    for known in (True, False):
        for ms in (100, 300, 700, 900, 1100, 1300, 1600, 2000, 2600, 5000):
            Car.unplug(); place(2); advance(1500); Car.menu(3); advance(1500); Car.menu(Car.OTHER); advance(1000)      # the car's own page was the last one: it has the car's size
            Car.unasked(); advance(3000); Car.menu(3); advance(500); insists, Car.insists = Car.insists, None; Car.menu(Car.OTHER); advance(700); Car.insists = insists; Car.asked_menu.clear()
            place(4); press(2, 1); check("shown here, small", until(lambda: props["live"] == 2, 5000) and Car.size == Car.UNIT[:2], (props, Car.size))
            if known: shuts(3); advance(3000); opens_again("it is known now")
            advance(1000); shuts(3); advance(ms); Car.menu(3); advance(3500); n, played = len(Car.sent), Car.played; advance(2000)
            check("%s, the own page is opened after %d ms: it has the picture" % (("not known", "known")[known], ms), Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and len(Car.sent) > n + 60 and Car.played > played + 60 and Car.get(Car.STATUS) == 3 and props["live"] < 1,
                  (who_has(), len(Car.sent) - n, Car.played - played, Car.player, Car.get(Car.STATUS)))


def unaskedloan():
    """the camera, a call or the radio takes the screen, and the adapter takes it again by itself after that, before this app asks for it or just then. NOT seen in a car, where it was asked 0.3 to 0.5 s after that each time"""
    connected(); live(); advance(1000); Car.insists = 520; adapter_there()
    for after in (520, 460, 300):
        Car.insists = after
        for first, wait, last in ((0, 3000, 3), (0, 3000, 6), (1, 2500, 3), (4, 2500, 6), (0, 250, 3), (2, 2500, 6)):
            Car.menu(first); advance(wait); Car.menu(last); name = "%d, then %d, and it takes the screen again after %d ms" % (first, last, after); advance(3500)
            is_quiet(name); check(name + ": the picture is there", props["live"] == 2 and Car.stream and tap(), (who_has(), Car.says[-4:])); Car.menu(Car.OTHER); advance(1500)


def unaskedmore():
    """the picture has to begin anew: the car takes the screen for that, and the adapter takes it again before it is asked"""
    connected(); live(); advance(1000)
    for after in (520, 300, 400, 460, 495, 505):
        Car.insists = after; adapter_there(); n = the_log().count("once more:"); Car.stop(); name = "it takes the screen again after %d ms" % after
        check(name + ": the stream has ended, so it begins anew", until(lambda: the_log().count("once more:") > n and props["live"] == 2 and Car.stream, 6000), (who_has(), the_log()[-600:])); is_quiet(name)
        m = the_log().count("once more:"); advance(9000); check(name + ": and that is all", the_log().count("once more:") == m and props["live"] == 2 and tap(), (props, the_log()[-900:]))
    Car.plays = False; Car.phone_sends = False; Car.stop(); check("one that never sends a picture again: given up, not tried for ever", until(lambda: props["live"] < 0, 90000), (props, the_log()[-600:])); is_quiet("given up")


def goes(by_force=False):
    """this app goes, and its threads with it. What it has put into DiPO.exe stays, and so does the thread there that reads the map's stream"""
    global came, updates
    timers.clear()
    if not by_force: threads.append(gui); gui.wake, gui.then = now, lambda: 0; until(lambda: gui not in threads)
    threads[:] = [t for t in threads if Dim.ROOM <= t.pc < Dim.END]; came = updates = 0; Decoder.use = ""
    for x in (pending, born, held, locks): x.clear()
    for h in [h for h, f in files.items() if "DIPOQUEUE" in str(f)]: del files[h]; events.pop(h, None)
def its_memory(): return next(bytes(uc.mem_read(a, end + 1 - a)) for a, end, _ in uc.mem_regions() if a == base)
def opens(memory):
    """after goes(): it is opened again, with its memory as it was before the first start. The car's programs have gone on"""
    global gui
    uc.mem_write(base, memory); props.clear(); links.clear(); cmd = alloc(256); wput(cmd, '0x00000004 %s "" "" 0:3:1:0:0x0a:2' % APP_ID)
    gui = Thread(base + entry, (1, 0, cmd), "first thread"); run(gui); advance(3500); place(4); advance(1000)
def unaskedend():
    """this app ends while the adapter's picture is shown, as when another app is opened. In the car's size: the car's own CarPlay page does not come up over that, and the next start of this app finds a stream that runs already, and whose only
    whole picture has gone by"""
    Car.fails_later = True; memory = its_memory(); small = HOME + "data\\full-try"; put(small); start(); place(4); advance(900); Car.insists = 520      # that mark: the size is left alone at this start
    for place_ in (4, 3, 2):
        pulled(); place(4); press(2, 1); advance(700); Car.unasked(); page_asks(); check("an adapter, in the car's size", until(lambda: now_is("live", "pictureHeight") == (2, 480), 5000), props); advance(2500)
        place(place_); press(2, int(place_ > 2)); advance(1500); played = Car.played; goes(); advance(4000); name = "ended from place %d" % place_
        is_quiet(name); check(name + ": the adapter has the screen, and the car's size is noted for the next one", who_has()[:2] == KEEPS[:2] and told_the_cars(), (who_has(), told()))
        check(name + ": the unit's player reads on, so the ring does not fill up", Car.player in ("waits", "reads") and Car.lost == 0 and Car.played > played, (Car.player, Car.lost, Car.played - played))
        put(small); opens(memory); press(2, 1); then = now; check("opened again: the picture is there within 4 seconds", until(lambda: props["live"] == 2 and "at" in drawn, 4000), (now - then, props, the_log()[-700:])); is_quiet("opened again"); advance(1500)


def unaskedendlarge():
    """the same in the full size. The unit's player would fail with it as soon as nobody keeps it from that, so the car takes the screen, as without all this. And from an iPhone at any time"""
    Car.fails_later = True; memory = its_memory(); connected(); live(); advance(1000); adapter_there(); goes(); advance(1000)
    check("the car has the screen, and its player has not failed", who_has()[:2] == (False, 0) and Car.player != "failed", (who_has(), Car.player))
    opens(memory); pulled(); Car.connect(); page_asks(); comes("an iPhone"); advance(1500); goes(); advance(2000); check("an iPhone is left as it was: the car takes the screen", who_has()[:2] == (False, 0), who_has())


def adapterfirst():
    """the first adapter in this car: nothing is noted for one yet, so the menu switches to the car's own page this once. From its next connection on it does not, also after the app's next start"""
    memory = its_memory(); connected(); live(); advance(1000); mark = lambda: os.path.exists(real(HOME + "data\\adapter")); check("an iPhone by cable is no adapter", not mark())
    pulled(); Car.unasked(); page_asks(); advance(1500); check("it takes the screen by itself: that is news to DiPO.exe, and is kept", Car.asked_menu and mark(), (Car.asked_menu, mark()))
    pulled(); Car.menu(Car.OTHER); place(4); press(2, 1); advance(700); Car.unasked(); page_asks(); comes("its next connection")
    advance(1000); pulled(); goes(); opens(memory); press(2, 1); advance(700); Car.unasked(); page_asks(); comes("after the app's next start")


def cableonly():
    """no adapter has ever been in this car: an iPhone by cable is dealt with as ever. The screen is not noted as the phone's before that is asked, nor after the app was closed"""
    connected(); live(); advance(1000); bad = []
    def looks(ms, name):
        for _ in range(ms // 10):
            advance(10)
            if Car.get(Car.SCREEN + 0x1C) == 3 and not Car.stream and len(Car.says) == n: bad.append((name, now))
    for i in range(3):
        n = pulled(); Car.connect(); looks(900, "it connects"); page_asks(); comes("an iPhone"); advance(1000)
        n = len(Car.says) + 1; shuts(i); looks(3000, "closed"); Car.menu(3); advance(1500); Car.menu(Car.OTHER); advance(700); place(4); press(2, 1); advance(1500)
    check("nothing is noted ahead", not bad, bad[:5]); check("and it is not taken for an adapter", not os.path.exists(real(HOME + "data\\adapter")))


def waitsasked():
    """an iPhone is left as it was: the car takes the screen when this app is closed, and the car's own page asks for it, whenever that is opened"""
    start(before=Car.connect); place(4); advance(900)
    for ms in (50, 200, 500, 900, 1100, 1400, 1700, 2100, 2500, 2700, 4000):
        press(2, 1); until(lambda: props["live"] == 2, 5000); advance(1000); shuts(3); advance(ms); n = len(Car.asked_phone); Car.menu(3); advance(4000)
        check("closed, and the own page is opened after %d ms: the iPhone gives it the picture" % ms, who_has()[:2] == KEEPS[:2] and Car.get(Car.STATUS) == 3, (who_has(), Car.asked_phone[n:])); Car.menu(Car.OTHER); advance(700); place(4); advance(600)
    press(2, 1); until(lambda: props["live"] == 2, 5000); advance(1000); shuts(3); advance(6000); check("closed: the car has the screen", who_has()[:2] == (False, 0), who_has())


def waitsleft():
    """CarPlay is left by the car's symbol on its page. An iPhone does not come again by itself, so this page has its button at once"""
    connected(); live(); advance(1000); pulled(); Car.connect(); page_asks(); comes("an iPhone"); advance(3000); n = len(Car.says); Car.put(Car.SCREEN + 0x1C, 0); Car.stop(); advance(300)
    check("at once", who_has() == (False, 0, 0) and Car.says[n:] == [], (who_has(), Car.says[n:]))
    press(2, 1); comes("the button"); advance(2000); pulled(runs=True); Car.connect(); page_asks(); comes("unplugged, and the stream ends last. Connected again")


def burst():
    """an adapter for CarPlay without a cable has kept all that its iPhone has drawn since it came, and sends that at once when it has the screen for it: in a car 48 pictures within 0.11 seconds, 60 and 61 within 0.6. The
    decoder needed up to a tenth of a second there to come to the first of them"""
    Car.kept, Car.heavy, Decoder.first, Decoder.delay = 61, 3, 100, 5; connected(); live(); advance(3000)
    check("none of them is lost, and the phone is asked once", len(Decoder.given) > 150 and Decoder.given == Car.sent[:len(Decoder.given)] and Car.says == [3] and props["live"] == 2, (len(Decoder.given), len(Car.sent), Car.says, props))
    check("nor is any afterwards", len(Car.sent) - len(Decoder.given) < 5 and Car.lost == 0, (len(Car.sent), len(Decoder.given), Car.lost))
    places = sum(n % 65536 == 0 for n in sizes.values()); check("memory was taken for as many as came until none had to wait any more, and not for each place", 30 < places < 100, places)


def fewslots():
    """the pictures that wait for the decoder: it keeps up, so a few places are enough, and not each of the 24 keeps memory for the largest picture"""
    connected(); live(); advance(6000); given = {a for a, n in sizes.items() if n == 65536} - set(spare.get(65536, []))
    check("after hundreds of pictures only a few places have memory", len(Decoder.given) > 200 and len(given) <= 6, (len(Decoder.given), len(given)))


def mapneedsdrawn():
    """the same, and the car has drawn into that layer before we see it: what it drew stays"""
    map_on(60); advance(1200); check("the map is there", until(lambda: props["dim"] == 5 and Dim.on_ours(), 3000)); theirs = b"\x55" * (640 * 30 * 4)      # above the map, where nothing of ours is drawn again
    Dim.reg[0x273] = 0x71; Dim.before[0x273] = 0x71
    for a in Dim.SPARE: uc.mem_write(a + 640 * 5 * 4, theirs)
    advance(400); check("the car has its own layer back", Dim.reg == Dim.before, hex(Dim.shown()))
    check("what the car has drawn there meanwhile stays", all(bytes(uc.mem_read(a + 640 * 5 * 4, len(theirs))) == theirs for a in Dim.SPARE))


def mapdriver():
    """a 3.0 with another display driver, or whose car shows no map"""
    Dim.version = False; map_on(60); advance(5000); live(); check("another display driver: it is asked for nothing, and CarPlay goes on", not Dim.led and Dim.untouched() and props["live"] == 2, props)
    Dim.version = True; Dim.reg[0x274] = 0; Dim.before[0x274] = 0; advance(11000); check("the car shows no map of its own: nothing is written", not Dim.led and Dim.untouched(), props)
    Dim.reg[0x274] = 2; Dim.before[0x274] = 2; check("the driver has it shown: ours takes its place", until(lambda: Dim.on_ours(), 11000), props)


marks = lambda: sorted(f for f in os.listdir(real(HOME + "data")) if f.startswith("share"))
good_rows = lambda: all(row in {bytes((7 * i + k) % 251 for i in range(748)) for k in range(251)} for row in rows)
def share():
    connected(); live(); advance(16000)
    check("without handing over it is faster, so it stays", drawn["shared"] and re.search(r"shared memory: 0\.\d ms for each picture, it was \d\.\d: used from now on", the_log()) and marks() == ["share-good"], (marks(), re.findall(r".*\[(?:shared|draw)\].*", the_log())))
    n, t = len(drawn["into"]), drawn["n"]; late.clear(); advance(3000)
    check("nothing is handed over any more, and every picture is drawn at once", len(drawn["into"]) == n and drawn["n"] - t > 170 and max(late) < 1, (len(drawn["into"]) - n, drawn["n"] - t))
    check("each picture is whole, and none is written that the graphics may still read", good_rows() and not Share.failed and len(Share.seen) > 300, (len(Share.seen), Share.failed[:5]))
    place(3); advance(1500); check("in the tile too", drawn["shared"] and drawn["at"] == place_of(8, 320, 748, 576), drawn)
    Car.unplug(); advance(1500); Car.connect(); place(4); check("and with the next connection", until(lambda: props["live"] == 2, 9000) and (advance(500), drawn["shared"])[1], props)
    end_it(); check("the app ends: all of it goes back to the unit", not Share.pieces and not Share.images and marks() == ["share-good"] and "exit 0" in the_log(), (Share.pieces, Share.images, marks()))


def shareknown():
    put(HOME + "data\\share-good"); connected(first_size=False); live((10, 56 + 188, 748, 480)); advance(1000)
    check("known to be good: used from the first moment, with red and blue as these graphics have them, for the small picture too", drawn["shared"] and len(drawn.get("into", [])) < 9 and "order 1" in the_log() and good_rows(), re.findall(r".*\[shared\].*", the_log()))
    advance(2000); check("no trying out in turn", "finished" not in drawn and marks() == ["share-good"] and not Share.failed, (drawn, marks()))


def shareother():
    connected(); live(); advance(12000)
    check("graphics that read it in another way: found out before anything of it is seen, and it goes on as before", not drawn["shared"] and not Share.seen and not Share.pieces and "dots are wrong" in the_log() and drawn["n"] > 600, re.findall(r".*\[shared\].*", the_log()))


def sharedown():
    [put(HOME + "data\\" + f) for f in ("share-good", "share-try")]; connected(); live(); advance(9000)
    check("the last start ended with it: not used this time", not Share.seen and not drawn["shared"] and marks() == ["share-good", "share-try-2"], marks())


def sharetwice():
    [put(HOME + "data\\" + f) for f in ("share-good", "share-try", "share-try-2")]; connected(); live(); advance(9000)
    check("twice: never again", not Share.seen and "share-bad" in marks() and "share-try" not in marks() and "share-try-2" not in marks(), marks())


def direct():
    put(HOME + "data\\share-good"); connected(); live(); advance(5000); seen = lambda: Share.seen[-1] < Share.AT
    check("shared memory is known to be good: after it come the decoder's own buffers, once one was read as it should be", drawn["shared"] and seen() and "read as they should be, used from now on" in the_log() and "direct-good" in os.listdir(real(HOME + "data")), re.findall(r".*\[shared\].*", the_log()))
    w, n, t = work["written"], len(Decoder.given), drawn["n"]; late.clear(); advance(4000); w, n = (work["written"] - w) / (len(Decoder.given) - n), len(Decoder.given) - n
    check("nothing is copied any more, and every picture is drawn at once", w < 60000 and n > 230 and drawn["n"] - t > 230 and max(late) < 1, (w, n, drawn["n"] - t, max(late)))
    ages = [int(x) for x in re.findall(r"a picture is decoded (\d+) ms after it came", the_log())]
    check("the decoder keeps no picture back until the next one comes", "as they are decoded: 0, it was 1" in the_log() and ages and max(ages) < 10, ages)
    check("each picture is whole; the decoder never gets a buffer that is on the screen or was until just now", good_rows() and not Share.failed, Share.failed[:5])
    place(3); advance(1500); check("in the tile too", seen() and drawn["at"] == place_of(8, 320, 748, 576), drawn["at"])
    place(2); advance(3000); check("off the screen: the graphics let go of the buffers before they are gone", Decoder.freed == 1 and not [a for a in Share.images.values() if a < Share.AT], Share.images)
    check("the mark for bad ends is gone", "direct-try" not in marks(), marks())
    place(4); check("back again: the new decoder's buffers", until(lambda: props["live"] == 2, 6000) and (advance(2500), seen())[1] and the_log().count("read as they should be") == 2, re.findall(r".*\[shared\].*", the_log()))
    check("and no mark while it is used again: the power may go at any time", "direct-try" not in marks(), marks())
    Car.unplug(); advance(2000); Car.connect(); check("and after the iPhone was unplugged", until(lambda: props["live"] == 2, 9000) and (advance(3500), seen())[1], props)
    for _ in range(3): Car.menu(0); advance(1500); Car.menu(Car.OTHER); advance(4000)
    check("and after the camera, three times", props["live"] == 2 and good_rows() and not Share.failed, (props, Share.failed[:5]))
    end_it(); check("the app ends while it is so: all is given back", not Share.pieces and not Share.images and "exit 0" in the_log() and marks() == ["share-good"] and "direct-try" not in os.listdir(real(HOME + "data")), (Share.pieces, Share.images))


def directother():
    put(HOME + "data\\share-good"); connected(); live(); advance(6000)
    check("graphics that cannot read the decoder's own buffers: found out unseen, and shared memory stays", drawn["shared"] and min(Share.seen) >= Share.AT and "own buffers: not used" in the_log() and all(a >= Share.AT for a in Share.images.values()) and good_rows() and not Share.failed, re.findall(r".*\[shared\].*", the_log()))


def directfew():
    put(HOME + "data\\share-good"); connected(); live(); advance(6000)
    check("a decoder that gives no more buffers: shared memory stays", drawn["shared"] and min(Share.seen) >= Share.AT and "no more than 6 buffers can be had" in the_log() and drawn["n"] > 300, re.findall(r".*\[(?:shared|video)\].*", the_log())[:9])


def directstart():
    [put(HOME + "data\\" + f) for f in ("share-good", "direct-try")]; connected(); live(); advance(6000)
    check("the last start ended with the decoder's own buffers: this one goes without them, but with shared memory", drawn["shared"] and min(Share.seen) >= Share.AT and "direct-try-2" in os.listdir(real(HOME + "data")) and Decoder.ports[1][4] == 6, os.listdir(real(HOME + "data")))


def sorting():
    connected(); live(); advance(5000); ages = [int(x) for x in re.findall(r"a picture is decoded (\d+) ms after it came", the_log())]
    check("a decoder that insists on sorting: pictures all the same, each a picture later", drawn["n"] > 200 and "as they are decoded: 80001019" in the_log() and ages and min(ages) >= 10, (drawn["n"], ages))


def reversing(name, first, wait):
    connected(); live(); advance(2000)
    ours = lambda: not Car.asked_menu and Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and props["live"] == 2 and tap()
    for after in (3, Car.OTHER, 2):
        Car.menu(first); advance(wait); check(name + ": the picture stops, and the page knows why", not Car.stream and props["lent"] == 1, props); n = len(Decoder.given)
        Car.menu(after); advance(300); check("it ends with %d: the page knows" % after, props["lent"] == 2, props)
        advance(2700); check("ours again, and the unit's own page was not asked for", ours() and len(Decoder.given) > n + 60, (props, Car.asked_menu, Car.says, len(Decoder.given) - n))
        advance(2000); check("and that is over", props["lent"] == 0, props); Car.menu(Car.OTHER); advance(3000); check("the menu says %d: still ours" % Car.OTHER, ours(), props)


def reverse(): reversing("the reversing camera", 0, 6000)
def reverse_call(): reversing("a call", 1, 3000)
def reverse_dark(): reversing("a dark screen", 4, 3000)
def reverse_short(): reversing("a short look back", 0, 250)


def reverse_end():
    connected(); live(); advance(2000)
    ours = lambda: not Car.asked_menu and Car.stream and Car.get(Car.SCREEN + 0x1C) == 3 and props["live"] == 2 and tap()
    Car.menu(0); advance(2000); Car.menu(1); advance(2000); Car.menu(3); advance(3000); check("a call during the camera", ours(), (props, Car.asked_menu))
    Car.menu(0); advance(2000); press(2, 0); advance(1000); 
    if OLD: check("not wanted any more meanwhile: the camera's end is waited for", Car.knows() and props["lent"] == 1, props); Car.menu(3); advance(5000); check("and the unit's own page is not asked for", not Car.asked_menu and Car.get(Car.SCREEN + 0x1C) == 0 and props["lent"] == 0, (Car.asked_menu, props))
    else: check("ended meanwhile: the note is as it was", Car.get(Car.STATUS) == 0 and props["lent"] == 0, (Car.get(Car.STATUS), props))


def camera_twice(word):
    """the camera comes on once more, at every moment around the one when the phone is asked for its screen again"""
    connected(); live(); bad = []
    for ms in range(476, 520, 4):
        Car.menu(0); advance(300); Car.menu(Car.OTHER); advance(ms); Car.menu(0); advance(60)
        for _ in range(30):
            advance(20)
            if Car.get(Car.SCREEN + 0x1C) not in ((1,) if OLD else (1, 2)): bad.append((ms, "the phone has the screen beside the camera", Car.get(Car.SCREEN + 0x1C))); break
        Car.menu(word)
        if not until(lambda: props["live"] == 2 and Car.stream, 6000): bad.append((ms, "CarPlay does not come back", props["live"])); live()
        if Car.asked_menu: bad.append((ms, "the menu is asked for the car's own page, which ends the app")); Car.asked_menu.clear()
    check("the camera keeps the screen, and CarPlay comes back by itself after it", not bad, bad)


def twice(): camera_twice(Car.OTHER)
def twice_word(): camera_twice(3)


def queuelock():
    """a program of the car's ended while it had the lock of DiPO.exe's queue, another while it had the ring's"""
    connected(); abandoned.update(("UI_FUNCDB_QUEUE_SYNC_FUNCTION_07", "DIPOQUEUELOCK")); live(); advance(3000)
    check("the phone is asked all the same, and the locks are given back", Car.stream and not held, held)


def notmade():
    """a unit whose picture lies under the window, and an app whose page is not made for that"""
    global QML
    QML = b""; put(HOME + "app\\qml\\main.qml"); start(); place(4); advance(1500); Car.connect(); advance(3000)
    check("it is told as another unit, and nothing is changed", props["car"] == -2 and not Car.written and not Plane.opened and not Plane.checked and "not made for that" in the_log(), (props, Car.written))


def page_comes_late():
    """the unit has just started: the page is there 16 s after the program (four starts of a car with an IHU 3.0), and the iPhone connects meanwhile"""
    global gui, layout
    os.makedirs(real("\\HDD7\\Qt")); layout = (8, 320, 748, 576, 8, 499, 3)
    cmd = alloc(256); wput(cmd, '0x00000001 %s "" "" 1:3:1:0:0x1f:2' % APP_ID); Car.begin()
    gui = Thread(base + entry, (1, 0, cmd), "first thread"); check("the page is being loaded", run(gui) == "setSource"); threads.append(gui)
    advance(3000)
early_marks = lambda: sorted(f for f in os.listdir(real(HOME + "data")) if f.startswith("early") and f != "early-good")


def slowpage():
    page_comes_late(); check("the first iPhone's size is set before the page is there", picture_size() == Car.OURS, picture_size())
    check("a mark says that it is being tried, on a 3.0", early_marks() == ["early-try"] * OLD, early_marks())
    Car.connect(); advance(17000); place(4); advance(900); live(); advance(3000)
    check("the iPhone has the full size from the start: it does not have to connect once more", "session is to end" not in the_log() and now_is("live", "size") == (2, 2), props)
    check("and the mark is gone once the iPhone has been connected for a while", not early_marks(), early_marks())


def slowpagebad(twice=False):
    """the last start changed something before the page was there, and the unit went down. It starts the app by itself: that must not happen again and again"""
    put(HOME + "data\\dim-60"); put(HOME + "data\\two-fingers"); put(HOME + "data\\early-try"); Dim.begin()
    if twice: put(HOME + "data\\early-try-2")
    page_comes_late(); Dim.server(); advance(3000)
    check("nothing at all is changed in DiPO.exe before the page is there", not Car.written and "going into" not in the_log() and picture_size() != Car.OURS, (Car.written, the_log()[-600:]))
    check("it is noted", early_marks() == [("early-try-2", "early-bad")[twice]], early_marks())
    advance(14000); check("then it goes on as ever", now_is("car") == (1,) and picture_size() == Car.OURS, (props, picture_size()))
def slowpagetwice(): slowpagebad(True)


def slowpageoff():
    """it ended badly twice: never again"""
    put(HOME + "data\\early-bad"); page_comes_late(); check("nothing is changed before the page is there", not Car.written and early_marks() == ["early-bad"], (Car.written, early_marks()))
    advance(17000); check("then it goes on as ever", now_is("car") == (1,) and picture_size() == Car.OURS, (props, picture_size()))


def slowpageagain():
    """it ended badly once, and the start after that waited: this one tries again, and goes well"""
    put(HOME + "data\\early-try-2"); page_comes_late(); check("it is tried once more", picture_size() == Car.OURS and early_marks() == ["early-try", "early-try-2"], (picture_size(), early_marks()))
    advance(9000); check("nothing has come of it, but no iPhone has been there yet", early_marks() == ["early-try-2"], early_marks())
    Car.connect(); advance(12000); check("an iPhone has connected without harm: all is forgotten", not early_marks(), early_marks())


def slowpagewait():
    """the driver's door is opened, and nobody drives: no iPhone for long. Then one comes after all"""
    page_comes_late(); advance(9000); check("nothing has happened for ten seconds: the mark is gone, so the car may be turned off in any way", not early_marks(), early_marks())
    advance(120000); check("and stays so", not early_marks(), early_marks())
    Car.connect(); advance(1000); check("the first iPhone connects two minutes later: that is marked too", early_marks() == ["early-try"], early_marks())
    Car.unplug(); advance(12000); check("it goes at once: nothing came of it", not early_marks(), early_marks())
    Car.connect(); advance(5000); check("the next one is marked", early_marks() == ["early-try"], early_marks()); advance(7000); check("until it has been connected for ten seconds", not early_marks(), early_marks())
    Car.unplug(); advance(1000); Car.connect(); advance(1000); check("those that follow are not", not early_marks(), early_marks())


def slowpageleft():
    """the car is turned off while the mark is there: the unit ends the app in good order"""
    page_comes_late(); advance(14500); Car.connect(); advance(1000); check("the mark is there", early_marks() == ["early-try"], early_marks())
    timers.clear(); gui.wake, gui.then = now, lambda: 0; advance(3000); check("that is not taken for a bad end", "exit 0" in the_log() and not early_marks(), (early_marks(), the_log()[-400:]))


def slowpagedies():
    """DiPO.exe ends right after something was changed in it, and the unit does not go down"""
    page_comes_late(); Car.lives = False; running.remove("DiPO.exe"); advance(3000); check("it is noted", early_marks() == ["early-try-2"], early_marks())
    Car.lives = True; running.insert(2, "DiPO.exe"); Car.begin(); Car.written.clear(); advance(4000); check("the next one is left alone until the page is there", not Car.written and picture_size() != Car.OURS, (Car.written, picture_size()))
    advance(9000); check("then it is used, in its own size, as after any other end of it", now_is("car", "size") == (1, 0), props)


def reverse_late():
    """a 3.0's DiPO.exe is busy when the camera is over"""
    connected(); live(); advance(2000)
    for slow in (2000, 5000, 7000):
        Car.menu(0); advance(2000); Car.says.clear(); Car.relaxed = 0; Car.slow = slow; Car.menu(3)
        check("DiPO.exe is busy for %d ms at the end: the picture comes back, and the car's word is said once" % slow, until(lambda: props["live"] == 2, slow + 6000) and (Car.relaxed, Car.says) == (1, [3]) and not Car.asked_menu, (props["live"], Car.relaxed, Car.says, Car.asked_menu)); advance(2000)
    Car.menu(0); advance(2000); Car.slow = 60000; Car.menu(3)
    check("it is busy for a minute: the picture comes back after that", not until(lambda: props["live"] == 2, 55000) and until(lambda: props["live"] == 2, 15000) and not Car.asked_menu, (props, Car.asked_menu))


def reverse_twice():
    """the menu says "CarPlay" at the end of the camera, and it comes on once more, at every moment until the picture is back"""
    connected(); live(); bad = []
    for ms in list(range(0, 80, 4)) + list(range(450, 580, 9)) + list(range(530, 550)) + [900, 1200]:
        Car.menu(0); advance(300); Car.menu(3); advance(ms); Car.menu(0); n = len(Plane.opened); advance(400)
        if Plane.place or len(Plane.opened) > n or not Car.knows(): bad.append((ms, "beside the camera", Plane.place, Car.get(Car.STATUS), Car.get(Car.SCREEN + 0x1C)))
        Car.menu(3)
        if not until(lambda: props["live"] == 2, 6000): bad.append((ms, "CarPlay does not come back", props["live"])); live()
        if Car.asked_menu: bad.append((ms, "the unit's own page")); Car.asked_menu.clear()
    check("no picture is up beside it, CarPlay always comes back by itself, and the unit's own page never", not bad, bad)


def reverse_pending():
    """the camera comes on again just as it has gone off, and DiPO.exe has not come to that word yet when the app wants to say its own"""
    connected(); live(); advance(1500); n = len(Car.says); Car.menu(0); advance(1000); check("lent", props["lent"] == 1, props)
    Car.pending = True; Car.menu(3); advance(1500)
    check("the camera's word is not wiped out, and the phone is not asked", not Car.pending and not Car.wiped and Car.knows() and Car.says[n:] == [] and Plane.place is None, (Car.pending, Car.wiped, Car.says[n:]))
    Car.menu(3); check("after it the picture is back", until(lambda: props["live"] == 2, 6000) and not Car.asked_menu, (props, Car.asked_menu))


def owner2():
    """DiPO.exe notes the phone as owner 2, which on a 3.2 is a loan"""
    connected(); live(); advance(1500); Car.put(Car.SCREEN + 0x1C, 2); shown = Plane.shown; advance(1500)
    check("the picture goes on", props["lent"] == 0 and props["live"] == 2 and Plane.shown > shown, (props, Plane.shown - shown))
    Car.menu(2); advance(300); Car.put(Car.SCREEN + 0x1C, 2); advance(1000); check("and is not taken for a loan at the menu's next word either", props["lent"] == 0, props)


def reverse_gap():
    """DiPO.exe notes who has the screen before it notes the camera's word, and the app looks in between"""
    connected(); live(); advance(2500); Car.put(Car.SCREEN + 0x1C, 1); advance(100); check("that is not the phone's no", props["live"] in (1, 2), props)
    Car.menu(0); advance(1500); check("lent", props["lent"] == 1, props)
    Car.menu(3); check("after it the picture is back", until(lambda: props["live"] == 2, 6000) and not Car.asked_menu, (props, Car.asked_menu))


def reverse_popup():
    """the menu says something that a 3.0's DiPO.exe drops, just as the camera goes off"""
    connected(); live(); advance(1500); Car.menu(0); advance(1000); check("lent", props["lent"] == 1, props)
    w32(Car.QUEUE + 20, 0, 3); Car.said(3); w32(Car.QUEUE + 20, 0, 5); Car.said(5)
    check("the picture comes back all the same", until(lambda: props["live"] == 2, 8000) and not Car.asked_menu, (props, Car.asked_menu, Car.says))


def reverse_jam():
    """the queue is not free for three seconds when the camera goes off"""
    connected(); live(); advance(1500); Car.menu(0); advance(1000); check("lent", props["lent"] == 1, props)
    answers = Car.answers; w32(Car.QUEUE + 20, 0, 3); Car.said(3); Car.answers = False; w32(Car.QUEUE + 16, 2); advance(3000); w32(Car.QUEUE + 16, 0); Car.answers = answers
    check("the picture comes back all the same", until(lambda: props["live"] == 2, 8000) and not Car.asked_menu, (props, Car.asked_menu, Car.says))


def camerahomesees():
    """the page can see for three seconds that the camera has gone off, also if it is not in full view then"""
    connected(); camera_home(); Car.menu(3); advance(500); check("it is told", props["lent"] == 2, props); n = len(Car.says)
    advance(1500); check("and the phone is not asked meanwhile", props["lent"] == 2 and Car.says[n:] == [] and not Car.stream and not Car.asked_menu, (props, Car.says[n:]))
    check("in full view CarPlay is back", full_again(), props); advance(3000); check("and then it is over", props["lent"] == 0 and props["live"] == 2, props)


def saysno():
    """the phone says that the car has the screen right when it is asked: nobody but the phone has said anything, so it is not the camera"""
    connected(); said = Car.said

    def answered(v):
        said(v)
        if v == 3 and Car.said is answered: Car.said = said; Car.put(Car.SCREEN + 0x1C, 0); Car.put(Car.SCREEN + 8, 3, 500, 0, 0, 500)
    Car.said = answered; press(2, 1); check("it is asked again and shown, and the screen is not taken for lent", until(lambda: props["live"] == 2, 5000) and props["lent"] == 0, props)


kept_off = lambda: Car.get(Car.SCREEN + 0x1C) == 1 and Car.get(Car.STATUS) == Car.OTHER      # the screen is noted as lent, though the menu has said nothing of the kind
lent_for = lambda word: Car.get(Car.SCREEN + 0x1C) == 1 and Car.get(Car.STATUS) in (word, 3) and not Car.stream and Plane.place is None
back_now = lambda ms=9000: until(lambda: now_is("size", "live", "pictureHeight") == (2, 2, 856), ms) and not Car.asked_menu


def all_noted():
    check("then the screen is noted as the phone's, and the menu's word as before", Car.get(Car.SCREEN + 0x1C) == 3 and Car.get(Car.STATUS) == Car.OTHER, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS)))
    advance(300); check("touches arrive", tap(), Car.touches)


def ends_well(): end_it(); check("the page is ended: the screen is the car's", "exit 0" in the_log() and Car.get(Car.SCREEN + 0x1C) == 0 and Car.get(Car.STATUS) == Car.OTHER and u32(Car.QUEUE + 16) == 0, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS), the_log()[-300:]))


def takes_itself(*ms): connected(); Car.eager = list(ms); press(2, 1)


def takes():
    """seen in a car, with an iPhone that was new to it: it took the screen 0.1 s after it had been allowed to, and the car's own page came"""
    takes_itself(110); check("this app stays, and the picture comes at the first go", back_now(), (Car.asked_menu, Car.took_at, props))
    check("it had taken it by itself, while the screen was noted as lent, and was not asked", Car.took_at and Car.took_at[-1][1] == 1 and not Car.asked_phone and "has taken the screen by itself" in the_log(), (Car.took_at, Car.asked_phone)); all_noted(); ends_well()


def takescamera(word=0):
    """the camera or a call comes in that half second"""
    takes_itself(); check("the screen is noted as lent until the phone is asked", until(kept_off, 9000), Car.get(Car.SCREEN + 0x1C)); advance(60); Car.menu(word); advance(1500)
    check("then it is the car's: nothing is asked", lent_for(word) and not Car.asked_phone, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS), Car.asked_phone)); advance(5000); check("and it stays so", lent_for(word) and not Car.asked_phone, Car.asked_phone)
    Car.menu(Car.OTHER); check("CarPlay comes afterwards", back_now(), (props, Car.asked_menu)); ends_well()


def takescall(): takescamera(1)


def takesmenu():
    """the driver opens the car's own CarPlay page in that half second"""
    takes_itself(); check("it waits", until(kept_off, 9000)); advance(60); Car.menu(3); advance(40)
    check("that counts: the screen is not noted as lent any more", Car.get(Car.SCREEN + 0x1C) != 1 and Car.get(Car.STATUS) == 3, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS))); advance(700); check("nor later", Car.get(Car.SCREEN + 0x1C) != 1, Car.get(Car.SCREEN + 0x1C))


def takesend():
    """the app is closed in that half second"""
    takes_itself(); check("it waits", until(kept_off, 9000)); advance(60); ends_well()


def takesnew():
    """the iPhone begins a further session in that half second, which may never take the screen"""
    takes_itself(); check("it waits", until(kept_off, 9000)); advance(60); Car.tell(); check("it is allowed once more, and shown at the first go", back_now() and "says no" not in the_log(), props); advance(1000); ends_well()


def takeslate():
    """it does so just after it has been asked: as ever"""
    takes_itself(560); check("the picture comes", back_now() and len(Car.asked_phone) == 1, (Car.asked_menu, Car.asked_phone, props)); advance(1000); ends_well()


def says_no(yes_after=None, then=lambda: None):
    """an iPhone that says no when it is asked for the first time. yes_after: so many ms later it takes the screen by itself. Returns when it has said no: []: not yet"""
    said_no, answers = [], Car.phone_takes

    def answer(by_itself=False):
        if said_no or by_itself: return answers(by_itself)
        said_no.append(now); Car.put(Car.PHONE_SAYS, 2)
        if Car.get(Car.SCREEN + 0x1C) in (2, 3): Car.put(Car.SCREEN + 0x1C, 0)      # DiPO.exe notes the car as the owner; what the phone may do stays as it was
        if yes_after is not None: soon_done.append((now + yes_after, lambda: Car.event(Car.phone_took)))
        then()
    connected(); Car.phone_takes = answer; press(2, 1)
    return said_no


def noyes(ms=40):
    """seen in a car, with an iPhone that had only been there for a second: it said no 453 ms after it had been asked, and took the screen 40 ms later. The car's own page came, and the app ended"""
    said_no = says_no(ms); check("this app stays, and the picture comes", back_now() and len(said_no) == 1, (Car.asked_menu, Car.took_at, props))
    check("the screen was noted as lent when it took it, and it was not asked again", Car.took_at[-1][1] == 1 and len(Car.asked_phone) == 1 and "the iPhone says no" in the_log() and "has taken the screen by itself" in the_log(), (Car.took_at, Car.asked_phone)); all_noted(); ends_well()


def noyessoon(): noyes(12)
def noyeslate(): noyes(440)


def noyesnever():
    """it says no, and nothing more"""
    said_no = says_no(); check("the picture comes", back_now() and len(Car.asked_phone) == 2, (Car.asked_menu, Car.asked_phone, props)); check("it was asked again half a second after the no", 480 <= Car.asked_phone[1] - said_no[0] <= 700, (Car.asked_phone, said_no)); ends_well()


def noyesafter():
    """its yes comes once it has been asked again"""
    says_no(600); check("the picture comes", back_now(), (Car.asked_menu, Car.took_at, props)); advance(1000); ends_well()


def noyescamera(word=0):
    """the camera or a call comes in the half second after the no"""
    said_no = says_no(); check("the screen is noted as lent", until(lambda: said_no and kept_off(), 9000)); advance(60); Car.menu(word); advance(1500)
    check("then it is the car's: nothing is asked", lent_for(word) and len(Car.asked_phone) == 1, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS), Car.asked_phone)); advance(5000); check("and it stays so", lent_for(word) and len(Car.asked_phone) == 1, Car.asked_phone)
    Car.menu(Car.OTHER); check("CarPlay comes afterwards", back_now(), (props, Car.asked_menu)); ends_well()


def noyescall(): noyescamera(1)


def noyesmenu():
    """the driver opens the car's own CarPlay page then"""
    said_no = says_no(); check("it waits", until(lambda: said_no and kept_off(), 9000)); advance(60); Car.menu(3); advance(40)
    check("that counts: the screen is not noted as lent any more", Car.get(Car.SCREEN + 0x1C) != 1 and Car.get(Car.STATUS) == 3, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS))); advance(700); check("nor later", Car.get(Car.SCREEN + 0x1C) != 1, Car.get(Car.SCREEN + 0x1C))


def noyesend():
    """the app is closed then"""
    said_no = says_no(); check("it waits", until(lambda: said_no and kept_off(), 9000)); advance(60); ends_well()


def noyescovered():
    """the display goes to something else when it says no, and the menu says nothing of it"""
    said_no = says_no(then=lambda: setattr(Plane, "covered", True)); check("it has said no", until(lambda: said_no, 9000)); advance(4000); check("it is not asked meanwhile", len(Car.asked_phone) == 1, Car.asked_phone)
    Plane.covered = False; check("CarPlay comes when it is over", back_now(), (props, Car.asked_menu)); ends_well()


def noyesnew():
    """a further session begins then, which may never take it: it is allowed once more"""
    said_no = says_no(); check("it waits", until(lambda: said_no and kept_off(), 9000)); advance(60); Car.tell(); check("the picture comes", back_now(), (props, Car.asked_menu)); advance(1000); ends_well()


def by_adapter(gives=1100, takes=1290, times=1, then=lambda: None, ends=False):
    """seen in a car by mazzarin (Mjolnir 0.1.33), each of three times when an iPhone had connected through a wireless adapter: when it is asked, four whole pictures come within 6 ms and nothing more; none is seen, as the
    decoder still holds them. gives: so many ms after the first one it gives the screen back; takes: so many ms after that it takes it again by itself, None: it does not. Then its real pictures come.
    ends: what it may do changes with it. Returns when it has given the screen back"""
    gave, answers, Plane.holds = [], Car.phone_takes, 4

    def lets_go():
        if not Car.phone() or not Car.burst: return
        gave.append(now); Car.burst = 0; Car.put(Car.PHONE_SAYS, 2)
        if Car.get(Car.SCREEN + 0x1C) in (2, 3): Car.put(Car.SCREEN + 0x1C, 0); ends and Car.put(Car.SCREEN + 8, 3, 500, 0, 0, 500)
        Car.stop()
        if takes is not None: soon_done.append((now + takes, lambda: Car.event(Car.phone_took)))
        then()

    def answer(by_itself=False):
        begins = not by_itself and not Car.stream and Car.phone() and not Car.never and len(gave) < times
        if begins: Car.burst = 4
        answers(by_itself)
        if begins and Car.stream: soon_done.append((now + 200 + gives, lets_go))
        elif begins: Car.burst = 0
    connected(); Car.phone_takes = answer; press(2, 1)
    return gave


def adapted(**what):
    gave = by_adapter(**what); check("it is asked, four pictures come, and none is seen", until(lambda: gave, 9000) and props["live"] == 1 and "at" not in drawn, (gave, props, drawn)); return gave


def adapter_shown(ms=9000):
    check("this app stays, and the picture comes", back_now(ms), (Car.asked_menu, Car.took_at, props))
    check("the screen was noted as lent when it took it", Car.took_at and Car.took_at[-1][1] == 1 and "has taken the screen by itself" in the_log(), Car.took_at); all_noted()
    n = len(Car.sent); advance(3000); check("and it goes on", len(Car.sent) > n + 60 and props["live"] == 2 and not Car.asked_menu, (len(Car.sent) - n, props))


def adapter(**what):
    gave = adapted(**what); check("the screen is noted as lent soon after", until(kept_off, 100), Car.get(Car.SCREEN + 0x1C)); adapter_shown(); check("asked once", len(Car.asked_phone) == 1, Car.asked_phone); ends_well()


def adaptersoon(): adapter(takes=150)
def adapterlate(): adapter(gives=2500, takes=2800)
def adapterterms(): adapter(ends=True)


def adaptertwice():
    """it does the same once more when it is asked again: the first time it had not taken the screen in time"""
    gave = adapted(takes=None, times=2); check("asked again, and the same once more", until(lambda: len(gave) == 2, 12000), (gave, Car.asked_phone)); soon_done.append((now + 1290, lambda: Car.event(Car.phone_took))); adapter_shown(); ends_well()


def adapternever():
    """it does not take the screen again: after three seconds it is asked again"""
    gave = adapted(takes=None); check("the picture comes", back_now(12000) and len(Car.asked_phone) == 2, (Car.asked_menu, Car.asked_phone, props)); check("three seconds after it had given it back", 2900 <= Car.asked_phone[1] - gave[0] <= 3600, (Car.asked_phone, gave)); ends_well()


def adapteralways():
    """it never sends more than those four, however often it is asked"""
    adapted(takes=None, times=99); check("in the end the page says that no picture comes", until(lambda: props["live"] < 0, 90000) and not Car.asked_menu, (props, Car.asked_phone))
    check("it is waited for twice, then no more", the_log().count("gives the screen back, ") == 2 and len(Car.asked_phone) <= 6, (the_log().count("gives the screen back, "), Car.asked_phone)); check("not asked without a pause", all(b - a > 3000 for a, b in zip(Car.asked_phone, Car.asked_phone[1:])), Car.asked_phone); ends_well()


def adaptercamera(word=0):
    """the camera or a call comes while it is waited for, and the iPhone takes the screen meanwhile: it sends its picture, which nobody may see"""
    theirs = lambda: Car.get(Car.SCREEN + 0x1C) == 1 and Car.get(Car.STATUS) in (word, 3) and Plane.place is None and Plane.state == Plane.NONE and len(Car.asked_phone) == 1
    adapted(); check("the screen is noted as lent", until(kept_off, 100)); advance(300); Car.menu(word); advance(3000)
    check("then it is the car's: nothing is asked or shown", theirs() and not Car.asked_menu, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS), Car.asked_phone, Plane.place, Plane.state, Car.stream)); advance(5000); check("and it stays so", theirs(), (Car.asked_phone, Plane.place, Plane.state))
    Car.menu(Car.OTHER); check("CarPlay comes afterwards", back_now(), (props, Car.asked_menu)); ends_well()


def adaptercall(): adaptercamera(1)


def adaptercovered():
    """the display goes to something else then, and the menu says nothing of it"""
    adapted(takes=None, then=lambda: setattr(Plane, "covered", True)); advance(6000); check("it is not asked meanwhile", len(Car.asked_phone) == 1, Car.asked_phone); Plane.covered = False; check("CarPlay comes when it is over", back_now(12000), (props, Car.asked_menu)); ends_well()


def adaptermenu():
    """the driver opens the car's own CarPlay page then"""
    adapted(takes=None); check("it waits", until(kept_off, 100)); advance(300); Car.menu(3); advance(40)
    check("that counts: the screen is not noted as lent any more", Car.get(Car.SCREEN + 0x1C) != 1 and Car.get(Car.STATUS) == 3, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS))); advance(3500); check("nor later", Car.get(Car.SCREEN + 0x1C) != 1, Car.get(Car.SCREEN + 0x1C))


def adapterend():
    """the app is closed then"""
    adapted(takes=None); check("it waits", until(kept_off, 100)); advance(300); ends_well()


def adapterpulled():
    """the adapter is pulled out then"""
    adapted(takes=None); check("it waits", until(kept_off, 100)); advance(300); n = Car.says.count(3); Car.unplug(); advance(600); check("that is seen at once, and nobody is asked", props["car"] == 1 and Car.get(Car.SCREEN + 0x1C) == 0 and Car.says.count(3) == n, (props, Car.get(Car.SCREEN + 0x1C), Car.says))
    Car.connect(); check("and CarPlay comes with the next connection", back_now(12000), (props, Car.asked_menu)); ends_well()


def adapterhome():
    """the driver leaves full view then"""
    adapted(); check("it waits", until(kept_off, 100)); advance(300); place(3); advance(4000); check("this app stays, and the car's own page does not come", not Car.asked_menu and props["live"] == 0 and Car.get(Car.STATUS) == Car.OTHER, (Car.asked_menu, props, Car.took_at))
    check("the screen is the car's again", Car.get(Car.SCREEN + 0x1C) == 0 and not Car.stream, Car.get(Car.SCREEN + 0x1C)); place(4); press(2, 1); check("back in full view it comes", back_now(12000), props); ends_well()


def adapterleft(how=lambda: place(3)):
    """he leaves full view, or stops it, and the iPhone does not take the screen again: it is not asked for a screen that nobody wants"""
    adapted(takes=None); check("it waits", until(kept_off, 100)); advance(300); how(); check("the page says so at once", until(lambda: props["live"] == 0, 500), props); advance(7000)
    check("it is not asked any more", len(Car.asked_phone) == 1 and not Car.asked_menu, (Car.asked_phone, Car.asked_menu)); check("the screen is the car's again", Car.get(Car.SCREEN + 0x1C) == 0 and Car.get(Car.STATUS) == Car.OTHER and not Car.stream, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS)))
    place(4); press(2, 1); check("afterwards it opens as ever", back_now(12000), (props, Car.asked_menu)); ends_well()


def adapterstop(): adapterleft(lambda: press(2, 0))


def adapterstopgo():
    """he stops it and wants it again, both while it is waited for"""
    adapted(); advance(200); press(2, 0); advance(200); check("stopped", props["live"] == 0, props); press(2, 1); check("wanted again: the page says so at once", until(lambda: props["live"] == 1, 500), props); adapter_shown(); ends_well()


def adapterslow():
    """the decoder is still being opened when it gives the screen back"""
    gave = by_adapter(); Plane.busy_until = now + 2500; check("it gives the screen back", until(lambda: gave, 9000), (gave, props)); check("noted as lent soon after", until(kept_off, 200), Car.get(Car.SCREEN + 0x1C)); adapter_shown(12000); ends_well()


def adapternew():
    """a further session begins then, which may never take the screen: it is allowed once more"""
    adapted(takes=None); check("it waits", until(kept_off, 100)); advance(300); Car.tell(); check("the picture comes", back_now(15000), (props, Car.asked_menu)); advance(1000); ends_well()


def adapterseen():
    """pictures of a usual iPhone have been seen when it gives the screen back: it is let go, as ever"""
    connected(); live(); advance(2000); Car.put(Car.PHONE_SAYS, 2); Car.put(Car.SCREEN + 0x1C, 0); Car.stop(); advance(1500); check("the page is there again", props["live"] == 0 and Car.get(Car.SCREEN + 0x1C) == 0, props); advance(5000); check("and it is not asked again", props["live"] == 0 and len(Car.asked_phone) == 1, (props, Car.asked_phone))


def paged(**what):
    """seen in a car with an Ottocast U2-Air Pro (0.6.16): its own page is four whole pictures, and the first one was on the screen 0.17 s before it gave the screen back. 0.755 s after that it took it by itself"""
    gave = by_adapter(gives=2900, **what); Plane.holds = 3
    check("its page is seen, and then it gives the screen back", until(lambda: props["live"] == 2, 9000) and "at" in drawn and until(lambda: gave, 9000), (gave, props, drawn)); return gave


def adapterpage():
    paged(takes=755); check("the screen is noted as lent soon after, and the page is told", until(lambda: kept_off() and props["live"] == 1, 100), (Car.get(Car.SCREEN + 0x1C), props)); adapter_shown(); check("asked once", len(Car.asked_phone) == 1, Car.asked_phone); ends_well()


def adapterpagenever():
    """it does not take the screen again: it is asked again"""
    paged(takes=None); check("the picture comes", until(lambda: len(Car.asked_phone) == 2, 6000) and back_now(12000) and not Car.asked_menu, (Car.asked_menu, Car.asked_phone, props)); ends_well()


def adapterpagealways():
    """it never sends more than its page, however often it is asked"""
    paged(takes=None, times=99); advance(60000); n = len(Car.asked_phone); advance(20000)
    check("that does not go on for ever", props["live"] < 1 and len(Car.asked_phone) == n <= 6 and not Car.asked_menu, (props, Car.asked_phone)); ends_well()


def reverse_left():
    """an app before this one broke off while the camera was on: "CarPlay" is still noted"""
    connected(); Car.menu(0); advance(300); Car.put(Car.STATUS, 3); Car.put(Car.INPUT + 0x38, 0); press(2, 1); advance(5000)
    check("the phone is not asked during the camera", not Car.asked_phone and Plane.place is None and props["lent"] == 1, (Car.asked_phone, props))
    Car.menu(3); check("after it the picture comes, and not the unit's own page", until(lambda: props["live"] == 2, 6000) and not Car.asked_menu, (props, Car.asked_menu))


def reverse_cross():
    """a call comes during the camera, and is over between two looks of the app"""
    connected(); live(); advance(1500); Car.menu(0); advance(1000); check("lent", props["lent"] == 1, props)
    Car.crossing = 1; Car.menu(1); check("the picture comes back", until(lambda: props["live"] == 2, 6000) and not Car.crossing, (props, Car.crossing))
    advance(4000); check("and the page is told that it is over", props["lent"] == 0, props)


def replugged(first=0, away=1000, there=3000, home=False, after=lambda: None):
    """the iPhone's connection ends and comes back while the camera or a call has the screen: seen in a car by mazzarin. DiPO.exe then has the car as the owner, though the menu's last word is still the camera's"""
    connected(); live(); advance(2000); Car.menu(first); advance(2000)
    if home: place(3); advance(1000)
    Car.unplug(); advance(away); Car.connect(); advance(there); n = len(Car.says); after(); Car.menu(3); advance(300)
    check("the menu says CarPlay at the end: the car's own page is not called up", not Car.asked_menu, (Car.asked_menu, props))
    if home: advance(5000); place(4)
    check("and the picture is back", until(lambda: props["live"] == 2 and Car.stream, 9000) and not Car.asked_menu and tap(), (Car.asked_menu, props)); return n
def camerareplug(): replugged()
def camerareplugsoon():
    """each moment at which the camera can end around the iPhone's return"""
    replugged(there=350)
    for there in (0, 100, 290, 310, 420, 700, 1200, 2500):
        Car.asked_menu.clear(); advance(3000); Car.menu(0); advance(1500); Car.unplug(); advance(700); Car.connect(); advance(there); Car.menu(3)
        check("%d ms after it connects" % there, until(lambda: props["live"] == 2 and Car.stream, 12000) and not Car.asked_menu, (Car.asked_menu, props))
def camerareplughome(): replugged(home=True)
def camerareplugcall(): replugged(1)
def camerareplugmoment(): replugged(away=5)
def camerareplugafter():
    """the camera ends while the iPhone is still away"""
    connected(); live(); advance(2000); Car.menu(0); advance(2000); Car.unplug(); advance(1500); check("the page says that there is no iPhone", now_is("car", "live") == (1, 0), props)
    Car.menu(3); advance(1500); check("nothing is lent any more", Car.get(Car.SCREEN + 0x1C) == 0 and Car.get(Car.STATUS) not in (0, 1) and props["lent"] != 1, (Car.get(Car.SCREEN + 0x1C), Car.get(Car.STATUS), props))
    Car.connect(); check("the iPhone comes back: so does the picture", until(lambda: props["live"] == 2 and Car.stream, 9000) and not Car.asked_menu and tap(), (Car.asked_menu, props))
    Car.menu(0); advance(2000); Car.menu(3); check("and after the next camera", until(lambda: props["live"] == 2 and Car.stream, 9000) and not Car.asked_menu, (Car.asked_menu, props))
def camerareplugend():
    connected(); live(); advance(2000); Car.menu(0); advance(2000); Car.unplug(); advance(1000); Car.connect(); advance(2000); timers.clear(); threads.append(gui); gui.wake, gui.then = now, lambda: 0; advance(3000)
    check("the app is closed meanwhile: the menu's word is the camera's again", Car.get(Car.STATUS) == 0 and "exit 0" in the_log(), Car.get(Car.STATUS))


def camera_home(first=0):
    """full view is left by the key for the home screen while the camera or a call has the screen. Later the menu says "CarPlay" all the same"""
    props["live"] == 2 or live(); advance(1500); n = len(Car.says); Car.menu(first); advance(2000); place(3); advance(1000)
    check("on the home screen meanwhile: nothing is said, and there is no picture", Car.says[n:] == [] and Plane.place is None and not Car.stream and props["live"] == 0, (Car.says[n:], Plane.place, props))
    return n


def not_called(n, name): check(name + ": the car's own page is not called up, and the car has the screen", not Car.asked_menu and not Car.stream and not Car.says[n:] and Car.get(Car.SCREEN + 0x1C) == 0 and props["live"] == 0 and props["lent"] == 0, (Car.asked_menu, Car.says[n:], Car.get(Car.SCREEN + 0x1C), props))
def full_again(): place(4); return until(lambda: props["live"] == 2 and Car.stream, 6000) and not Car.asked_menu


def camerahome():
    connected()
    for first, name in ((0, "the camera is over"), (1, "a call is over")):
        n = camera_home(first); Car.menu(3); advance(5000); not_called(n, name)
        check("and in full view CarPlay is back", full_again(), (props, Car.says[n:]))


def camerahomeback():
    connected(); n = camera_home(); place(4); advance(1500)
    check("in full view again, and the camera is still on: it is waited for", props["live"] == 1 and not Car.says[n:] and Plane.place is None and Car.knows(), (props, Car.says[n:]))
    Car.menu(3); check("after it the picture is back", until(lambda: props["live"] == 2, 6000) and not Car.asked_menu, (props, Car.says[n:]))


def camerahomecall():
    connected(); n = camera_home(); Car.menu(1); advance(2000); Car.menu(0); advance(2000); Car.menu(3); advance(5000); not_called(n, "a call too, and both are over")
    check("and in full view CarPlay is back", full_again(), props)


def camerahomeend():
    connected(); n = camera_home(); end_it(); advance(3000)
    check("then the app ends: the camera is noted again, and nothing is said", "exit 0" in the_log() and Car.get(Car.STATUS) == 0 and Car.get(Car.SCREEN + 0x1C) == 1 and not Car.says[n:], (Car.get(Car.STATUS), Car.says[n:]))
    Car.menu(3); advance(1500); check("and the car's own CarPlay page comes after it as ever", Car.asked_menu)


def camerahomeother():
    connected(); n = camera_home(); Car.menu(2); advance(4000); not_called(n, "the radio comes after it"); check("and that is noted", Car.get(Car.STATUS) == 2, Car.get(Car.STATUS))
    check("in full view CarPlay is back", full_again(), props)


def camerahomeunplug():
    connected(); camera_home(); Car.unplug(); advance(1000); Car.menu(Car.OTHER); advance(2000); place(4); Car.connect()
    check("the iPhone is unplugged meanwhile: the next one opens as ever", until(lambda: props["live"] == 2, 9000), props)


def early4():
    put(HOME + "data\\dim-60"); put(HOME + "data\\dim-chip"); put(HOME + "data\\map-try"); Dim.begin(); start(); place(3); press(2, 1); advance(500); Dim.server(); advance(500)
    Car.connect(); soon_done.clear(); Car.hum(); Car.put(Car.SESSION, 3); Dim.connect(); advance(400); Car.put(Car.SESSION, 4); Car.first_word(); then = now
    until(lambda: 3 in Car.says, 4000); check("an iPhone that has just connected is asked a second later: at once, the unit's own CarPlay page came", 950 <= now - then <= 1200, now - then)
    check("the choice of the video chip from 0.3.0 does not count any more", until(lambda: props["dim"] == 5, 5000) and "decoding on the processor" in the_log(), props)
    end_it(); check("an orderly end is not taken for one that the map has caused", not [f for f in os.listdir(real(HOME + "data")) if f.startswith(("map-try", "key-try"))], os.listdir(real(HOME + "data")))


def counting():
    """how much the program does for each picture, and for each second without one: read by test_speed.py. Counts, not times: the same on every PC"""
    def code(_uc, _at, size, _): work["code"] += size
    def write(_uc, _kind, _at, size, _value, _): work["written"] += size

    def measure(name, ms):
        for k in work: work[k] = 0
        late.clear(); came_, decoded, shown = len(Car.sent), len(Decoder.given), drawn.get("n", 0)
        advance(ms)
        got = dict(work, seconds=ms / 1000, came=len(Car.sent) - came_, decoded=len(Decoder.given) - decoded, drawn=drawn.get("n", 0) - shown, latest=max(late, default=0))
        print("count", name, json.dumps(got))

    uc.hook_add(UC_HOOK_BLOCK, code, begin=base, end=base + 0xFFFFFF)       # before anything runs: what is translated already is not counted
    if STORY != "speedmap":                                 # with these on, the emulator cannot run the map's decoder
        for at, size in ((HEAP, HEAP_SIZE), (Share.AT, Share.SIZE)): uc.hook_add(UC_HOOK_MEM_WRITE, write, begin=at, end=at + size - 1)
    put(HOME + "data\\share-good")                          # as it is from the second start on
    return measure


def speed():
    measure = counting()
    start(); place(4); advance(3000); measure("waiting", 4000)
    Car.connect(); advance(1200); live(); measure("first pictures", 500)      # these are copied in both ways in turn, later ones only in the unit's, as time stands still here
    advance(3000); measure("full view", 2000)
    place(3); advance(2000); measure("tile", 2000)
    place(2); advance(4000); measure("closed", 4000)


def speedmap():
    """full view with the iPhone's map on the driver display, 30 a second. What is written to memory is not counted"""
    measure = counting()
    map_on(30); advance(1200); live(); until(lambda: props["dim"] == 5, 3000); advance(2000)
    measure("full view and map", 2000)


print("----", CASE)
globals()[STORY]()
broken = [hex(a) for a, n in sizes.items() if bytes(uc.mem_read(a + n, 16)) != b"\xA5" * 16]
check("no write behind a block of memory", not broken, broken)
errors = [x for x in the_log().splitlines() if "ERROR" in x or " there is no " in x]
if VERBOSE: print(the_log())
check("no errors in the log but those expected", STORY in ("slowpagebad", "slowpagetwice", "slowpagedies", "unaskedbusy", "unaskedmore", "ownbusy", "ownturn", "ownback", "ownend", "adapteralways", "drawncut", "drawnturn", "drawnpile", "drawnfails", "mapslow", "mapwrong", "mapdeaf", "mapother", "mapdown", "maptries", "mapdriver", "sharedown", "sharetwice", "directstart", "broken", "silent", "busy", "lastcall", "secondchance", "nothing", "gone", "stale", "other", "othernone", "wrongplaces", "pinchother", "closed", "refused", "race", "race2", "toolate", "slow", "strange", "nolist", "notjoined", "nokey", "camerafirst", "covered", "notmade", "reverse_late", "rejoinpending", "rejoinsilent", "rejoinmutekept", "rejoinendjam", "rejoinlost", "rejointired", "rejoinmend", "rejoinmend2", "reverse_jam", "rejoinjam", "beginjam", "beginlost", "crossed") or CASE == "map_new" or not errors, errors)
sys.exit(1 if fails else 0)
