"""一键生成全部原创美术 / 音频 / 布局数据。

用法：
    python tools/art/generate_all.py                 # 全部生成
    python tools/art/generate_all.py --only layout   # 仅重新生成布局数据
    python tools/art/generate_all.py --only chars,town
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ART_DIR = Path(__file__).resolve().parent
ROOT = ART_DIR.parents[1]


def run(script: str, *args: str) -> None:
    t0 = time.time()
    cmd = [sys.executable, str(script), *args]
    res = subprocess.run(cmd, cwd=str(ROOT))
    if res.returncode != 0:
        raise SystemExit(f"FAILED: {script}")
    print(f"  -> {Path(script).name} done in {time.time() - t0:.1f}s")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="", help="逗号分隔：layout,data,chars,town,interiors,effects,audio")
    args = parser.parse_args()
    only = {s.strip() for s in args.only.split(",") if s.strip()}

    def want(name: str) -> bool:
        return not only or name in only

    steps = [
        ("layout", ART_DIR / "layout.py"),
        ("data", ROOT / "tools" / "gen_data.py"),
        ("chars", ART_DIR / "generate_characters.py"),
        ("town", ART_DIR / "generate_town.py"),
        ("interiors", ART_DIR / "generate_interiors.py"),
        ("effects", ART_DIR / "generate_effects.py"),
        ("audio", ART_DIR / "generate_audio.py"),
    ]
    for name, script in steps:
        if want(name):
            print(f"[generate] {name}")
            run(str(script))
    print("all art assets generated")


if __name__ == "__main__":
    main()
