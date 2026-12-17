import unittest

import numpy as np

import polyscope as ps


class TestFloatingQuantities(unittest.TestCase):
    def generate_parameters(self):
        intrinsics = ps.CameraIntrinsics(fov_vertical_deg=60, aspect=2)
        extrinsics = ps.CameraExtrinsics(root=(2.0, 2.0, 2.0), look_dir=(-1.0, -1.0, -1.0), up_dir=(0.0, 1.0, 0.0))
        return ps.CameraParameters(intrinsics, extrinsics)

    def test_remove_floating_quantity(self):
        # nothing has been added yet
        ps.remove_floating_quantity("not here")

        ps.add_scalar_image_quantity("img", np.zeros((20, 30)))
        ps.add_scalar_image_quantity("img2", np.zeros((20, 30)))

        ps.remove_floating_quantity("img", error_if_absent=True)
        with self.assertRaises(RuntimeError):
            ps.remove_floating_quantity("img", error_if_absent=True)
        ps.remove_floating_quantity("img")  # should not error
        ps.remove_floating_quantity("img2", error_if_absent=True)  # the other quantity was left alone
        ps.show(3)

        ps.remove_all_structures()

        with self.assertRaises(RuntimeError):
            ps.remove_floating_quantity("img", error_if_absent=True)

    def test_integer_labels(self):
        positions = np.array([[0.0, 0, 0], [1, 0, 0], [0, 1, 0]])
        values = np.array([7, -42, 123456])

        # explicit positions and values, free-floating and attached to a structure
        lq = ps.add_integer_label_quantity(
            "labels", positions, values, enabled=True, color=(1, 0, 0), background_color=(0, 0, 0, 0.5), size=1.5
        )
        with self.assertRaises(ValueError):
            ps.add_integer_label_quantity("bad labels", positions, [1, 2])
        cloud = ps.register_point_cloud("cloud", positions)
        cloud.add_integer_label_quantity("cloud labels", positions, values, enabled=True)
        ps.show(2)

        # same-size and dynamic-size updates
        lq.reserve_capacity(8)
        lq.update_positions(positions + 0.5)
        lq.update_values(np.array([10, 20, 30]))
        with self.assertRaises(ValueError):
            lq.update_positions(np.zeros((5, 3), dtype=np.float32))
        with self.assertRaises(ValueError):
            lq.update_values(np.zeros(5, dtype=np.int32))
        lq.update_data(np.ones((12, 3), dtype=np.float32), np.arange(12, dtype=np.int32))
        self.assertEqual(lq.n_labels(), 12)
        ps.show(2)
        lq.update_data(np.zeros((0, 3), dtype=np.float32), np.zeros(0, dtype=np.int32))
        self.assertEqual(lq.n_labels(), 0)
        ps.show(2)

        # IndexLabelQuantity rejects explicit data updates
        idx_lq = cloud.add_index_labels()
        with self.assertRaises(RuntimeError):
            idx_lq.update_data(positions, values)

        # slice planes cull the labels
        ps.add_scene_slice_plane().set_draw_plane(True)
        ps.show(3)
        ps.remove_last_scene_slice_plane()

        ps.remove_all_structures()

    def test_floating_scalar_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        cam.add_scalar_image_quantity("scalar_img", np.zeros((dimY, dimX)))
        cam.add_scalar_image_quantity(
            "scalar_img2",
            np.zeros((dimY, dimX)),
            enabled=True,
            image_origin="lower_left",
            datatype="symmetric",
            vminmax=(-3.0, 0.3),
            cmap="reds",
            show_in_camera_billboard=True,
        )
        cam.add_scalar_image_quantity(
            "scalar_img3",
            np.zeros((dimY, dimX)),
            enabled=True,
            show_in_imgui_window=True,
            show_in_camera_billboard=False,
        )
        cam.add_scalar_image_quantity(
            "scalar_img4",
            np.zeros((dimY, dimX)),
            enabled=True,
            show_fullscreen=True,
            show_in_camera_billboard=False,
            transparency=0.5,
        )

        # true floating adder
        ps.add_scalar_image_quantity(
            "scalar_img2",
            np.zeros((dimY, dimX)),
            enabled=True,
            image_origin="lower_left",
            datatype="symmetric",
            vminmax=(-3.0, 0.3),
            cmap="reds",
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_color_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        cam.add_color_image_quantity("color_img", np.zeros((dimY, dimX, 3)))
        cam.add_color_image_quantity(
            "color_img2",
            np.zeros((dimY, dimX, 3)),
            enabled=True,
            image_origin="lower_left",
            show_in_camera_billboard=True,
        )
        cam.add_color_image_quantity(
            "color_img3",
            np.zeros((dimY, dimX, 3)),
            enabled=True,
            show_in_imgui_window=True,
            show_in_camera_billboard=False,
        )
        cam.add_color_image_quantity(
            "color_img4",
            np.zeros((dimY, dimX, 3)),
            enabled=True,
            show_fullscreen=True,
            show_in_camera_billboard=False,
            transparency=0.5,
        )

        # true floating adder
        ps.add_color_image_quantity(
            "color_img2",
            np.zeros((dimY, dimX, 3)),
            enabled=True,
            image_origin="lower_left",
            show_in_camera_billboard=False,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_color_alpha_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        cam.add_color_alpha_image_quantity("color_alpha_img", np.zeros((dimY, dimX, 4)))
        cam.add_color_alpha_image_quantity(
            "color_alpha_img2",
            np.zeros((dimY, dimX, 4)),
            enabled=True,
            image_origin="lower_left",
            show_in_camera_billboard=True,
        )
        cam.add_color_alpha_image_quantity(
            "color_alpha_img3",
            np.zeros((dimY, dimX, 4)),
            enabled=True,
            show_in_imgui_window=True,
            show_in_camera_billboard=False,
            is_premultiplied=True,
        )
        cam.add_color_alpha_image_quantity(
            "color_alpha_img4",
            np.zeros((dimY, dimX, 4)),
            enabled=True,
            show_fullscreen=True,
            show_in_camera_billboard=False,
        )

        # true floating adder
        ps.add_color_alpha_image_quantity(
            "color_alpha_img3",
            np.zeros((dimY, dimX, 4)),
            enabled=True,
            show_in_imgui_window=True,
            show_in_camera_billboard=False,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_depth_render_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        depths = np.zeros((dimY, dimX))
        normals = np.ones((dimY, dimX, 3))

        cam.add_depth_render_image_quantity("render_img", depths, normals)
        cam.add_depth_render_image_quantity(
            "render_img2",
            depths,
            normals,
            enabled=True,
            image_origin="lower_left",
            color=(0.0, 1.0, 0.0),
            material="wax",
            transparency=0.7,
        )

        # true floating adder
        ps.add_depth_render_image_quantity(
            "render_img3",
            depths,
            normals,
            enabled=True,
            image_origin="lower_left",
            color=(0.0, 1.0, 0.0),
            material="wax",
            transparency=0.7,
            allow_fullscreen_compositing=True,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_color_render_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        depths = np.zeros((dimY, dimX))
        normals = np.ones((dimY, dimX, 3))
        colors = np.ones((dimY, dimX, 3))

        cam.add_color_render_image_quantity("render_img", depths, normals, colors)
        cam.add_color_render_image_quantity(
            "render_img2",
            depths,
            normals,
            colors,
            enabled=True,
            image_origin="lower_left",
            material="wax",
            transparency=0.7,
        )

        # true floating adder
        ps.add_color_render_image_quantity(
            "render_img3",
            depths,
            normals,
            colors,
            enabled=True,
            image_origin="lower_left",
            material="wax",
            transparency=0.7,
            allow_fullscreen_compositing=True,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_scalar_render_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        depths = np.zeros((dimY, dimX))
        normals = np.ones((dimY, dimX, 3))
        scalars = np.ones((dimY, dimX))

        cam.add_scalar_render_image_quantity("render_img", depths, normals, scalars)
        cam.add_scalar_render_image_quantity(
            "render_img2",
            depths,
            normals,
            scalars,
            enabled=True,
            image_origin="lower_left",
            material="wax",
            transparency=0.7,
        )

        # true floating adder
        ps.add_scalar_render_image_quantity(
            "render_img3",
            depths,
            normals,
            scalars,
            enabled=True,
            image_origin="lower_left",
            material="wax",
            transparency=0.7,
            allow_fullscreen_compositing=True,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_raw_color_render_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        depths = np.zeros((dimY, dimX))
        colors = np.ones((dimY, dimX, 3))

        cam.add_raw_color_render_image_quantity("render_img", depths, colors)
        cam.add_raw_color_render_image_quantity(
            "render_img2", depths, colors, enabled=True, image_origin="lower_left", transparency=0.7
        )

        # true floating adder
        ps.add_raw_color_render_image_quantity(
            "render_img3",
            depths,
            colors,
            enabled=True,
            image_origin="lower_left",
            transparency=0.7,
            allow_fullscreen_compositing=True,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_raw_color_alpha_render_images(self):
        # technically these can be added to any structure, but we will test them here

        cam = ps.register_camera_view("cam1", self.generate_parameters())

        dimX = 300
        dimY = 600

        depths = np.zeros((dimY, dimX))
        colors = np.ones((dimY, dimX, 4))

        cam.add_raw_color_alpha_render_image_quantity("render_img", depths, colors)
        cam.add_raw_color_alpha_render_image_quantity(
            "render_img2",
            depths,
            colors,
            enabled=True,
            image_origin="lower_left",
            transparency=0.7,
            is_premultiplied=True,
        )

        # true floating adder
        ps.add_raw_color_alpha_render_image_quantity(
            "render_img3",
            depths,
            colors,
            enabled=True,
            image_origin="lower_left",
            transparency=0.7,
            allow_fullscreen_compositing=True,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_image_and_render_image_updates(self):
        dimX, dimY = 12, 8

        # ScalarImageQuantity & ColorImageQuantity
        sq = ps.add_scalar_image_quantity("u_scalar", np.zeros((dimY, dimX), dtype=np.float32), enabled=True)
        s1 = np.arange(dimY * dimX, dtype=np.float32).reshape(dimY, dimX)
        sq.update_data(s1)
        self.assertAlmostEqual(sq.values.get_value(2 * dimX + 3), float(s1[2, 3]))
        with self.assertRaises(ValueError):
            sq.update_data(np.zeros((dimX, dimY), dtype=np.float32))

        cq = ps.add_color_image_quantity("u_color", np.zeros((dimY, dimX, 3), dtype=np.float32), enabled=True)
        rgb = np.full((dimY, dimX, 3), 0.25, dtype=np.float32)
        rgba = np.full((dimY, dimX, 4), 0.5, dtype=np.float32)
        rgba[1, 2] = (0.1, 0.2, 0.3, 0.4)
        cq.update_data(rgb)
        self.assertTrue(np.allclose(cq.colors.get_value(0).as_tuple(), (0.25, 0.25, 0.25)))
        with self.assertRaises(ValueError):
            cq.update_data(rgba)

        caq = ps.add_color_alpha_image_quantity("u_color_a", np.zeros((dimY, dimX, 4), dtype=np.float32), enabled=True)
        caq.update_data(rgba)
        self.assertTrue(np.allclose(caq.colors.get_value(1 * dimX + 2).as_tuple(), (0.1, 0.2, 0.3, 0.4)))
        with self.assertRaises(ValueError):
            caq.update_data(rgb)

        # RenderImageQuantity subclasses
        depths = np.full((dimY, dimX), 1.5, dtype=np.float32)
        normals = np.zeros((dimY, dimX, 3), dtype=np.float32)
        normals[..., 2] = 1.0

        dq = ps.add_depth_render_image_quantity("u_depth", depths, normals, enabled=True)
        dq.update_buffers(depths + 1.0, normals * 0.5)
        self.assertAlmostEqual(dq.depths.get_value(0), 2.5)
        self.assertTrue(np.allclose(dq.normals.get_value(0).as_tuple(), (0.0, 0.0, 0.5)))

        dq_no_n = ps.add_depth_render_image_quantity("u_depth_nonorm", depths, None)
        dq_no_n.update_buffers(depths + 2.0)
        self.assertAlmostEqual(dq_no_n.depths.get_value(0), 3.5)
        with self.assertRaises(ValueError):
            dq_no_n.update_buffers(depths, normals)

        crq = ps.add_color_render_image_quantity("u_crender", depths, normals, rgb)
        crq.update_buffers(depths + 1.0, None, rgb * 2.0)
        crq.update_data(rgb * 3.0)
        self.assertTrue(np.allclose(crq.colors.get_value(0).as_tuple(), (0.75, 0.75, 0.75)))

        srq = ps.add_scalar_render_image_quantity("u_srender", depths, normals, s1)
        srq.update_buffers(depths + 1.0, normals, s1 + 5.0)
        srq.update_data(s1 + 10.0)
        self.assertAlmostEqual(srq.values.get_value(0), 10.0)

        rcq = ps.add_raw_color_render_image_quantity("u_rawc", depths, rgb)
        rcq.update_buffers(depths + 1.0, rgb * 2.0)
        rcq.update_data(rgb * 3.0)
        self.assertTrue(np.allclose(rcq.colors.get_value(0).as_tuple(), (0.75, 0.75, 0.75)))

        rcaq = ps.add_raw_color_alpha_render_image_quantity("u_rawca", depths, rgba)
        rcaq.update_buffers(depths + 1.0, rgba)
        rcaq.update_data(rgba * 0.5)
        self.assertTrue(np.allclose(rcaq.colors.get_value(1 * dimX + 2).as_tuple(), (0.05, 0.1, 0.15, 0.2)))

        ps.show(2)
        ps.remove_all_structures()

    def test_floating_implicit_surface_render(self):
        # this can be called free-floating or on a camera view, but we will test them here

        def sphere_sdf(pts):
            return np.linalg.norm(pts, axis=-1) - 1.0

        # basic
        ps.render_implicit_surface(
            "sphere sdf", sphere_sdf, "fixed_step", subsample_factor=10, n_max_steps=10, enabled=True
        )

        # with some args
        ps.render_implicit_surface(
            "sphere sdf",
            sphere_sdf,
            "sphere_march",
            enabled=True,
            camera_parameters=self.generate_parameters(),
            dim=(50, 75),
            miss_dist=20.5,
            miss_dist_relative=True,
            hit_dist=0.001,
            hit_dist_relative=False,
            step_factor=0.98,
            normal_sample_eps=0.02,
            step_size=0.01,
            step_size_relative=True,
            n_max_steps=50,
            material="wax",
            color=(0.5, 0.5, 0.5),
        )

        # from this camera view
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        ps.render_implicit_surface(
            "sphere sdf", sphere_sdf, "sphere_march", dim=(50, 75), n_max_steps=10, camera_view=cam, enabled=True
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_implicit_surface_color_render(self):
        # this can be called free-floating or on a camera view, but we will test them here

        def sphere_sdf(pts):
            return np.linalg.norm(pts, axis=-1) - 1.0

        def color_func(pts):
            return np.zeros_like(pts)

        # basic
        ps.render_implicit_surface_color(
            "sphere sdf", sphere_sdf, color_func, "fixed_step", subsample_factor=10, n_max_steps=10, enabled=True
        )

        # with some args
        ps.render_implicit_surface_color(
            "sphere sdf",
            sphere_sdf,
            color_func,
            "sphere_march",
            enabled=True,
            camera_parameters=self.generate_parameters(),
            dim=(50, 75),
            miss_dist=20.5,
            miss_dist_relative=True,
            hit_dist=0.001,
            hit_dist_relative=False,
            step_factor=0.98,
            normal_sample_eps=0.02,
            step_size=0.01,
            step_size_relative=True,
            n_max_steps=50,
            material="wax",
        )

        # from this camera view
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        ps.render_implicit_surface_color(
            "sphere sdf",
            sphere_sdf,
            color_func,
            "sphere_march",
            dim=(50, 75),
            n_max_steps=10,
            camera_view=cam,
            enabled=True,
        )

        ps.show(3)
        ps.remove_all_structures()

    def test_floating_implicit_surface_scalar_render(self):
        # this can be called free-floating or on a camera view, but we will test them here

        def sphere_sdf(pts):
            return np.linalg.norm(pts, axis=-1) - 1.0

        def scalar_func(pts):
            return np.ones_like(pts[:, 0])

        # basic
        ps.render_implicit_surface_scalar(
            "sphere sdf", sphere_sdf, scalar_func, "fixed_step", subsample_factor=10, n_max_steps=10, enabled=True
        )

        # with some args
        ps.render_implicit_surface_scalar(
            "sphere sdf",
            sphere_sdf,
            scalar_func,
            "sphere_march",
            enabled=True,
            camera_parameters=self.generate_parameters(),
            dim=(50, 75),
            miss_dist=20.5,
            miss_dist_relative=True,
            hit_dist=0.001,
            hit_dist_relative=False,
            step_factor=0.98,
            normal_sample_eps=0.02,
            step_size=0.01,
            step_size_relative=True,
            n_max_steps=50,
            material="wax",
            cmap="blues",
            vminmax=(0.0, 1.0),
        )

        # from this camera view
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        ps.render_implicit_surface_scalar(
            "sphere sdf",
            sphere_sdf,
            scalar_func,
            "sphere_march",
            dim=(50, 75),
            n_max_steps=10,
            camera_view=cam,
            enabled=True,
        )

        ps.show(3)
        ps.remove_all_structures()
