"""Entry point for Blender's bundled Python. Only imports the installed Inkbeat package."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from inkbeat.cli import main

    if main(sys.argv[sys.argv.index("--") + 1 :], inside_blender=True):
        raise RuntimeError("Inkbeat Workbench export failed")
