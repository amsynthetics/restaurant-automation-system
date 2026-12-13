#!/usr/bin/env python3
"""Architecture boundary checker (G4): koi module doosre module ki internal
file import nahi kar sakta; sirf doosre module ka public api aur shared_kernel
allowed hai. Usage: python3 architecture_check.py [modules_dir]"""
import pathlib, re, sys
root = pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else pathlib.Path(__file__).parent.parent/"modules"
violations=[]
for py in sorted(root.rglob("*.py")):
    owner = py.relative_to(root).parts[0]
    for line in py.read_text().splitlines():
        m = re.match(r"\s*(?:from|import)\s+modules\.(\w+)\.(\w+)", line)
        if m and m.group(1)!=owner and m.group(2)=="internal":
            violations.append(f"{py.relative_to(root)}: '{line.strip()}' — doosre module ki internal import mana hai")
if violations:
    for v in violations: print("FAIL", v)
    sys.exit(1)
print(f"PASS architecture: {root.name}/ mein koi boundary violation nahi")
