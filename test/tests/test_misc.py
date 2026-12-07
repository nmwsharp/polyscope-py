import os.path as path
import unittest

import numpy as np

import polyscope as ps

from helpers import assets_prefix


class TestMisc(unittest.TestCase):
    def test_slice_plane(self):
        # Test deprecated add_scene_slice_plane() function
        plane1 = ps.add_scene_slice_plane()
        plane2 = ps.add_scene_slice_plane()

        # Test set_enabled / get_enabled
        plane2.set_enabled(True)
        self.assertEqual(True, plane2.get_enabled())
        plane2.set_enabled(False)
        self.assertEqual(False, plane2.get_enabled())

        # Test set_pose with tuple
        plane1.set_pose((-0.5, 0.0, 0.0), (1.0, 1.0, 1.0))

        # Test set_active / get_active
        plane1.set_active(False)
        self.assertEqual(False, plane1.get_active())
        plane1.set_active(True)
        self.assertEqual(True, plane1.get_active())

        # Test set_draw_plane / get_draw_plane
        plane1.set_draw_plane(False)
        self.assertEqual(False, plane1.get_draw_plane())
        plane1.set_draw_plane(True)
        self.assertEqual(True, plane1.get_draw_plane())

        # Test set_draw_widget / get_draw_widget
        plane1.set_draw_widget(False)
        self.assertEqual(False, plane1.get_draw_widget())
        plane1.set_draw_widget(True)
        self.assertEqual(True, plane1.get_draw_widget())

        ps.show(3)

        ps.remove_last_scene_slice_plane()
        ps.remove_last_scene_slice_plane()

        # add with custom names
        plane3 = ps.add_slice_plane("custom_plane_1")
        self.assertEqual(plane3.get_name(), "custom_plane_1")

        plane4 = ps.add_slice_plane("custom_plane_2")
        self.assertEqual(plane4.get_name(), "custom_plane_2")

        # Test get_slice_plane
        retrieved_plane = ps.get_slice_plane("custom_plane_1")
        self.assertEqual(retrieved_plane.get_name(), "custom_plane_1")

        # Test set_color / get_color
        plane3.set_color((0.5, 0.6, 0.7))
        color = plane3.get_color()
        for i in range(3):
            self.assertAlmostEqual(color[i], [0.5, 0.6, 0.7][i], places=5)

        # Test set_grid_line_color / get_grid_line_color
        plane3.set_grid_line_color((0.1, 0.2, 0.3))
        grid_color = plane3.get_grid_line_color()
        for i in range(3):
            self.assertAlmostEqual(grid_color[i], [0.1, 0.2, 0.3][i], places=5)

        # Test set_transparency / get_transparency
        plane3.set_transparency(0.5)
        self.assertAlmostEqual(0.5, plane3.get_transparency())
        plane3.set_transparency(0.0)
        self.assertAlmostEqual(0.0, plane3.get_transparency())
        plane3.set_transparency(1.0)
        self.assertAlmostEqual(1.0, plane3.get_transparency())

        # Test set_pose with numpy array
        plane4.set_pose(np.array([0.5, 0.5, 0.5]), np.array([0.0, 0.0, 1.0]))

        # Test get_center and get_normal
        center = plane4.get_center()
        self.assertIsNotNone(center)
        self.assertEqual(len(center), 3)

        normal = plane4.get_normal()
        self.assertIsNotNone(normal)
        self.assertEqual(len(normal), 3)

        ps.show(3)

        # Test remove_slice_plane
        ps.remove_slice_plane("custom_plane_1")

        # Test plane.remove() method
        plane4.remove()

        # Test remove_all_slice_planes
        ps.add_slice_plane("test1")
        ps.add_slice_plane("test2")
        ps.remove_all_slice_planes()

    def test_transformation_gizmo(self):
        # Create a gizmo
        g1 = ps.add_transformation_gizmo("gizmo_1")
        self.assertEqual(g1.get_name(), "gizmo_1")

        # Enable/disable
        g1.set_enabled(True)
        self.assertEqual(True, g1.get_enabled())
        g1.set_enabled(False)
        self.assertEqual(False, g1.get_enabled())

        # Set/get transform
        T_I = np.eye(4)
        g1.set_transform(T_I)
        T_ret = g1.get_transform()
        self.assertTrue(isinstance(T_ret, np.ndarray))
        self.assertEqual(T_ret.shape, (4, 4))
        self.assertTrue(np.allclose(T_ret, T_I))

        T2 = np.array([[1.0, 0.0, 0.0, 3.0], [0.0, 0.0, -1.0, -2.0], [0.0, 1.0, 0.0, 5.0], [0.0, 0.0, 0.0, 1.0]])
        g1.set_transform(T2)
        self.assertTrue(np.allclose(g1.get_transform(), T2))

        # Get/set position
        g1.set_position(np.array((1.0, 2.0, 3.0)))
        self.assertTrue(np.allclose(g1.get_position(), np.array((1.0, 2.0, 3.0))))

        # Allow toggles
        g1.set_allow_translation(True)
        self.assertEqual(True, g1.get_allow_translation())
        g1.set_allow_translation(False)
        self.assertEqual(False, g1.get_allow_translation())

        g1.set_allow_rotation(True)
        self.assertEqual(True, g1.get_allow_rotation())
        g1.set_allow_rotation(False)
        self.assertEqual(False, g1.get_allow_rotation())

        g1.set_allow_scaling(True)
        self.assertEqual(True, g1.get_allow_scaling())
        g1.set_allow_scaling(False)
        self.assertEqual(False, g1.get_allow_scaling())

        g1.set_allow_nonuniform_scaling(True)
        self.assertEqual(True, g1.get_allow_nonuniform_scaling())
        g1.set_allow_nonuniform_scaling(False)
        self.assertEqual(False, g1.get_allow_nonuniform_scaling())

        # Local-space interaction toggle
        g1.set_interact_in_local_space(True)
        self.assertEqual(True, g1.get_interact_in_local_space())
        g1.set_interact_in_local_space(False)
        self.assertEqual(False, g1.get_interact_in_local_space())

        # Gizmo size (scale) getter/setter
        g1.set_gizmo_scale(0.75)
        self.assertAlmostEqual(0.75, g1.get_gizmo_scale())

        # Retrieve by name
        g1b = ps.get_transformation_gizmo("gizmo_1")
        self.assertEqual(g1b.get_name(), "gizmo_1")

        ps.show(3)

        # Remove by name
        ps.remove_transformation_gizmo("gizmo_1")

        # Create another and remove via instance method
        g2 = ps.add_transformation_gizmo("gizmo_2")
        self.assertEqual(g2.get_name(), "gizmo_2")
        g2.remove()

        # Add with auto-naming
        ps.add_transformation_gizmo()
        ps.add_transformation_gizmo()

        # Add a couple and clear all
        ps.add_transformation_gizmo("gizmo_B")
        ps.remove_all_transformation_gizmos()

        # Get the reference for a structure
        pt_cloud_0 = ps.register_point_cloud("cloud0", np.zeros((10, 3)))
        gizmo = pt_cloud_0.get_transformation_gizmo()
        self.assertIsInstance(gizmo, ps.TransformationGizmo)
        gizmo.set_allow_rotation(False)
        ps.remove_all_structures()

    def test_load_material(self):
        ps.load_static_material("test_static", path.join(assets_prefix, "testwax_b.jpg"))
        ps.load_blendable_material(
            "test_blend1",
            filenames=(
                path.join(assets_prefix, "testwax_r.jpg"),
                path.join(assets_prefix, "testwax_b.jpg"),
                path.join(assets_prefix, "testwax_g.jpg"),
                path.join(assets_prefix, "testwax_k.jpg"),
            ),
        )

        ps.load_blendable_material(
            "test_blend2", filename_base=path.join(assets_prefix, "testwax"), filename_ext=".jpg"
        )

    def test_load_cmap(self):
        ps.load_color_map("test_cmap", path.join(assets_prefix, "test_colormap.png"))
