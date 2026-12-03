#!/usr/bin/env python3
"""Run unittest suites across all skills in atlas-epub-skills."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS = [
    "web-to-markdown",
    "mark-everything-down",
    "batch-translator",
    "book-cover-generate",
    "epub-book-publish",
]

RUNNER = """
import json, os, sys, unittest
from pathlib import Path
root = Path(sys.argv[1]).resolve()
os.chdir(root)
sys.path.insert(0, str(root / 'scripts'))
sys.path.insert(0, str(root))
suite = unittest.defaultTestLoader.discover(str(root / 'tests'))
result = unittest.TextTestRunner(verbosity=1).run(suite)
receipt = {
    'skill': root.name,
    'tests': result.testsRun,
    'failures': len(result.failures),
    'errors': len(result.errors),
    'skipped': len(result.skipped),
    'passed': result.wasSuccessful() and result.testsRun > 0,
}
print('ATLAS_TEST_RESULT=' + json.dumps(receipt), flush=True)
sys.exit(0 if receipt['passed'] else 1)
"""


def main() -> int:
    selected = sys.argv[1:] or SKILLS
    receipts = []
    failed = False
    for name in selected:
        skill_dir = REPO_ROOT / "skills" / name
        print(f"\n=== Running tests: {name} ===", flush=True)
        proc = subprocess.run(
            [sys.executable, "-c", RUNNER, str(skill_dir)],
            text=True,
        )
        if proc.returncode != 0:
            failed = True
        receipts.append({"skill": name, "returncode": proc.returncode})
    print("\n=== Summary ===")
    print(json.dumps(receipts, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
