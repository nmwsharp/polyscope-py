import unittest

import numpy as np

import polyscope as ps


class TestQuantities(unittest.TestCase):
    def tearDown(self):
        ps.remove_everything()

    def test_quantity_objects_and_lookup(self):
        pts = np.random.rand(10, 3).astype(np.float32)
        pc = ps.register_point_cloud("pc", pts)

        self.assertFalse(pc.has_quantity("s"))

        sq = pc.add_scalar_quantity("s", np.linspace(0.0, 1.0, 10, dtype=np.float32))
        cq = pc.add_color_quantity("c", np.zeros((10, 3), dtype=np.float32))
        vq = pc.add_vector_quantity("v", np.ones((10, 3), dtype=np.float32))
        pq = pc.add_parameterization_quantity("uv", np.zeros((10, 2), dtype=np.float32))
        lq = pc.add_index_labels()

        # has_quantity / get_quantity round-trip with concrete wrapper types
        self.assertTrue(pc.has_quantity("s"))
        self.assertIsInstance(pc.get_quantity("s"), ps.PointCloudScalarQuantity)
        self.assertIsInstance(pc.get_quantity("c"), ps.PointCloudColorQuantity)
        self.assertIsInstance(pc.get_quantity("v"), ps.PointCloudVectorQuantity)
        self.assertIsInstance(pc.get_quantity("uv"), ps.PointCloudParameterizationQuantity)
        self.assertIsInstance(pc.get_quantity(lq.get_name()), ps.IntegerLabelQuantity)

        # Smoke test common setters/getters
        sq.set_enabled(True)
        self.assertTrue(sq.is_enabled())
        sq.set_color_map("plasma")
        self.assertEqual(sq.get_color_map(), "plasma")
        sq.set_map_range((-1.0, 2.0))
        sq.reset_map_range()
        sq.set_isolines_enabled(True)
        sq.set_isoline_style("contour")
        sq.set_isoline_period(0.25)

        cq.set_enabled(True)
        vq.set_length(0.25, relative=False)
        vq.set_radius(0.01, relative=False)
        vq.set_color((0.2, 0.4, 0.6))
        vq.set_material("wax")

        pq.set_style("grid")
        pq.set_grid_colors(((0.1, 0.2, 0.3), (0.4, 0.5, 0.6)))
        pq.set_checker_size(0.5)

        lq.set_color((0.9, 0.1, 0.2))
        lq.set_size(1.5)

        ps.show(2)
        vq.remove()
        self.assertFalse(pc.has_quantity("v"))

    def test_specialized_and_floating_quantities(self):
        # SurfaceMesh texture + parameterization subtype lookup
        verts = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], dtype=np.float32)
        faces = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
        sm = ps.register_surface_mesh("sm", verts, faces)
        pq = sm.add_parameterization_quantity("uv", np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=np.float32))
        tsq = sm.add_scalar_quantity("ts", np.zeros((4, 4), dtype=np.float32), defined_on="texture", param_name="uv")
        self.assertIsInstance(sm.get_quantity("ts"), ps.SurfaceMeshTextureScalarQuantity)
        tsq.set_filter_mode("nearest")
        pq.set_island_labels(np.array([0.0, 1.0], dtype=np.float32))
        self.assertIsInstance(pq.create_curve_network_from_seams("seams"), ps.CurveNetwork)

        # VolumeGrid node scalar subtype lookup
        vg = ps.register_volume_grid("vg", (4, 4, 4), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
        vg_q = vg.add_scalar_quantity("sdf", np.linspace(-1.0, 1.0, 64, dtype=np.float32).reshape(4, 4, 4))
        self.assertIsInstance(vg.get_quantity("sdf"), ps.VolumeGridNodeScalarQuantity)
        vg_q.set_isosurface_viz_enabled(True)
        vg_q.set_isosurface_level(0.1)
        self.assertIsInstance(vg_q.register_isosurface_as_mesh("iso"), ps.SurfaceMesh)

        # Floating quantities
        img_s = np.zeros((8, 10), dtype=np.float32)
        img_rgb = np.zeros((8, 10, 3), dtype=np.float32)
        siq = ps.add_scalar_image_quantity("siq", img_s)
        driq = ps.add_depth_render_image_quantity("driq", img_s, img_rgb)
        self.assertTrue(ps.has_floating_quantity("siq"))
        self.assertIsInstance(ps.get_floating_quantity("siq"), ps.ScalarImageQuantity)
        self.assertIsInstance(ps.get_floating_quantity("driq"), ps.DepthRenderImageQuantity)
        siq.set_transparency(0.75)
        driq.set_color((0.2, 0.5, 0.8))

        ps.show(2)
        siq.remove()
        self.assertFalse(ps.has_floating_quantity("siq"))
