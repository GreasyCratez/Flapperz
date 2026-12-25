#!/usr/bin/env python3
"""Compile and run Flapperz C++ game engine & DSP unit tests."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
SDK = os.path.abspath(os.environ.get("MPC_SDK") or os.path.join(PROJ, "..", ".."))


def find_zig_cxx():
    # Use the SDK's zigenv python or system zig
    zigenv = os.path.join(SDK, ".sdk-tools", "zigenv", "Scripts", "python.exe" if os.name == "nt" else "python")
    if os.path.isfile(zigenv):
        return [zigenv, "-m", "ziglang", "c++"]
    return [sys.executable, "-m", "ziglang", "c++"]


def main():
    out_dir = os.path.join(PROJ, "build", "tests")
    os.makedirs(out_dir, exist_ok=True)
    failed = 0
    for name in ("test_flapperz", "test_motion"):
        exe = os.path.join(out_dir, name + (".exe" if os.name == "nt" else ""))
        src = os.path.join(PROJ, "tests", name + ".cpp")
        cmd = find_zig_cxx() + ["-std=c++17", "-O2", "-Wall", "-Wextra", "-I", os.path.join(SDK, "framework"), src, "-o", exe]
        failed |= subprocess.call(cmd) or subprocess.call([exe])
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
