import unittest

import numpy as np

import polyscope as ps

from helpers import test_transforms, test_viewport_visibility_helper


class TestPointCloud(unittest.TestCase):
    def generate_points(self, n_pts=10):
        np.random.seed(777)
        return np.random.rand(n_pts, 3)

    def test_add_remove(self):
        # add
        p = ps.register_point_cloud("test_cloud", self.generate_points())
        self.assertTrue(ps.has_point_cloud("test_cloud"))
        self.assertFalse(ps.has_point_cloud("nope"))
        self.assertEqual(p.n_points(), 10)

        # remove by name
        ps.register_point_cloud("test_cloud2", self.generate_points())
        ps.remove_point_cloud("test_cloud2")
        self.assertTrue(ps.has_point_cloud("test_cloud"))
        self.assertFalse(ps.has_point_cloud("test_cloud2"))

        # remove by ref
        c = ps.register_point_cloud("test_cloud2", self.generate_points())
        c.remove()
        self.assertTrue(ps.has_point_cloud("test_cloud"))
        self.assertFalse(ps.has_point_cloud("test_cloud2"))

        # get by name
        ps.register_point_cloud("test_cloud3", self.generate_points(n_pts=10))
        p = ps.get_point_cloud("test_cloud3")  # should be wrapped instance, not underlying PSB instance
        self.assertTrue(isinstance(p, ps.PointCloud))

        ps.remove_all_structures()

    def test_index_labels(self):
        p = ps.register_point_cloud("test_cloud", self.generate_points())
        p.add_index_labels(color=(0, 0, 1))
        ps.show(3)
        ps.remove_all_structures()

    def test_render(self):
        ps.register_point_cloud("test_cloud", self.generate_points())
        ps.show(3)
        ps.remove_all_structures()

    def test_options(self):
        p = ps.register_point_cloud("test_cloud", self.generate_points())

        # Set enabled
        p.set_enabled()
        p.set_enabled(False)
        p.set_enabled(True)
        self.assertTrue(p.is_enabled())

        # Radius
        p.set_radius(0.01)
        p.set_radius(0.1, relative=False)
        self.assertAlmostEqual(0.1, p.get_radius())

        # Render mode
        p.set_point_render_mode("sphere")
        self.assertEqual("sphere", p.get_point_render_mode())
        p.set_point_render_mode("quad")
        self.assertEqual("quad", p.get_point_render_mode())

        # Color
        color = (0.3, 0.3, 0.5)
        p.set_color(color)
        ret_color = p.get_color()
        for i in range(3):
            self.assertAlmostEqual(ret_color[i], color[i])

        # Material
        p.set_material("candy")
        self.assertEqual("candy", p.get_material())
        p.set_material("clay")

        # Transparency
        p.set_transparency(0.8)
        self.assertAlmostEqual(0.8, p.get_transparency())

        ps.register_point_cloud(
            "test_cloud2",
            self.generate_points(),
            enabled=True,
            material="wax",
            radius=0.03,
            color=(1.0, 0.0, 0.0),
            transparency=0.7,
        )

        ps.show(3)
        ps.remove_all_structures()
        ps.set_transparency_mode("none")

    def test_transform(self):
        ps_cloud = ps.register_point_cloud("test_cloud", self.generate_points())
        test_transforms(self, ps_cloud)
        ps.remove_all_structures()

    def test_viewport_visibility(self):
        ps_cloud = ps.register_point_cloud("test_cloud", self.generate_points())
        test_viewport_visibility_helper(self, ps_cloud)
        ps.remove_all_structures()

    def test_update(self):
        p = ps.register_point_cloud("test_cloud", self.generate_points())
        ps.show(3)

        newPos = self.generate_points() - 0.5
        p.update_point_positions(newPos)

        ps.show(3)
        ps.remove_all_structures()

    def test_2D(self):
        np.random.seed(777)
        points2D = np.random.rand(12, 2)

        p = ps.register_point_cloud("test_cloud", points2D)
        ps.show(3)

        newPos = points2D - 0.5
        p.update_point_positions(newPos)

        ps.show(3)
        ps.remove_all_structures()

    def test_transparent_rendering(self):
        ps.register_point_cloud("test_cloud", self.generate_points(), transparency=0.5)

        ps.set_transparency_mode("none")
        ps.show(3)
        ps.set_transparency_mode("simple")
        ps.show(3)
        ps.set_transparency_mode("pretty")
        ps.show(3)

        ps.set_transparency_mode("none")
        ps.remove_all_structures()

    def test_slice_plane(self):
        p = ps.register_point_cloud("test_cloud", self.generate_points())

        plane = ps.add_scene_slice_plane()
        p.set_cull_whole_elements(True)
        ps.show(3)
        p.set_cull_whole_elements(False)
        ps.show(3)

        p.set_ignore_slice_plane(plane, True)
        self.assertEqual(True, p.get_ignore_slice_plane(plane))
        p.set_ignore_slice_plane(plane.get_name(), False)
        self.assertEqual(False, p.get_ignore_slice_plane(plane.get_name()))

        ps.remove_all_structures()
        ps.remove_last_scene_slice_plane()

    def test_scalar(self):
        pts = self.generate_points()
        N = pts.shape[0]
        ps.register_point_cloud("test_cloud", pts)
        p: ps.PointCloud = ps.get_point_cloud("test_cloud")
        vals = np.random.rand(N)

        p.add_scalar_quantity("test_vals", vals)
        p.add_scalar_quantity("test_vals", vals)
        p.add_scalar_quantity("test_vals_disabled", vals, enabled=False)
        p.add_scalar_quantity("test_vals", vals, enabled=True)
        p.add_scalar_quantity("test_vals_with_range", vals, vminmax=(-5.0, 5.0), enabled=True)
        p.add_scalar_quantity("test_vals_with_datatype", vals, enabled=True, datatype="symmetric")
        p.add_scalar_quantity("test_vals_with_categorical", vals, enabled=True, datatype="categorical")
        p.add_scalar_quantity("test_vals_with_cmap", vals, enabled=True, cmap="blues")
        p.add_scalar_quantity(
            "test_vals_with_cmap_onscreen_colorbar",
            vals,
            enabled=True,
            cmap="blues",
            onscreen_colorbar_enabled=True,
            onscreen_colorbar_location=(400.0, 400.0),
        )
        p.add_scalar_quantity(
            "test_vals_with_iso",
            vals,
            enabled=True,
            cmap="blues",
            isolines_enabled=True,
            isoline_width=0.1,
            isoline_darkness=0.5,
        )
        p.add_scalar_quantity(
            "test_vals_with_iso_rel",
            vals,
            enabled=True,
            cmap="blues",
            isolines_enabled=True,
            isoline_width=0.1,
            isoline_width_relative=True,
            isoline_darkness=0.5,
        )
        ps.show(3)

        # test some additions/removal while we're at it
        p.remove_quantity("test_vals")
        p.remove_quantity("not_here")  # should not error
        p.remove_all_quantities()
        p.remove_all_quantities()
        ps.remove_all_structures()

    def test_color(self):
        pts = self.generate_points()
        N = pts.shape[0]
        p = ps.register_point_cloud("test_cloud", pts)
        vals = np.random.rand(N, 3)

        p.add_color_quantity("test_vals", vals)
        p.add_color_quantity("test_vals", vals, enabled=True)
        ps.show(3)

        p.remove_all_quantities()
        ps.remove_all_structures()

    def test_vector(self):
        pts = self.generate_points()
        N = pts.shape[0]
        p = ps.register_point_cloud("test_cloud", pts)
        vals = np.random.rand(N, 3)

        p.add_vector_quantity("test_vals1", vals)
        p.add_vector_quantity("test_vals2", vals, enabled=True)
        p.add_vector_quantity("test_vals3", vals, enabled=True, vectortype="ambient")
        p.add_vector_quantity("test_vals4", vals, enabled=True, length=0.005)
        p.add_vector_quantity("test_vals5", vals, enabled=True, radius=0.001)
        p.add_vector_quantity("test_vals6", vals, enabled=True, color=(0.2, 0.5, 0.5))

        # 2D
        p.add_vector_quantity("test_vals7", vals[:, :2], enabled=True, radius=0.001)

        ps.show(3)

        p.remove_all_quantities()
        ps.remove_all_structures()

    def test_parameterization(self):
        pts = self.generate_points()
        N = pts.shape[0]
        p = ps.register_point_cloud("test_cloud", pts)
        vals = np.random.rand(N, 2)

        cA = (0.1, 0.2, 0.3)
        cB = (0.4, 0.5, 0.6)

        p.add_parameterization_quantity("test_vals1", vals, enabled=True)

        p.add_parameterization_quantity("test_vals2", vals, coords_type="world")
        p.add_parameterization_quantity("test_vals3", vals, coords_type="unit")

        p.add_parameterization_quantity("test_vals4", vals, viz_style="checker")
        p.add_parameterization_quantity("test_vals5", vals, viz_style="grid")
        p.add_parameterization_quantity("test_vals6", vals, viz_style="local_check")
        p.add_parameterization_quantity("test_vals7", vals, viz_style="local_rad")

        p.add_parameterization_quantity("test_vals8", vals, grid_colors=(cA, cB))
        p.add_parameterization_quantity("test_vals9", vals, checker_colors=(cA, cB))
        p.add_parameterization_quantity("test_vals10", vals, checker_size=0.1)
        p.add_parameterization_quantity("test_vals11", vals, cmap="blues")

        ps.show(3)

        p.remove_all_quantities()

    def test_variable_radius(self):
        pts = self.generate_points()
        N = pts.shape[0]
        ps.register_point_cloud("test_cloud", pts)
        p = ps.get_point_cloud("test_cloud")
        vals = np.random.rand(N)

        p.add_scalar_quantity("test_vals", vals)

        p.set_point_radius_quantity("test_vals")
        ps.show(3)
        p.clear_point_radius_quantity()
        ps.show(3)
        p.set_point_radius_quantity("test_vals", False)
        ps.show(3)

        ps.remove_all_structures()

    def test_scalar_transparency(self):
        pts = self.generate_points()
        N = pts.shape[0]
        ps.register_point_cloud("test_cloud", pts)
        p = ps.get_point_cloud("test_cloud")
        vals = np.random.rand(N)

        p.add_scalar_quantity("test_vals", vals)

        p.set_transparency_quantity("test_vals")
        ps.show(3)
        p.clear_transparency_quantity()
        ps.show(3)

        ps.remove_all_structures()

    def test_dynamic_resize(self):
        p = ps.register_point_cloud("pc_dyn", self.generate_points(5))
        p.reserve_point_capacity(16)
        sq = p.add_scalar_quantity("s", np.zeros(5, dtype=np.float32), enabled=True)
        cq = p.add_color_quantity("c", np.zeros((5, 3), dtype=np.float32))
        vq = p.add_vector_quantity("v", np.zeros((5, 3), dtype=np.float32), enabled=True)
        pq = p.add_parameterization_quantity("uv", np.zeros((5, 2), dtype=np.float32))
        ps.show(2)

        with self.assertRaisesRegex(ValueError, "update_points"):
            p.update_point_positions(self.generate_points(20))

        # Grow past capacity, verify stale-quantity check, then update quantities
        p.update_points(self.generate_points(20))
        self.assertEqual(p.n_points(), 20)
        with self.assertRaises(RuntimeError):
            ps.show(1)

        sq.update_data(np.random.rand(20).astype(np.float32))
        cq.update_data(np.random.rand(20, 3).astype(np.float32))
        vq.update_data(np.random.rand(20, 3).astype(np.float32))
        pq.update_data(np.random.rand(20, 2).astype(np.float32))
        ps.show(2)

        # Shrink to empty and grow back
        p.update_points(np.zeros((0, 3), dtype=np.float32))
        sq.update_data(np.zeros(0, dtype=np.float32))
        cq.update_data(np.zeros((0, 3), dtype=np.float32))
        vq.update_data(np.zeros((0, 3), dtype=np.float32))
        pq.update_data(np.zeros((0, 2), dtype=np.float32))
        ps.show(2)

        ps.remove_all_structures()
