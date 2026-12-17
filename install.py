"""Adds the `pillow` provider to a memorybench checkout (github.com/supermemoryai/memorybench).

    python3 install.py path/to/memorybench

Copies provider/index.ts to src/providers/pillow/ and registers it in the three places memorybench lists providers,
then applies longmemeval-m.patch (memorybench at commit 5d50af4).
Safe to run twice.
"""

import shutil
import subprocess
import sys
from pathlib import Path

mb = Path(sys.argv[1] if len(sys.argv) > 1 else "memorybench").resolve()
here = Path(__file__).parent
(mb / "src/providers/pillow").mkdir(parents=True, exist_ok=True)
shutil.copy(here / "provider/index.ts", mb / "src/providers/pillow/index.ts")


def patch(rel: str, old: str, new: str) -> None:
    f = mb / rel
    s = f.read_text()
    if new in s:
        return
    if s.count(old) != 1:
        raise SystemExit(f"{rel}: could not find where to register the provider; memorybench may have changed")
    f.write_text(s.replace(old, new))


patch("src/providers/index.ts", 'import { RAGProvider } from "./rag"\n',
      'import { RAGProvider } from "./rag"\nimport { PillowProvider } from "./pillow"\n')
patch("src/providers/index.ts", "  rag: RAGProvider,\n}", "  rag: RAGProvider,\n  pillow: PillowProvider,\n}")
patch("src/types/provider.ts", '| "filesystem" | "rag"', '| "filesystem" | "rag" | "pillow"')
patch("src/utils/config.ts", "    default:\n      throw new Error(`Unknown provider: ${provider}`)",
      '    case "pillow":\n      return { apiKey: "", baseUrl: process.env.PILLOW_URL || "http://127.0.0.1:8090" }\n'
      "    default:\n      throw new Error(`Unknown provider: ${provider}`)")
# LongMemEval-M: memorybench ships LongMemEval-S only. The patch adds `[benchmark] variant = "m"` (the authors' M file,
# pinned by sha256), a loader that reads the 2.7 GB file in chunks, and chunked hashing of pinned files.
if "longmemeval_m" not in (mb / "src/orchestrator/settings.ts").read_text():
    subprocess.run(["git", "apply", str(here / "longmemeval-m.patch")], cwd=mb, check=True)
print(f"pillow provider and LongMemEval-M installed in {mb}")
