"""Optional RGB preview backend for use in Blender's bundled Python."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ..core import Scene


class WorkbenchRenderer:
    """Render one scene in isolation, without editing the user's Blender objects.

    Colors are linear RGB keyed by group. Key 0 is the background.
    """

    pixel_format = "rgb24"

    def __init__(
        self, width=960, height=540, *, light="STUDIO", palette=None, near=0.01, aa="8"
    ):
        if not all(isinstance(n, int) and 4 <= n <= 65536 for n in (width, height)):
            raise ValueError("Use integer Workbench dimensions from 4 to 65536")
        if light not in ("FLAT", "STUDIO", "MATCAP"):
            raise ValueError("Choose FLAT, STUDIO or MATCAP")
        if not np.isfinite(near) or near <= 0:
            raise ValueError("Use a positive near plane")
        if aa not in ("OFF", "FXAA", "5", "8", "11", "16", "32"):
            raise ValueError("Invalid Workbench AA")
        self.aa = aa
        self.width, self.height = width, height
        self.aspect, self.light, self.near = width / height, light, near
        self.palette = {0: (0.93, 0.92, 0.87), 1: (0.05, 0.14, 0.22)}
        for group, rgb in (palette or {}).items():
            if not isinstance(group, int) or not 0 <= group <= 255:
                raise ValueError("Use group IDs 0..255")
            if len(rgb) != 3 or not all(0 <= v <= 1 for v in rgb):
                raise ValueError("Use linear RGB triples in 0..1")
            self.palette[group] = tuple(rgb)

    def render(self, scene: Scene) -> np.ndarray:
        if not np.isclose(self.aspect, scene.camera.aspect):
            raise ValueError("Camera aspect must match renderer.width / renderer.height")
        try:
            import bpy
            from mathutils import Matrix
        except ImportError as exc:
            raise RuntimeError(
                "Run Workbench inside Blender with -b -P examples/workbench.py"
            ) from exc

        # Track only datablocks created for this sample. Reused instances share a mesh.
        data = bpy.data
        view = data.scenes.new("Inkbeat Frame")
        owned = [view]
        try:
            view.render.engine = "BLENDER_WORKBENCH"
            view.render.resolution_x = self.width
            view.render.resolution_y = self.height
            view.render.resolution_percentage = 100
            view.render.image_settings.file_format = "PNG"
            view.render.image_settings.color_mode = "RGB"
            view.render.dither_intensity = 0
            view.view_settings.view_transform = "Standard"
            view.world = data.worlds.new("Inkbeat Background")
            owned.append(view.world)
            view.world.color = self.palette[0]
            view.display.render_aa = self.aa
            shading = view.display.shading
            shading.light = self.light
            shading.color_type = "OBJECT"
            shading.background_type = "WORLD"

            def link(block, matrix):
                obj = data.objects.new("Inkbeat", block)
                owned.append(obj)
                view.collection.objects.link(obj)
                obj.matrix_world = Matrix(matrix.tolist())
                return obj

            lens = data.cameras.new("Inkbeat Camera")
            owned.append(lens)
            lens.sensor_fit = "HORIZONTAL"
            lens.sensor_width = 36
            lens.lens = scene.camera.lens
            lens.clip_start = self.near
            view.camera = link(lens, np.linalg.inv(scene.camera.view))
            meshes = {}
            for geometry, transform, group in scene.instances:
                if geometry not in meshes:
                    mesh = data.meshes.new("Inkbeat Geometry")
                    owned.append(mesh)
                    mesh.from_pydata(geometry.vertices.tolist(), [], geometry.faces.tolist())
                    mesh.update()
                    meshes[geometry] = mesh
                obj = link(meshes[geometry], transform)
                obj.color = (*self.palette.get(group, self.palette[1]), 1.0)

            # Read the display-transformed bytes through Blender's own PNG reader.
            with TemporaryDirectory() as tmp:
                view.render.filepath = str(Path(tmp) / "frame.png")
                bpy.ops.render.render(scene=view.name, write_still=True)
                image = data.images.load(view.render.filepath, check_existing=False)
                owned.append(image)
                image.colorspace_settings.name = "Non-Color"
                rgba = np.empty((self.height, self.width, 4), np.float32)
                image.pixels.foreach_get(rgba.ravel())
                return np.rint(255 * rgba[::-1, :, :3]).astype(np.uint8)
        finally:
            data.batch_remove(ids=owned)
