# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""Parse-only Groovy oracle (REQ-45). Renders templates, checks CONVERSION phase.

Usage: python parse_phase.py <scripts-dir> [--mutate]
Skips cleanly with reason MSOSA Groovy not available. MSOSA home resolves at
runtime: MSOSA_HOME env first, then Windows registry MSOSA install location,
then Program Files glob; no install folder name hardcoded.
"""
from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path


def _candidate_homes() -> list[str]:
    homes: list[str] = []
    env = os.environ.get("MSOSA_HOME", "")
    if env:
        homes.append(env)
    try:
        import winreg as _wr

        for hive, sub in ((_wr.HKEY_LOCAL_MACHINE, r"SOFTWARE\\Magic Systems"),
                          (_wr.HKEY_LOCAL_MACHINE, r"SOFTWARE\\WOW6432Node\\Magic Systems")):
            try:
                with _wr.OpenKey(hive, sub) as key:
                    i = 0
                    while True:
                        try:
                            name = _wr.EnumKey(key, i)
                        except OSError:
                            break
                        i += 1
                        try:
                            with _wr.OpenKey(key, name) as subkey:
                                loc, _ = _wr.QueryValueEx(subkey, "InstallLocation")
                                if loc:
                                    homes.append(str(loc))
                        except OSError:
                            continue
            except OSError:
                continue
    except ImportError:
        pass
    for pattern in (r"C:\Program Files\Magic Systems*Architect",
                    r"C:\Program Files (x86)\Magic Systems*Architect"):
        homes.extend(glob.glob(pattern))
    seen: list[str] = []
    for h in homes:
        if h and h not in seen:
            seen.append(h)
    return seen


def _resolve_java() -> tuple[str, str] | None:
    for home in _candidate_homes():
        jar = Path(home) / "plugins" / "com.nomagic.magicdraw.automaton" / "lib" / "groovy-5.0.0.jar"
        jre = Path(home) / "jre" / "bin" / "java.exe"
        if jar.is_file() and jre.is_file():
            return str(jre), str(jar)
    return None


def main(argv: list[str]) -> int:
    scripts_dir = Path(argv[1]) if len(argv) > 1 else Path(".")
    mutate = "--mutate" in argv
    resolved = _resolve_java()
    if resolved is None:
        print("SKIP: MSOSA Groovy not available (no MSOSA install resolves at runtime)")
        return 77
    jre, jar = resolved
    helper = Path(__file__).resolve().parent / "parse_phase.groovy"
    if mutate:
        for f in scripts_dir.glob("*.groovy"):
            text = f.read_text(encoding="utf-8")
            stripped = text.replace("'", "", 1)
            f.write_text(stripped, encoding="utf-8")
    proc = subprocess.run([jre, "-cp", jar, "groovy.ui.GroovyMain",
                           str(helper), str(scripts_dir)],
                          capture_output=True, text=True, timeout=120)
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip()[:500])
    return 0 if "parse_fail=0" in proc.stdout else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
