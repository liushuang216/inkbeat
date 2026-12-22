"""Run inside Blender to prepare a standalone copy of the example for distribution."""

import sys
from pathlib import Path


def main():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from inkbeat._blender_scene import save_copy

    if not bpy.data.filepath or any(bpy.utils.blend_paths(packed=False)):
        raise ValueError("Use a self-contained .blend with packed resources")
    save_copy(Path(sys.argv[-1]), compress=False)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
