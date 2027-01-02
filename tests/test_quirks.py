#!/usr/bin/env python3
"""core/quirks.c, which quirks hold for what is connected, built for the PC (quirks_test.c).

  python tests/test_quirks.py                         needs: pip install ziglang"""
import os
import subprocess
import sys

T = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(T), "build", "host")
os.makedirs(OUT, exist_ok=True)
exe = os.path.join(OUT, "quirks_test" + (".exe" if os.name == "nt" else ""))
more = [] if os.name == "nt" else ["-I" + os.path.join(T, "host30", "posix")]
subprocess.check_call([sys.executable, "-m", "ziglang", "cc", "-O1", "-w", "-I" + os.path.join(T, "host30"), *more, os.path.join(T, "quirks_test.c"), "-o", exe])
sys.exit(subprocess.run([exe], timeout=60).returncode)
