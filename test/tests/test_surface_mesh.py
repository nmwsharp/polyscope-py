import unittest
from typing import Any

import numpy as np

import polyscope as ps

from helpers import test_transforms


class TestSurfaceMesh(unittest.TestCase):
    def generate_verts(self, n_pts=10):
        np.random.seed(777)
        return np.random.rand(n_pts, 3)

    def generate_faces(self, n_pts=10):
        np.random.seed(777)
        return np.random.randint(0, n_pts, size=(2 * n_pts, 3))

    def test_add_remove(self):
        # add
        n = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        self.assertTrue(ps.has_surface_mesh("test_mesh"))
        self.assertFalse(ps.has_surface_mesh("nope"))
        self.assertEqual(n.n_vertices(), 10)
        self.assertEqual(n.n_faces(), 20)
        self.assertGreater(n.n_edges(), 1)
        self.assertEqual(n.n_corners(), 3 * 20)
        self.assertEqual(n.n_halfedges(), 3 * 20)

        # remove by name
        ps.register_surface_mesh("test_mesh2", self.generate_verts(), self.generate_faces())
        ps.remove_surface_mesh("test_mesh2")
        self.assertTrue(ps.has_surface_mesh("test_mesh"))
        self.assertFalse(ps.has_surface_mesh("test_mesh2"))

        # remove by ref
        c = ps.register_surface_mesh("test_mesh2", self.generate_verts(), self.generate_faces())
        c.remove()
        self.assertTrue(ps.has_surface_mesh("test_mesh"))
        self.assertFalse(ps.has_surface_mesh("test_mesh2"))

        # get by name
        ps.register_surface_mesh("test_mesh3", self.generate_verts(), self.generate_faces())
        p = ps.get_surface_mesh("test_mesh3")  # should be wrapped instance, not underlying PSB instance
        self.assertTrue(isinstance(p, ps.SurfaceMesh))

        ps.remove_all_structures()

    def test_index_labels(self):
        m = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        m.add_vertex_index_labels(color=(0, 0, 1))
        m.add_face_index_labels()
        ps.show(3)
        ps.remove_all_structures()

    def test_add_quad(self):
        n_pts = 10
        faces = np.random.randint(0, n_pts, size=(2 * n_pts, 4))
        ps.register_surface_mesh("test_mesh", self.generate_verts(), faces)
        ps.show(3)
        ps.remove_all_structures()

    def test_add_varied_degree(self):
        n_face = 20
        faces = []
        for i in range(n_face):
            faces.append(
                [
                    0,
                    1,
                    2,
                ]
            )
            faces.append([0, 1, 2, 4])
            faces.append([0, 1, 2, 4, 5])

        ps.register_surface_mesh("test_mesh", self.generate_verts(), faces)
        ps.show(3)
        ps.remove_all_structures()

    def test_render(self):
        ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        ps.show(3)
        ps.remove_all_structures()

    def test_options(self):
        p = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())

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

        # Smooth shade
        p.set_smooth_shade(True)
        ps.show(3)
        self.assertTrue(p.get_smooth_shade())
        p.set_smooth_shade(False)
        ps.show(3)

        # Shade style
        for style in ["smooth", "flat"]:
            p.set_shade_style(style)
            ps.show(3)
            self.assertEqual(p.get_shade_style(), style)

        # Edge width
        p.set_edge_width(1.5)
        ps.show(3)
        self.assertAlmostEqual(p.get_edge_width(), 1.5)

        # Selection mode
        p.set_selection_mode("auto")
        p.set_selection_mode("vertices_only")
        p.set_selection_mode("faces_only")
        ps.show(3)

        # Material
        p.set_material("candy")
        self.assertEqual("candy", p.get_material())
        p.set_material("clay")

        # Back face
        p.set_back_face_policy("different")
        self.assertEqual("different", p.get_back_face_policy())
        p.set_back_face_policy("custom")
        self.assertEqual("custom", p.get_back_face_policy())
        p.set_back_face_color((0.25, 0.25, 0.25))
        self.assertEqual((0.25, 0.25, 0.25), p.get_back_face_color())
        p.set_back_face_policy("cull")

        # Transparency
        p.set_transparency(0.8)
        self.assertAlmostEqual(0.8, p.get_transparency())

        # Mark elements as used
        # p.set_corner_permutation(np.random.permutation(p.n_corners())) # not required
        p.mark_corners_as_used()
        p.set_edge_permutation(np.random.permutation(p.n_edges()))
        p.mark_edges_as_used()
        p.set_halfedge_permutation(np.random.permutation(p.n_halfedges()))
        p.mark_halfedges_as_used()

        # Set with optional arguments
        ps.register_surface_mesh(
            "test_mesh",
            self.generate_verts(),
            self.generate_faces(),
            enabled=True,
            material="wax",
            color=(1.0, 0.0, 0.0),
            edge_color=(0.5, 0.5, 0.5),
            smooth_shade=True,
            edge_width=0.5,
            back_face_policy="cull",
            back_face_color=(0.1, 0.1, 0.1),
            transparency=0.9,
        )

        # Make sure shadows work
        ps.set_ground_plane_mode("shadow_only")

        ps.show(3)
        ps.remove_all_structures()
        ps.set_transparency_mode("none")

    def test_transform(self):
        p = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        test_transforms(self, p)
        ps.remove_all_structures()

    def test_slice_plane(self):
        p = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())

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
        verts = self.generate_verts()
        faces = self.generate_faces()
        p = ps.register_surface_mesh("test_mesh", verts, faces)
        nV, nF = p.n_vertices(), p.n_faces()
        vsq = p.add_scalar_quantity("vs", np.zeros(nV, dtype=np.float32), enabled=True)
        vcq = p.add_color_quantity("vc", np.zeros((nV, 3), dtype=np.float32))
        pq = p.add_parameterization_quantity("uv", np.zeros((nV, 2), dtype=np.float32))
        tsq = p.add_scalar_quantity("ts", np.zeros((8, 6), dtype=np.float32), defined_on="texture", param_name="uv")
        tcq = p.add_color_quantity("tc", np.zeros((8, 6, 3), dtype=np.float32), defined_on="texture", param_name="uv")
        vvq = p.add_vector_quantity("vv", np.zeros((nV, 3), dtype=np.float32), enabled=True)
        bx = np.tile(np.array([1.0, 0.0, 0.0], dtype=np.float32), (nF, 1))
        by = np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (nF, 1))
        ftq = p.add_tangent_vector_quantity("ft", np.zeros((nF, 2), dtype=np.float32), bx, by, defined_on="faces")
        ps.show(2)

        p.update_vertex_positions(verts - 0.5)
        vsq.update_data(np.ones(nV, dtype=np.float32))
        vcq.update_data(np.ones((nV, 3), dtype=np.float32))
        pq.update_data(np.ones((nV, 2), dtype=np.float32))
        tsq.update_data(np.ones((8, 6), dtype=np.float32))
        tcq.update_data(np.ones((8, 6, 3), dtype=np.float32))
        vvq.update_data(np.ones((nV, 3), dtype=np.float32))
        ftq.update_data(np.ones((nF, 2), dtype=np.float32))
        ftq.update_tangent_basis(
            np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (nF, 1)),
            np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (nF, 1)),
        )
        ps.show(2)

        with self.assertRaises(RuntimeError):
            p.update_vertex_positions(np.zeros((nV + 1, 3), dtype=np.float32))
        with self.assertRaises(RuntimeError):
            ftq.update_tangent_basis(np.zeros((nF + 1, 3), dtype=np.float32), by)
        with self.assertRaises(ValueError):
            tsq.update_data(np.zeros((6, 8), dtype=np.float32))
        with self.assertRaises(ValueError):
            tcq.update_data(np.zeros((6, 8, 3), dtype=np.float32))
        ps.remove_all_structures()

    def test_2D(self):
        np.random.seed(777)
        points2D = self.generate_verts()[:, :2]

        p = ps.register_surface_mesh("test_mesh", points2D, self.generate_faces())
        ps.show(3)

        newPos = points2D - 0.5
        p.update_vertex_positions(newPos)

        ps.show(3)
        ps.remove_all_structures()

    def test_permutation(self):
        p = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())

        p.set_edge_permutation(np.random.permutation(p.n_edges()))

        p.set_corner_permutation(np.random.permutation(p.n_corners()))

        p.set_halfedge_permutation(np.random.permutation(p.n_halfedges()))

        p = ps.register_surface_mesh("test_mesh2", self.generate_verts(), self.generate_faces())

        p.set_all_permutations(
            edge_perm=np.random.permutation(p.n_edges()),
            corner_perm=np.random.permutation(p.n_corners()),
            halfedge_perm=np.random.permutation(p.n_halfedges()),
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_permutation_with_size(self):
        p = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())

        p.set_edge_permutation(np.random.permutation(p.n_edges()), 3 * p.n_edges())

        p.set_corner_permutation(np.random.permutation(p.n_corners()), 3 * p.n_corners())

        p.set_halfedge_permutation(np.random.permutation(p.n_halfedges()), 3 * p.n_halfedges())

        p = ps.register_surface_mesh("test_mesh2", self.generate_verts(), self.generate_faces())

        p.set_all_permutations(
            edge_perm=np.random.permutation(p.n_edges()),
            edge_perm_size=3 * p.n_edges(),
            corner_perm=np.random.permutation(p.n_corners()),
            corner_perm_size=3 * p.n_corners(),
            halfedge_perm=np.random.permutation(p.n_halfedges()),
            halfedge_perm_size=p.n_halfedges(),
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_scalar(self):
        for on in ["vertices", "faces", "edges", "halfedges", "corners", "texture"]:
            ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
            p = ps.get_surface_mesh("test_mesh")

            param_name = None  # used for texture case only

            extra_args: dict[str, Any] = {}
            if on == "vertices":
                vals = np.random.rand(p.n_vertices())
            elif on == "faces":
                vals = np.random.rand(p.n_faces())
            elif on == "edges":
                vals = np.random.rand(p.n_edges())
                p.set_edge_permutation(np.random.permutation(p.n_edges()))
            elif on == "halfedges":
                vals = np.random.rand(p.n_halfedges())
            elif on == "corners":
                vals = np.random.rand(p.n_corners())
            elif on == "texture":
                param_vals = np.random.rand(p.n_vertices(), 2)
                param_name = "test_param"
                p.add_parameterization_quantity(param_name, param_vals, defined_on="vertices", enabled=True)
                vals = np.random.rand(20, 30)
                extra_args["filter_mode"] = "nearest"

            p.add_scalar_quantity("test_vals", vals, defined_on=on, param_name=param_name)
            p.add_scalar_quantity("test_vals2", vals, defined_on=on, param_name=param_name, enabled=True)
            p.add_scalar_quantity(
                "test_vals_with_range", vals, defined_on=on, param_name=param_name, vminmax=(-5.0, 5.0), enabled=True
            )
            p.add_scalar_quantity(
                "test_vals_with_datatype",
                vals,
                defined_on=on,
                param_name=param_name,
                enabled=True,
                datatype="symmetric",
            )
            p.add_scalar_quantity(
                "test_vals_with_cmap", vals, defined_on=on, param_name=param_name, enabled=True, cmap="blues"
            )
            p.add_scalar_quantity(
                "test_vals_with_iso_old",
                vals,
                defined_on=on,
                param_name=param_name,
                cmap="blues",
                isolines_enabled=True,
                isoline_width=0.1,
                isoline_darkness=0.5,
                enabled=True,
            )
            p.add_scalar_quantity(
                "test_vals_with_iso2",
                vals,
                defined_on=on,
                param_name=param_name,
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
                param_name=param_name,
                cmap="blues",
                isolines_enabled=True,
                isoline_style="contour",
                isoline_period=0.1,
                isoline_contour_thickness=0.4,
                enabled=True,
            )
            p.add_scalar_quantity(
                "test_vals_with_extra", vals, defined_on=on, param_name=param_name, enabled=True, **extra_args
            )

            ps.show(3)

            # test some additions/removal while we're at it
            p.remove_quantity("test_vals")
            p.remove_quantity("not_here")  # should not error
            p.remove_all_quantities()
            p.remove_all_quantities()

            ps.remove_all_structures()

    def test_color(self):
        ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        p = ps.get_surface_mesh("test_mesh")

        for on in ["vertices", "faces", "texture"]:
            param_name = None  # used for texture case only

            extra_args: dict[str, Any] = {}
            if on == "vertices":
                vals = np.random.rand(p.n_vertices(), 3)
            elif on == "faces":
                vals = np.random.rand(p.n_faces(), 3)
            elif on == "texture":
                param_vals = np.random.rand(p.n_vertices(), 2)
                param_name = "test_param"
                p.add_parameterization_quantity(param_name, param_vals, defined_on="vertices", enabled=True)
                vals = np.random.rand(20, 30, 3)
                extra_args["filter_mode"] = "linear"

            p.add_color_quantity("test_vals", vals, defined_on=on, param_name=param_name)
            p.add_color_quantity("test_vals", vals, defined_on=on, param_name=param_name, enabled=True, **extra_args)

            ps.show(3)
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_distance(self):
        ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        p = ps.get_surface_mesh("test_mesh")

        for on in ["vertices"]:
            if on == "vertices":
                vals = np.random.rand(p.n_vertices())

            p.add_distance_quantity("test_vals", vals, defined_on=on)
            p.add_distance_quantity("test_vals2", vals, defined_on=on, enabled=True)
            p.add_distance_quantity("test_vals_with_range", vals, defined_on=on, vminmax=(-5.0, 5.0), enabled=True)
            p.add_distance_quantity("test_vals_with_signed", vals, defined_on=on, enabled=True, signed=True)
            p.add_distance_quantity("test_vals_with_unsigned", vals, defined_on=on, enabled=True, signed=False)
            p.add_distance_quantity("test_vals_with_stripe", vals, defined_on=on, enabled=True, stripe_size=0.01)
            p.add_distance_quantity(
                "test_vals_with_stripe_reltrue",
                vals,
                defined_on=on,
                enabled=True,
                stripe_size=0.01,
                stripe_size_relative=True,
            )
            p.add_distance_quantity(
                "test_vals_with_stripe_relfalse",
                vals,
                defined_on=on,
                enabled=True,
                stripe_size=0.01,
                stripe_size_relative=False,
            )

            ps.show(3)

            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_parameterization(self):
        ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        p = ps.get_surface_mesh("test_mesh")

        for on in ["vertices", "corners"]:
            if on == "vertices":
                vals = np.random.rand(p.n_vertices(), 2)
            elif on == "corners":
                vals = np.random.rand(p.n_corners(), 2)

            cA = (0.1, 0.2, 0.3)
            cB = (0.4, 0.5, 0.6)

            p.add_parameterization_quantity("test_vals1", vals, defined_on=on, enabled=True)

            p.add_parameterization_quantity("test_vals2", vals, defined_on=on, coords_type="world")
            p.add_parameterization_quantity("test_vals3", vals, defined_on=on, coords_type="unit")

            p.add_parameterization_quantity("test_vals4", vals, defined_on=on, viz_style="checker")
            p.add_parameterization_quantity("test_vals5", vals, defined_on=on, viz_style="grid")
            p.add_parameterization_quantity("test_vals6", vals, defined_on=on, viz_style="local_check")
            p.add_parameterization_quantity("test_vals7", vals, defined_on=on, viz_style="local_rad")

            p.add_parameterization_quantity("test_vals8", vals, defined_on=on, grid_colors=(cA, cB))
            p.add_parameterization_quantity("test_vals9", vals, defined_on=on, checker_colors=(cA, cB))
            p.add_parameterization_quantity("test_vals10", vals, defined_on=on, checker_size=0.1)
            p.add_parameterization_quantity("test_vals11", vals, defined_on=on, cmap="blues")

            ps.show(3)

            # Test island labels
            island_labels = np.random.randint(0, 10, size=p.n_faces())
            p.add_parameterization_quantity(
                "test_vals_check_islands",
                vals,
                defined_on=on,
                enabled=True,
                viz_style="checker_islands",
                island_labels=island_labels,
            )
            ps.show(3)

            # Test curve network from seams
            p.add_parameterization_quantity(
                "test_vals_curve_network", vals, defined_on=on, enabled=True, create_curve_network_from_seams=""
            )
            p.add_parameterization_quantity(
                "test_vals_curve_network",
                vals,
                defined_on=on,
                enabled=True,
                create_curve_network_from_seams="my network",
            )
            ps.show(3)

            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_vector(self):
        ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        p = ps.get_surface_mesh("test_mesh")

        for on in ["vertices", "faces"]:
            if on == "vertices":
                vals = np.random.rand(p.n_vertices(), 3)
            elif on == "faces":
                vals = np.random.rand(p.n_faces(), 3)

            p.add_vector_quantity("test_vals1", vals, defined_on=on)
            p.add_vector_quantity("test_vals2", vals, defined_on=on, enabled=True)
            p.add_vector_quantity("test_vals3", vals, defined_on=on, enabled=True, vectortype="ambient")
            p.add_vector_quantity("test_vals4", vals, defined_on=on, enabled=True, length=0.005)
            p.add_vector_quantity("test_vals5", vals, defined_on=on, enabled=True, radius=0.001)
            p.add_vector_quantity("test_vals5", vals, defined_on=on, enabled=True, material="candy")
            p.add_vector_quantity("test_vals6", vals, defined_on=on, enabled=True, color=(0.2, 0.5, 0.5))

            # 2D
            p.add_vector_quantity("test_vals7", vals[:, :2], defined_on=on, enabled=True, radius=0.001)

            ps.show(3)
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_tangent_vector(self):
        ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        p = ps.get_surface_mesh("test_mesh")

        for on in ["vertices", "faces"]:
            if on == "vertices":
                vals = np.random.rand(p.n_vertices(), 2)
                basisX = np.random.rand(p.n_vertices(), 3)
                basisY = np.random.rand(p.n_vertices(), 3)
            elif on == "faces":
                vals = np.random.rand(p.n_faces(), 2)
                basisX = np.random.rand(p.n_faces(), 3)
                basisY = np.random.rand(p.n_faces(), 3)

            p.add_tangent_vector_quantity("test_vals1", vals, basisX, basisY, defined_on=on)
            p.add_tangent_vector_quantity("test_vals2", vals, basisX, basisY, defined_on=on, enabled=True)
            p.add_tangent_vector_quantity(
                "test_vals3", vals, basisX, basisY, defined_on=on, enabled=True, vectortype="ambient"
            )
            p.add_tangent_vector_quantity("test_vals4", vals, basisX, basisY, defined_on=on, enabled=True, length=0.005)
            p.add_tangent_vector_quantity("test_vals5", vals, basisX, basisY, defined_on=on, enabled=True, radius=0.001)
            p.add_tangent_vector_quantity(
                "test_vals6", vals, basisX, basisY, defined_on=on, enabled=True, color=(0.2, 0.5, 0.5)
            )
            p.add_tangent_vector_quantity("test_vals7", vals, basisX, basisY, defined_on=on, enabled=True, radius=0.001)
            p.add_tangent_vector_quantity("test_vals8", vals, basisX, basisY, n_sym=4, defined_on=on, enabled=True)

            ps.show(3)
            p.remove_all_quantities()

        ps.remove_all_structures()

    def test_one_form_tangent_vector(self):
        ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        p = ps.get_surface_mesh("test_mesh")

        p.set_edge_permutation(np.random.permutation(p.n_edges()))

        vals = np.random.rand(p.n_edges())
        orients = np.random.rand(p.n_edges()) > 0.5

        q1 = p.add_one_form_vector_quantity("test_vals1", vals, orients)
        p.add_one_form_vector_quantity("test_vals2", vals, orients, enabled=True)
        p.add_one_form_vector_quantity("test_vals3", vals, orients, enabled=True)
        p.add_one_form_vector_quantity("test_vals4", vals, orients, enabled=True, length=0.005)
        p.add_one_form_vector_quantity("test_vals5", vals, orients, enabled=True, radius=0.001)
        p.add_one_form_vector_quantity("test_vals6", vals, orients, enabled=True, color=(0.2, 0.5, 0.5))
        p.add_one_form_vector_quantity("test_vals7", vals, orients, enabled=True, radius=0.001)

        ps.show(3)

        q1.update_data(np.random.rand(p.n_edges()))
        q1.update_data(np.random.rand(p.n_edges()), orientations=~orients)
        with self.assertRaises(RuntimeError):
            q1.update_data(np.zeros(p.n_edges() + 1))
        ps.show(2)
        p.remove_all_quantities()

        ps.remove_all_structures()

    def test_variable_radius(self):
        for on in ["vertices", "faces", "corners"]:
            ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
            p = ps.get_surface_mesh("test_mesh")

            if on == "vertices":
                vals = np.random.rand(p.n_vertices())
            elif on == "faces":
                vals = np.random.rand(p.n_faces())
            elif on == "corners":
                vals = np.random.rand(p.n_corners())

            p.add_scalar_quantity("test_vals", vals, defined_on=on)

            p.set_transparency_quantity("test_vals")
            ps.show(3)
            p.clear_transparency_quantity()
            ps.show(3)

            ps.remove_all_structures()
