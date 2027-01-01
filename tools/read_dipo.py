#!/usr/bin/env python3
"""Reads a DiPO.exe and compares it with the table BUILDS in core/dipo.c: python3 -I tools/read_dipo.py path/to/DiPO.exe

A known build: is each of our places used by its code, and is `ui` where its table of imports has it?
An unknown one: a row to begin with, if all nine places are there when they are moved by the same amount. That is a proposal and no proof: before it goes into the table, the code
around each place has to be read (docs/how-it-works.md, "Another DiPO.exe").

Or the line that the app shows in a car whose build is not known: python3 -I tools/read_dipo.py 78D72916 4971FD1F-16 BF124 7FC789C7
It prints the finished row if the code is the same as that of a build that we know, and otherwise says what is missing.
Nothing is written, and the file of the car stays where it is."""
import os
import re
import struct
import sys
from collections import Counter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODE, CODE_END, PLACES = 0x1E000, 0x38000, ("status", "client", "session", "ask_kind", "screen", "input", "ask", "ask_not", "stream")
MOST_MOVED, UI_USED = 0x20000, 0x257D8
SAME_CODE = {0x4971FD1F: 0x7FC789C7, 0x0F5D5C05: 0x823C0420}       # the sum of its code without addresses, for each build whose file we have read
UI_ELSEWHERE = {0x0F5D5C05}                            # its code has something else at UI_USED, so the third number of the line is not `ui`


class Program:
    def __init__(self, data):
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        if data[:2] != b"MZ" or data[pe:pe + 4] != b"PE\0\0": sys.exit("this is no program for Windows")
        opt, count, extra = pe + 24, struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
        self.base, self.imports = struct.unpack_from("<I", data, opt + 28)[0], struct.unpack_from("<I", data, opt + 104)[0]
        parts = [struct.unpack_from("<4I", data, opt + extra + 40 * i + 8) for i in range(count)]
        self.memory = bytearray(max(at + max(size, raw) for size, at, raw, _ in parts))
        for _, at, raw, file_at in parts: self.memory[at:at + raw] = data[file_at:file_at + raw]

    def word(self, at): return struct.unpack_from("<I", self.memory, at - self.base)[0]

    def text(self, at): return bytes(self.memory[at - self.base:self.memory.index(b"\0", at - self.base)]).decode("latin-1")

    def slot(self, name):
        """where the address of an imported function is put"""
        table = self.base + self.imports
        while self.word(table + 12):
            names, slots, k = self.base + (self.word(table) or self.word(table + 16)), self.base + self.word(table + 16), 0
            while entry := self.word(names + 4 * k):
                if not entry >> 31 and self.text(self.base + entry + 2) == name: return slots + 4 * k
                k += 1
            table += 20
        return 0


def bare(word, at):
    """a word of the code without what depends on where things lie, as in core/other.c"""
    if 0x10000 <= word < 0x100000: return 0
    if word & 0x0E000000 != 0x0A000000: return word
    to = at + 8 + 4 * ((word & 0xFFFFFF) - ((word & 0x800000) << 1))
    return word if CODE <= to < CODE_END else word & 0xFF000000


def sum_of(words):
    total = 0x811C9DC5
    for w in words: total = (total ^ w) * 0x01000193 & 0xFFFFFFFF
    return total


def table():
    with open(os.path.join(HERE, "core", "dipo.c"), encoding="utf-8") as f: rows = re.search(r"BUILDS\[\] = \{\n(.*?)\n\};", f.read(), re.S)[1]
    out = {}
    for row in re.findall(r"^\s*\{ (.*?) \}", rows, re.M):
        cells = row.split(", ")
        out[int(cells[0], 16)] = [int(c, 0) for c in cells[1:-1]], cells[-1]
    return out


def row_from(line):
    m = re.fullmatch(r"([0-9A-F]{1,8}) (?:NONE|([0-9A-F]{1,8})([+-]\d+)) ([0-9A-F]{1,8}) ([0-9A-F]{1,8})", line.upper())
    if not m: sys.exit("this is not the line that the app shows: " + line)
    total, ui, code, known = int(m[1], 16), int(m[4], 16), int(m[5], 16), table()
    if total in known: sys.exit("%08X is in the table already" % total)
    if not m[2]: sys.exit("NO ROW: our places do not fit. Its DiPO.exe is needed")
    like, moved = int(m[2], 16), int(m[3])
    if like not in known: sys.exit("NO ROW: %08X is not in the table. Was the line read correctly?" % like)
    alike = [b for b, s in SAME_CODE.items() if s == code]
    if not alike: sys.exit("NO ROW: its code is not that of a build whose file we have read, so the places are not proven. Its DiPO.exe is needed")
    if alike[0] in UI_ELSEWHERE: sys.exit("NO ROW: the code is the same as %08X, so the nine places are right. But %X is not its `ui`, as that code has something else at %X. Its DiPO.exe is needed for `ui`" % (alike[0], ui, UI_USED))
    row, kind = known[like]
    if known[alike[0]][1] != kind: sys.exit("NO ROW: the places are like %08X, but the code is that of %08X. Was the line read correctly?" % (like, alike[0]))
    print("the same code as %08X: this row goes into BUILDS in core/dipo.c" % alike[0])
    print("  { 0x%08X, %s, 0x%X, %s, %s }," % (total, ", ".join("0x%X" % (at + moved) for at in row[:9]), ui, ", ".join(["0x%X" % v for v in row[10:12]] + [str(v) for v in row[12:]]), kind))


def main():
    if len(sys.argv) in (2, 5) and not os.path.exists(sys.argv[1]): return row_from(" ".join(sys.argv[1:]))
    if len(sys.argv) != 2: sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f: p = Program(f.read())
    words = [p.word(at) for at in range(CODE, CODE_END, 4)]
    used, total = Counter(words), sum_of(words)
    ui, known = p.slot("dipo_command_request_ui"), table()
    print("checksum %08X, loaded at %x, ui 0x%X; its code without addresses: %08X, and the word at %X is %X" % (total, p.base, ui, sum_of(bare(w, CODE + 4 * i) for i, w in enumerate(words)), UI_USED, p.word(UI_USED)))
    if total in known:
        row, kind = known[total]
        print("in the table, as %s" % kind)
        for name, at in zip(PLACES, row): print("  %-8s 0x%X, used %d times" % (name, at, used[at]))
        wrong = [n for n, at in zip(PLACES, row) if not used[at]] + (["ui"] if row[9] and row[9] != ui else [])
        sys.exit("WRONG in the table: " + ", ".join(wrong) if wrong else 0)
    found = {}
    for row, kind in known.values():
        for moved in range(-MOST_MOVED, MOST_MOVED + 4, 4):
            places = tuple(at + moved for at in row[:9])
            if all(used[at] for at in places): found.setdefault(places, (kind, moved, row))
    print("not in the table; %d proposals" % len(found))
    for places, (kind, moved, row) in found.items():
        print("  like a build with %s, moved by %d; used %s times\n  { 0x%08X, %s, %s, %s }," % (kind, moved, " ".join(str(used[at]) for at in places), total,
              ", ".join("0x%X" % at for at in places), "0x%X" % ui if row[9] else "0", ", ".join(["0x%X" % v for v in row[10:12]] + [str(v) for v in row[12:]] + [kind])))
    sys.exit(1)


if __name__ == "__main__":
    main()
