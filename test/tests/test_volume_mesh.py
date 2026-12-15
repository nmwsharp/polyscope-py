import unittest

import numpy as np

import polyscope as ps

from helpers import test_transforms


class TestVolumeMesh(unittest.TestCase):
    def generate_verts(self, n_pts=10):
        np.random.seed(777)
        return np.random.rand(n_pts, 3)

    def generate_tets(self, n_pts=10):
        np.random.seed(777)
        return np.random.randint(0, n_pts, size=(2 * n_pts, 4))

    def test_add_remove(self):
        # add
        n = ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        self.assertTrue(ps.has_volume_mesh("test_mesh"))
        self.assertFalse(ps.has_volume_mesh("nope"))
        self.assertEqual(n.n_vertices(), 10)
        self.assertEqual(n.n_cells(), 20)

        # remove by name
        ps.register_volume_mesh("test_mesh2", self.generate_verts(), self.generate_tets())
        ps.remove_volume_mesh("test_mesh2")
        self.assertTrue(ps.has_volume_mesh("test_mesh"))
        self.assertFalse(ps.has_volume_mesh("test_mesh2"))

        # remove by ref
        c = ps.register_volume_mesh("test_mesh2", self.generate_verts(), self.generate_tets())
        c.remove()
        self.assertTrue(ps.has_volume_mesh("test_mesh"))
        self.assertFalse(ps.has_volume_mesh("test_mesh2"))

        # get by name
        ps.register_volume_mesh("test_mesh3", self.generate_verts(), self.generate_tets())
        p = ps.get_volume_mesh("test_mesh3")  # should be wrapped instance, not underlying PSB instance
        self.assertTrue(isinstance(p, ps.VolumeMesh))

        ps.remove_all_structures()

    def test_index_labels(self):
        m = ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        m.add_vertex_index_labels()
        m.add_cell_index_labels()
        ps.show(3)
        ps.remove_all_structures()

    def test_render(self):
        ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        ps.show(3)
        ps.remove_all_structures()

    def test_add_tet(self):
        ps.register_volume_mesh("test_mesh3", self.generate_verts(), tets=self.generate_tets())
        ps.show(3)
        ps.remove_all_structures()

    def test_add_hex(self):
        np.random.seed(777)
        n_pts = 10
        cells = np.random.randint(0, n_pts, size=(2 * n_pts, 8))
        ps.register_volume_mesh("test_mesh3", self.generate_verts(), hexes=cells)
        ps.show(3)
        ps.remove_all_structures()

    def test_add_combined(self):
        np.random.seed(777)
        n_pts = 10
        cells = np.random.randint(0, n_pts, size=(2 * n_pts, 8))
        ps.register_volume_mesh("test_mesh3", self.generate_verts(), tets=self.generate_tets(), hexes=cells)
        ps.show(3)
        ps.remove_all_structures()

    def test_add_mixed(self):
        np.random.seed(777)
        n_pts = 10
        cells = np.random.randint(0, n_pts, size=(2 * n_pts, 8))
        cells[-5:, 4:] = -1  # clear out some rows at end
        ps.register_volume_mesh("test_mesh3", self.generate_verts(), mixed_cells=cells)
        ps.show(3)
        ps.remove_all_structures()

        # test a few error cases
        # cells = np.random.randint(0, n_pts, size=(2*n_pts,8))
        # cells[-5:,4:] = -1 # clear out some rows at end
        # ps.register_volume_mesh("test_mesh3", self.generate_verts(), hexes=self.generate_tets())

    def test_add_prisms_pyramids_mixed(self):
        np.random.seed(777)
        n_pts = 10
        # prisms: (N,6) padded to (N,8) with -1 in last 2 cols
        prism_cells = np.random.randint(0, n_pts, size=(n_pts, 8))
        prism_cells[:, 6:] = -1
        # pyramids: (N,5) padded to (N,8) with -1 in last 3 cols
        pyramid_cells = np.random.randint(0, n_pts, size=(n_pts, 8))
        pyramid_cells[:, 5:] = -1
        cells = np.concatenate([prism_cells, pyramid_cells], axis=0)
        ps.register_volume_mesh("test_mesh3", self.generate_verts(), mixed_cells=cells)
        ps.show(3)
        ps.remove_all_structures()

    def test_options(self):
        p = ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())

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

        # Interior Color
        color = (0.45, 0.85, 0.2)
        p.set_interior_color(color)
        ret_color = p.get_interior_color()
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

        # Material
        p.set_material("candy")
        self.assertEqual("candy", p.get_material())
        p.set_material("clay")

        # Transparency
        p.set_transparency(0.8)
        self.assertAlmostEqual(0.8, p.get_transparency())

        # Set with optional arguments
        ps.register_volume_mesh(
            "test_mesh",
            self.generate_verts(),
            self.generate_tets(),
            enabled=True,
            material="wax",
            color=(1.0, 0.0, 0.0),
            edge_color=(0.5, 0.5, 0.5),
            interior_color=(0.2, 0.2, 0.2),
            edge_width=0.5,
            transparency=0.9,
        )

        ps.show(3)
        ps.remove_all_structures()
        ps.set_transparency_mode("none")

    def test_transform(self):
        p = ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        test_transforms(self, p)
        ps.remove_all_structures()

    def test_slice_plane(self):
        p = ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())

        plane = ps.add_scene_slice_plane()
        p.set_cull_whole_elements(True)
        ps.show(3)
        p.set_cull_whole_elements(False)
        ps.show(3)

        p.set_ignore_slice_plane(plane, True)
        self.assertEqual(True, p.get_ignore_slice_plane(plane))
        p.set_ignore_slice_plane(plane.get_name(), False)
        self.assertEqual(False, p.get_ignore_slice_plane(plane.get_name()))

        plane.set_volume_mesh_to_inspect("test_mesh")
        self.assertEqual("test_mesh", plane.get_volume_mesh_to_inspect())

        ps.show(3)

        ps.remove_all_structures()
        ps.remove_last_scene_slice_plane()

    def test_update(self):
        verts = self.generate_verts()
        p = ps.register_volume_mesh("test_mesh", verts, self.generate_tets())
        nV, nC = p.n_vertices(), p.n_cells()
        vsq = p.add_scalar_quantity("vs", np.zeros(nV, dtype=np.float32), enabled=True)
        csq = p.add_scalar_quantity("cs", np.zeros(nC, dtype=np.float32), defined_on="cells")
        vcq = p.add_color_quantity("vc", np.zeros((nV, 3), dtype=np.float32))
        ccq = p.add_color_quantity("cc", np.zeros((nC, 3), dtype=np.float32), defined_on="cells")
        vvq = p.add_vector_quantity("vv", np.zeros((nV, 3), dtype=np.float32), enabled=True)
        cvq = p.add_vector_quantity("cv", np.zeros((nC, 3), dtype=np.float32), defined_on="cells", enabled=True)
        ps.show(2)

        p.update_vertex_positions(verts - 0.5)
        vsq.update_data(np.ones(nV, dtype=np.float32))
        csq.update_data(np.ones(nC, dtype=np.float32))
        vcq.update_data(np.ones((nV, 3), dtype=np.float32))
        ccq.update_data(np.ones((nC, 3), dtype=np.float32))
        vvq.update_data(np.ones((nV, 3), dtype=np.float32))
        cvq.update_data(np.ones((nC, 3), dtype=np.float32))
        ps.show(2)

        with self.assertRaises(ValueError):
            p.update_vertex_positions(np.zeros((nV + 1, 3), dtype=np.float32))
        ps.remove_all_structures()

    def test_scalar(self):
        ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        p = ps.get_volume_mesh("test_mesh")

        for on in ["vertices", "cells"]:
            if on == "vertices":
                vals = np.random.rand(p.n_vertices())
            elif on == "cells":
                vals = np.random.rand(p.n_cells())

            p.add_scalar_quantity("test_vals", vals, defined_on=on)
            p.add_scalar_quantity("test_vals2", vals, defined_on=on, enabled=True)
            p.add_scalar_quantity("test_vals_with_range", vals, defined_on=on, vminmax=(-5.0, 5.0), enabled=True)
            p.add_scalar_quantity("test_vals_with_datatype", vals, defined_on=on, enabled=True, datatype="symmetric")
            p.add_scalar_quantity("test_vals_with_iso2", vals, defined_on=on, cmap="reds", enabled=True)
            p.add_scalar_quantity(
                "test_vals_with_iso2",
                vals,
                defined_on=on,
                cmap="blues",
                isolines_enabled=True,
                isoline_style="stripe",
                isoline_period=0.1,
                isoline_darkness=0.5,
                enabled=True,
            )
            p.add_scalar_quantity(
                "test_vals_with_iso_contour",
                vals,
                defined_on=on,
                cmap="blues",
                isolines_enabled=True,
                isoline_style="contour",
                isoline_period=0.1,
                isoline_contour_thickness=0.4,
                enabled=True,
            )
            p.add_scalar_quantity("test_vals_with_cmap", vals, defined_on=on, enabled=True, cmap="blues")

            ps.show(3)

            # test some additions/removal while we're at it
            p.remove_quantity("test_vals")
            p.remove_quantity("not_here")  # should not error
            p.remove_all_quantities()
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_color(self):
        ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        p = ps.get_volume_mesh("test_mesh")

        for on in ["vertices", "cells"]:
            if on == "vertices":
                vals = np.random.rand(p.n_vertices(), 3)
            elif on == "cells":
                vals = np.random.rand(p.n_cells(), 3)

            p.add_color_quantity("test_vals", vals, defined_on=on)
            p.add_color_quantity("test_vals", vals, defined_on=on, enabled=True)

            ps.show(3)
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_vector(self):
        ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        p = ps.get_volume_mesh("test_mesh")

        for on in ["vertices", "cells"]:
            if on == "vertices":
                vals = np.random.rand(p.n_vertices(), 3)
            elif on == "cells":
                vals = np.random.rand(p.n_cells(), 3)

            p.add_vector_quantity("test_vals1", vals, defined_on=on)
            p.add_vector_quantity("test_vals2", vals, defined_on=on, enabled=True)
            p.add_vector_quantity("test_vals3", vals, defined_on=on, enabled=True, vectortype="ambient")
            p.add_vector_quantity("test_vals4", vals, defined_on=on, enabled=True, length=0.005)
            p.add_vector_quantity("test_vals5", vals, defined_on=on, enabled=True, radius=0.001)
            p.add_vector_quantity("test_vals6", vals, defined_on=on, enabled=True, color=(0.2, 0.5, 0.5))

            ps.show(3)
            p.remove_all_quantities()

        ps.remove_all_structures()
