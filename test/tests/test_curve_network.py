import unittest

import numpy as np

import polyscope as ps

from helpers import test_transforms


class TestCurveNetwork(unittest.TestCase):
    def generate_points(self, n_pts=10):
        np.random.seed(777)
        return np.random.rand(n_pts, 3)

    def generate_edges(self, n_pts=10):
        np.random.seed(777)
        return np.random.randint(0, n_pts, size=(2 * n_pts, 2))

    def test_add_remove(self):
        # add
        n = ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())
        self.assertTrue(ps.has_curve_network("test_network"))
        self.assertFalse(ps.has_curve_network("nope"))
        self.assertEqual(n.n_nodes(), 10)
        self.assertEqual(n.n_edges(), 20)

        # remove by name
        ps.register_curve_network("test_network2", self.generate_points(), self.generate_edges())
        ps.remove_curve_network("test_network2")
        self.assertTrue(ps.has_curve_network("test_network"))
        self.assertFalse(ps.has_curve_network("test_network2"))

        # remove by ref
        c = ps.register_curve_network("test_network2", self.generate_points(), self.generate_edges())
        c.remove()
        self.assertTrue(ps.has_curve_network("test_network"))
        self.assertFalse(ps.has_curve_network("test_network2"))

        # get by name
        ps.register_curve_network("test_network3", self.generate_points(), self.generate_edges())
        p = ps.get_curve_network("test_network3")  # should be wrapped instance, not underlying PSB instance
        self.assertTrue(isinstance(p, ps.CurveNetwork))

        ps.remove_all_structures()

    def test_index_labels(self):
        n = ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())
        n.add_node_index_labels()
        n.add_edge_index_labels(size=2.0)
        ps.show(3)
        ps.remove_all_structures()

    def test_convenience_add(self):
        ps.register_curve_network("test_network_line", self.generate_points(), "line")
        ps.register_curve_network("test_network_line2D", self.generate_points()[:, :2], "line")
        ps.register_curve_network("test_network_loop", self.generate_points(), "loop")
        ps.register_curve_network("test_network_loop2D", self.generate_points()[:, :2], "loop")
        ps.register_curve_network("test_network_line", self.generate_points(), "segments")
        ps.register_curve_network("test_network_line2D", self.generate_points()[:, :2], "segments")

        ps.show(3)
        ps.remove_all_structures()

    def test_render(self):
        ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())
        ps.show(3)
        ps.remove_all_structures()

    def test_options(self):
        p = ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())

        # Set enabled
        p.set_enabled()
        p.set_enabled(False)
        p.set_enabled(True)
        self.assertTrue(p.is_enabled())

        # Radius
        p.set_radius(0.01)
        p.set_radius(0.1, relative=False)
        self.assertAlmostEqual(0.1, p.get_radius())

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

        ps.register_curve_network(
            "test_network2",
            self.generate_points(),
            self.generate_edges(),
            enabled=False,
            material="wax",
            radius=0.03,
            color=(1.0, 0.0, 0.0),
            transparency=0.9,
        )

        ps.show(3)
        ps.remove_all_structures()
        ps.set_transparency_mode("none")

    def test_variable_render(self):
        p = ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())

        p.add_scalar_quantity("test_vals_nodes", np.random.rand(p.n_nodes()), defined_on="nodes")
        p.add_scalar_quantity("test_vals_edges", np.random.rand(p.n_edges()), defined_on="edges", enabled=True)

        # node only
        p.set_node_radius_quantity("test_vals_nodes")
        ps.show(3)
        p.set_node_radius_quantity("test_vals_nodes", autoscale=False)
        ps.show(3)
        p.clear_node_radius_quantity()

        # edge only
        p.set_edge_radius_quantity("test_vals_edges")
        ps.show(3)
        p.set_edge_radius_quantity("test_vals_edges", autoscale=False)
        ps.show(3)
        p.clear_edge_radius_quantity()

        # both
        p.set_node_radius_quantity("test_vals_nodes")
        p.set_edge_radius_quantity("test_vals_edges")
        ps.show(3)
        p.clear_edge_radius_quantity()

        ps.remove_all_structures()

    def test_transform(self):
        p = ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())
        test_transforms(self, p)
        ps.remove_all_structures()

    def test_slice_plane(self):
        p = ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())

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

    def test_update(self):
        p = ps.register_curve_network("test_network", self.generate_points(), self.generate_edges())
        nsq = p.add_scalar_quantity("ns", np.zeros(p.n_nodes(), dtype=np.float32), defined_on="nodes", enabled=True)
        esq = p.add_scalar_quantity("es", np.zeros(p.n_edges(), dtype=np.float32), defined_on="edges")
        ncq = p.add_color_quantity("nc", np.zeros((p.n_nodes(), 3), dtype=np.float32), defined_on="nodes")
        ecq = p.add_color_quantity("ec", np.zeros((p.n_edges(), 3), dtype=np.float32), defined_on="edges")
        nvq = p.add_vector_quantity("nv", np.zeros((p.n_nodes(), 3), dtype=np.float32), defined_on="nodes")
        evq = p.add_vector_quantity("ev", np.zeros((p.n_edges(), 3), dtype=np.float32), defined_on="edges")
        ps.show(2)

        p.update_node_positions(self.generate_points() - 0.5)
        nsq.update_data(np.ones(p.n_nodes(), dtype=np.float32))
        esq.update_data(np.ones(p.n_edges(), dtype=np.float32))
        ncq.update_data(np.ones((p.n_nodes(), 3), dtype=np.float32))
        ecq.update_data(np.ones((p.n_edges(), 3), dtype=np.float32))
        nvq.update_data(np.ones((p.n_nodes(), 3), dtype=np.float32))
        evq.update_data(np.ones((p.n_edges(), 3), dtype=np.float32))

        ps.show(2)
        ps.remove_all_structures()

    def test_dynamic_resize(self):
        p = ps.register_curve_network("cn_dyn", self.generate_points(5), "line")
        p.reserve_curve_network_capacity(16, 16)
        nsq = p.add_scalar_quantity("ns", np.zeros(5, dtype=np.float32), defined_on="nodes", enabled=True)
        esq = p.add_scalar_quantity("es", np.zeros(4, dtype=np.float32), defined_on="edges")
        ncq = p.add_color_quantity("nc", np.zeros((5, 3), dtype=np.float32), defined_on="nodes")
        ecq = p.add_color_quantity("ec", np.zeros((4, 3), dtype=np.float32), defined_on="edges")
        nvq = p.add_vector_quantity("nv", np.zeros((5, 3), dtype=np.float32), defined_on="nodes")
        evq = p.add_vector_quantity("ev", np.zeros((4, 3), dtype=np.float32), defined_on="edges")
        ps.show(2)

        with self.assertRaisesRegex(ValueError, "update_curve_network"):
            p.update_node_positions(self.generate_points(20))

        # Grow past capacity, verify stale-quantity check, then update quantities
        p.update_curve_network(self.generate_points(20), "line")
        self.assertEqual(p.n_nodes(), 20)
        self.assertEqual(p.n_edges(), 19)
        with self.assertRaises(RuntimeError):
            ps.show(1)

        nsq.update_data(np.ones(20, dtype=np.float32))
        esq.update_data(np.ones(19, dtype=np.float32))
        ncq.update_data(np.ones((20, 3), dtype=np.float32))
        ecq.update_data(np.ones((19, 3), dtype=np.float32))
        nvq.update_data(np.ones((20, 3), dtype=np.float32))
        evq.update_data(np.ones((19, 3), dtype=np.float32))
        ps.show(2)

        # Shrink to empty and check loop / segments presets
        p.update_curve_network(np.zeros((0, 3), dtype=np.float32), np.zeros((0, 2), dtype=np.int32))
        nsq.update_data(np.zeros(0, dtype=np.float32))
        esq.update_data(np.zeros(0, dtype=np.float32))
        ncq.update_data(np.zeros((0, 3), dtype=np.float32))
        ecq.update_data(np.zeros((0, 3), dtype=np.float32))
        nvq.update_data(np.zeros((0, 3), dtype=np.float32))
        evq.update_data(np.zeros((0, 3), dtype=np.float32))
        ps.show(2)

        p.remove_all_quantities()
        p.update_curve_network(self.generate_points(6), "loop")
        self.assertEqual(p.n_edges(), 6)
        p.update_curve_network(self.generate_points(6), "segments")
        self.assertEqual(p.n_edges(), 3)
        ps.show(2)

        ps.remove_all_structures()

    def test_2D(self):
        np.random.seed(777)
        points2D = np.random.rand(10, 2)

        p = ps.register_curve_network("test_network", points2D, self.generate_edges())
        ps.show(3)

        newPos = points2D - 0.5
        p.update_node_positions(newPos)

        ps.show(3)
        ps.remove_all_structures()

    def test_scalar(self):
        pts = self.generate_points()
        N = pts.shape[0]
        ps.register_curve_network("test_network", pts, self.generate_edges())
        p = ps.get_curve_network("test_network")

        for on in ["nodes", "edges"]:
            if on == "nodes":
                vals = np.random.rand(N)
            elif on == "edges":
                vals = np.random.rand(2 * N)

            p.add_scalar_quantity("test_vals", vals, defined_on=on)
            p.add_scalar_quantity("test_vals2", vals, defined_on=on, enabled=True)
            p.add_scalar_quantity("test_vals_with_range", vals, defined_on=on, vminmax=(-5.0, 5.0), enabled=True)
            p.add_scalar_quantity("test_vals_with_datatype", vals, defined_on=on, enabled=True, datatype="symmetric")
            p.add_scalar_quantity("test_vals_with_cmap", vals, defined_on=on, enabled=True, cmap="blues")
            p.add_scalar_quantity(
                "test_vals_with_iso",
                vals,
                defined_on=on,
                enabled=True,
                cmap="blues",
                isolines_enabled=True,
                isoline_width=0.1,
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
        p = ps.register_curve_network("test_network", pts, self.generate_edges())

        for on in ["nodes", "edges"]:
            if on == "nodes":
                vals = np.random.rand(N, 3)
            elif on == "edges":
                vals = np.random.rand(2 * N, 3)

            p.add_color_quantity("test_vals", vals, defined_on=on)
            p.add_color_quantity("test_vals", vals, defined_on=on, enabled=True)

            ps.show(3)
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_vector(self):
        pts = self.generate_points()
        N = pts.shape[0]
        p = ps.register_curve_network("test_network", pts, self.generate_edges())
        vals = np.random.rand(N, 3)

        for on in ["nodes", "edges"]:
            if on == "nodes":
                vals = np.random.rand(N, 3)
            elif on == "edges":
                vals = np.random.rand(2 * N, 3)

            p.add_vector_quantity("test_vals1", vals, defined_on=on)
            p.add_vector_quantity("test_vals2", vals, defined_on=on, enabled=True)
            p.add_vector_quantity("test_vals3", vals, defined_on=on, enabled=True, vectortype="ambient")
            p.add_vector_quantity("test_vals4", vals, defined_on=on, enabled=True, length=0.005)
            p.add_vector_quantity("test_vals5", vals, defined_on=on, enabled=True, radius=0.001)
            p.add_vector_quantity("test_vals6", vals, defined_on=on, enabled=True, color=(0.2, 0.5, 0.5))

            # 2D
            p.add_vector_quantity("test_vals7", vals[:, :2], defined_on=on, enabled=True, radius=0.001)

            ps.show(3)
            p.remove_all_quantities()

        ps.remove_all_structures()
