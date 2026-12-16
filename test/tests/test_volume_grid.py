import unittest

import numpy as np

import polyscope as ps

from helpers import test_transforms


class TestVolumeGrid(unittest.TestCase):
    def test_add_remove(self):
        # add
        n = ps.register_volume_grid(
            "test_grid",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )
        self.assertTrue(ps.has_volume_grid("test_grid"))
        self.assertFalse(ps.has_volume_grid("nope"))
        self.assertEqual(n.n_nodes(), 10 * 12 * 14)
        self.assertEqual(n.n_cells(), (10 - 1) * (12 - 1) * (14 - 1))

        # remove by name
        ps.register_volume_grid(
            "test_grid2",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )
        ps.remove_volume_grid("test_grid2")
        self.assertTrue(ps.has_volume_grid("test_grid"))
        self.assertFalse(ps.has_volume_grid("test_grid2"))

        # remove by ref
        c = ps.register_volume_grid(
            "test_grid2",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )
        c.remove()
        self.assertTrue(ps.has_volume_grid("test_grid"))
        self.assertFalse(ps.has_volume_grid("test_grid2"))

        # get by name
        ps.register_volume_grid(
            "test_grid3",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )
        p = ps.get_volume_grid("test_grid3")  # should be wrapped instance, not underlying PSB instance
        self.assertTrue(isinstance(p, ps.VolumeGrid))

        ps.remove_all_structures()

    def test_render(self):
        ps.register_volume_grid(
            "test_grid",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )
        ps.show(3)
        ps.remove_all_structures()

    def test_options(self):
        p = ps.register_volume_grid(
            "test_grid",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )

        # misc getters
        p.n_nodes()
        p.n_cells()
        p.grid_spacing()
        self.assertTrue((p.get_grid_node_dim() == (10, 12, 14)).all())
        self.assertTrue((p.get_grid_cell_dim() == ((10 - 1), (12 - 1), (14 - 1))).all())
        self.assertTrue((p.get_bound_min() == np.array((0.0, 0.0, 0.0))).all())
        self.assertTrue((p.get_bound_max() == np.array((1.0, 1.0, 1.0))).all())

        # Set enabled
        p.set_enabled()
        p.set_enabled(False)
        p.set_enabled(True)
        self.assertTrue(p.is_enabled())

        # Color
        color = (0.3, 0.3, 0.5)
        p.set_color(color)
        ret_color = p.get_color()
        for i in range(3):
            self.assertAlmostEqual(ret_color[i], color[i])

        # Edge color
        color = (0.1, 0.5, 0.5)
        p.set_edge_color(color)
        ret_color = p.get_edge_color()
        for i in range(3):
            self.assertAlmostEqual(ret_color[i], color[i])

        ps.show(3)

        # Edge width
        p.set_edge_width(1.5)
        ps.show(3)
        self.assertAlmostEqual(p.get_edge_width(), 1.5)

        # Cube size factor
        p.set_cube_size_factor(0.5)
        ps.show(3)
        self.assertAlmostEqual(p.get_cube_size_factor(), 0.5)

        # Material
        p.set_material("candy")
        self.assertEqual("candy", p.get_material())
        p.set_material("clay")

        # Transparency
        p.set_transparency(0.8)
        self.assertAlmostEqual(0.8, p.get_transparency())

        # Set with optional arguments
        ps.register_volume_grid(
            "test_grid",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
            enabled=True,
            material="wax",
            color=(1.0, 0.0, 0.0),
            edge_color=(0.5, 0.5, 0.5),
            edge_width=0.5,
            cube_size_factor=0.5,
            transparency=0.9,
        )

        ps.show(3)

        ps.remove_all_structures()
        ps.set_transparency_mode("none")

    def test_transform(self):
        p = ps.register_volume_grid(
            "test_grid",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )
        test_transforms(self, p)
        ps.remove_all_structures()

    def test_slice_plane(self):
        p = ps.register_volume_grid(
            "test_grid",
            (10, 12, 14),
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )

        plane = ps.add_scene_slice_plane()
        p.set_cull_whole_elements(True)
        ps.show(3)
        p.set_cull_whole_elements(False)
        ps.show(3)

        p.set_ignore_slice_plane(plane, True)
        self.assertEqual(True, p.get_ignore_slice_plane(plane))
        p.set_ignore_slice_plane(plane.get_name(), False)
        self.assertEqual(False, p.get_ignore_slice_plane(plane.get_name()))

        ps.show(3)

        ps.remove_all_structures()
        ps.remove_last_scene_slice_plane()

    def test_scalar(self):
        node_dim = (10, 12, 14)
        cell_dim = (10 - 1, 12 - 1, 14 - 1)
        p = ps.register_volume_grid(
            "test_grid",
            node_dim,
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )

        for on in ["nodes", "cells"]:
            if on == "nodes":
                vals = np.random.rand(*node_dim)
            elif on == "cells":
                vals = np.random.rand(*cell_dim)

            p.add_scalar_quantity("test_vals", vals, defined_on=on)
            p.add_scalar_quantity("test_vals2", vals, defined_on=on, enabled=True)
            p.add_scalar_quantity("test_vals_with_range", vals, defined_on=on, vminmax=(-5.0, 5.0), enabled=True)
            p.add_scalar_quantity("test_vals_with_datatype", vals, defined_on=on, enabled=True, datatype="symmetric")
            p.add_scalar_quantity(
                "test_vals_with_cmap", vals, defined_on=on, enabled=True, cmap="blues", enable_gridcube_viz=False
            )

            ps.show(3)

            # test some additions/removal while we're at it
            p.remove_quantity("test_vals")
            p.remove_quantity("not_here")  # should not error
            p.remove_all_quantities()
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_scalar_from_callable(self):
        node_dim = (10, 12, 14)
        p = ps.register_volume_grid(
            "test_grid",
            node_dim,
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )

        def sphere_sdf(pts):
            return np.linalg.norm(pts, axis=-1) - 1.0

        for on in ["nodes", "cells"]:
            p.add_scalar_quantity_from_callable("test_vals", sphere_sdf, defined_on=on)
            p.add_scalar_quantity_from_callable("test_vals2", sphere_sdf, defined_on=on, enabled=True)
            p.add_scalar_quantity_from_callable(
                "test_vals_with_range", sphere_sdf, defined_on=on, vminmax=(-5.0, 5.0), enabled=True
            )
            p.add_scalar_quantity_from_callable(
                "test_vals_with_datatype", sphere_sdf, defined_on=on, enabled=True, datatype="symmetric"
            )
            p.add_scalar_quantity_from_callable(
                "test_vals_with_cmap", sphere_sdf, defined_on=on, enabled=True, cmap="blues", enable_gridcube_viz=False
            )

            ps.show(3)

            # test some additions/removal while we're at it
            p.remove_quantity("test_vals")
            p.remove_quantity("not_here")  # should not error
            p.remove_all_quantities()
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_scalar_isosurface_array(self):
        node_dim = (10, 12, 14)

        p = ps.register_volume_grid(
            "test_grid",
            node_dim,
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )
        vals = np.random.rand(*node_dim)

        p.add_scalar_quantity(
            "test_vals",
            vals,
            defined_on="nodes",
            enabled=True,
            enable_gridcube_viz=False,
            enable_isosurface_viz=True,
            isosurface_level=-0.2,
            isosurface_color=(0.5, 0.6, 0.7),
            slice_planes_affect_isosurface=False,
            register_isosurface_as_mesh_with_name="isomesh",
        )

        ps.remove_all_structures()

    def test_scalar_isosurface_callable(self):
        node_dim = (10, 12, 14)

        p = ps.register_volume_grid(
            "test_grid",
            node_dim,
            (
                0.0,
                0.0,
                0,
            ),
            (1.0, 1.0, 1.0),
        )

        def sphere_sdf(pts):
            return np.linalg.norm(pts, axis=-1) - 1.0

        p.add_scalar_quantity_from_callable(
            "test_vals",
            sphere_sdf,
            defined_on="nodes",
            enabled=True,
            enable_gridcube_viz=False,
            enable_isosurface_viz=True,
            isosurface_level=-0.2,
            isosurface_color=(0.5, 0.6, 0.7),
            slice_planes_affect_isosurface=False,
            register_isosurface_as_mesh_with_name="isomesh",
        )

        ps.remove_all_structures()

    def test_update(self):
        node_dim = (4, 5, 6)
        cell_dim = (3, 4, 5)
        g = ps.register_volume_grid("test_grid", node_dim, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))

        q_node = g.add_scalar_quantity(
            "node_s", np.ones(node_dim), defined_on="nodes", enabled=True, enable_isosurface_viz=True
        )
        ps.show(2)

        new_node = np.ones(node_dim, dtype=np.float32)
        new_node[1, 2, 3] = -2.0
        q_node.update_data(new_node)
        ps.show(2)
        self.assertAlmostEqual(q_node.values.get_value(1 + 4 * 2 + 4 * 5 * 3), -2.0)

        # update_data_zyx takes (dimZ, dimY, dimX) directly without transposing
        new_node_zyx = np.ones((6, 5, 4), dtype=np.float32)
        new_node_zyx[3, 2, 1] = -9.0
        q_node.update_data_zyx(new_node_zyx)
        ps.show(2)
        self.assertAlmostEqual(q_node.values.get_value(1 + 4 * 2 + 4 * 5 * 3), -9.0)

        with self.assertRaises(ValueError):
            q_node.update_data(np.zeros((4, 5, 7)))
        with self.assertRaises(ValueError):
            q_node.update_data_zyx(np.zeros(node_dim))

        q_cell = g.add_scalar_quantity("cell_s", np.zeros(cell_dim), defined_on="cells", enabled=True)
        ps.show(2)

        new_cell = np.zeros(cell_dim, dtype=np.float32)
        new_cell[1, 2, 3] = 7.5
        q_cell.update_data(new_cell)
        ps.show(2)
        self.assertAlmostEqual(q_cell.values.get_value(1 + 3 * 2 + 3 * 4 * 3), 7.5)

        with self.assertRaises(ValueError):
            q_cell.update_data(np.zeros(node_dim))

        ps.remove_all_structures()
