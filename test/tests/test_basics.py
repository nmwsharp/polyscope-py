import os
import unittest

import numpy as np

import polyscope as ps
import polyscope.imgui as psim


class TestCore(unittest.TestCase):
    def test_show(self):
        ps.show(forFrames=3)

    def test_frame_tick(self):
        for i in range(4):
            ps.frame_tick()

    def test_frame_tick_imgui(self):
        def callback():
            psim.Button("test button")

        ps.set_user_callback(callback)
        for i in range(4):
            ps.frame_tick()

    def test_unshow(self):
        counts = [0]

        def callback():
            counts[0] = counts[0] + 1
            if counts[0] > 2:
                ps.unshow()

        ps.set_user_callback(callback)
        ps.show(10)

        # Make sure that unshow worked, and we stopped short of 10 loop iterations
        self.assertLess(counts[0], 4)

        # Make sure unshow doesn't mess up subsequent calls
        counts[0] = 0

        def callback():
            counts[0] = counts[0] + 1

        ps.set_user_callback(callback)
        ps.show(3)
        self.assertEqual(counts[0], 3)

        ps.clear_user_callback()

    def test_options(self):
        # Remember, polyscope has global state, so we're actually setting these for the remainder of the tests (lol)

        ps.set_program_name("polyscope test prog")
        ps.set_verbosity(2)
        ps.set_print_prefix("[polyscope test] ")
        ps.set_errors_throw_exceptions(True)
        ps.set_max_fps(60)
        ps.set_enable_vsync(True)
        ps.set_use_prefs_file(False)
        ps.set_do_default_mouse_interaction(True)
        ps.set_always_redraw(False)

        self.assertTrue(ps.is_headless() in [True, False])
        ps.set_allow_headless_backends(True)
        ps.set_egl_device_index(-1)

        ps.set_enable_render_error_checks(True)
        ps.set_enable_render_error_checks(True)
        ps.set_warn_for_invalid_values(True)
        ps.set_warn_for_invalid_values(False)
        ps.set_display_message_popups(False)
        ps.set_autocenter_structures(False)
        ps.set_autoscale_structures(False)

        ps.request_redraw()
        self.assertTrue(ps.get_redraw_requested())
        ps.set_always_redraw(False)
        ps.set_frame_tick_limit_fps_mode("ignore_limits")
        ps.set_frame_tick_limit_fps_mode("block_to_hit_target")
        ps.set_frame_tick_limit_fps_mode("skip_frames_to_hit_target")

        ps.set_ui_scale(0.8)
        self.assertAlmostEqual(ps.get_ui_scale(), 0.8)

        ps.set_right_gui_pane_width(600)
        self.assertEqual(ps.get_right_gui_pane_width(), 600)

        ps.set_build_gui(True)
        ps.set_render_scene(True)
        ps.set_open_imgui_window_for_user_callback(True)
        ps.set_invoke_user_callback_for_nested_show(False)
        ps.set_give_focus_on_show(False)

        ps.set_background_color((0.7, 0.8, 0.9))
        ps.set_background_color((0.7, 0.8, 0.9, 0.9))
        ps.get_background_color()

        ps.get_final_scene_color_texture_native_handle()

        ps.show(3)

        # these makes tests run a little faster
        ps.set_max_fps(-1)
        ps.set_enable_vsync(False)

    def test_callbacks(self):
        # Simple callback function
        # (we use 'counts' to ensure it gets called)
        counts = [0]

        def sample_callback():
            counts[0] = counts[0] + 1

        ps.set_user_callback(sample_callback)
        ps.show(3)
        self.assertEqual(3, counts[0])  # Make sure the callback got called
        ps.clear_user_callback()
        ps.show(3)
        self.assertEqual(3, counts[0])  # Make sure the callback didn't get called any more
        ps.clear_user_callback()  # Make sure clearing twice is ok

        ## Test other callback functions
        def do_nothing_callback():
            pass

        ps.set_configure_imgui_style_callback(do_nothing_callback)
        ps.clear_configure_imgui_style_callback()

        def do_nothing_font_callback(atlas):
            # never actually gets called, but at least it has a reasonable signature
            return None, None

        ps.set_prepare_imgui_fonts_callback(do_nothing_font_callback)
        ps.clear_prepare_imgui_fonts_callback()

        def do_nothing_callback_2(arg):
            pass

        ps.set_files_dropped_callback(do_nothing_callback)
        ps.clear_files_dropped_callback()

    def test_view_options(self):
        ps.set_navigation_style("turntable")
        ps.set_navigation_style("free")
        ps.set_navigation_style("planar")
        ps.set_navigation_style("none")
        ps.set_navigation_style("first_person")
        ps.set_navigation_style(ps.get_navigation_style())

        ps.set_up_dir("x_up")
        ps.set_up_dir("neg_x_up")
        ps.set_up_dir("y_up")
        ps.set_up_dir("neg_y_up")
        ps.set_up_dir("z_up")
        ps.set_up_dir("neg_z_up")
        ps.set_up_dir(ps.get_up_dir())

        ps.set_front_dir("x_front")
        ps.set_front_dir("neg_x_front")
        ps.set_front_dir("y_front")
        ps.set_front_dir("neg_y_front")
        ps.set_front_dir("z_front")
        ps.set_front_dir("neg_z_front")
        ps.set_front_dir(ps.get_front_dir())

        ps.set_vertical_fov_degrees(50.0)
        self.assertEqual(ps.get_vertical_fov_degrees(), 50.0)
        self.assertGreater(ps.get_aspect_ratio_width_over_height(), 0.01)

        ps.set_view_projection_mode("orthographic")
        ps.set_view_projection_mode("perspective")

        ps.set_camera_view_matrix(ps.get_camera_view_matrix())

        ps.set_view_center_raw((0.1, 0.1, 0.2))
        ps.set_view_center_and_look_at(ps.get_view_center(), fly_to=True)
        ps.set_view_center_and_project(ps.get_view_center())

        default_w = 800
        default_h = 600
        ps.set_window_size(default_w, default_h)
        self.assertEqual(ps.get_window_size(), (default_w, default_h))

        ps.show(3)  # buffer might not resize until we show

        tup = ps.get_buffer_size()
        w, h = int(tup[0]), int(tup[1])
        self.assertAlmostEqual(default_w / default_h, w / h)

        ps.set_window_resizable(True)
        self.assertEqual(ps.get_window_resizable(), True)

        ps.show(3)

        ps.set_up_dir("y_up")

    def test_camera_movement(self):
        ps.reset_camera_to_home_view()

        ps.look_at((0.0, 0.0, 5.0), (1.0, 1.0, 1.0))
        ps.look_at(np.array((0.0, 0.0, 5.0)), (1.0, 1.0, 1.0), fly_to=True)

        ps.look_at_dir((0.0, 0.0, 5.0), (1.0, 1.0, 1.0), (-1.0, -1.0, 0.0))
        ps.look_at_dir((0.0, 0.0, 5.0), (1.0, 1.0, 1.0), np.array((-1.0, -1.0, 0.0)), fly_to=True)

        ps.show(3)

    def test_view_json(self):
        ps.set_view_from_json(ps.get_view_as_json())

    def test_screen_coords(self):
        io = psim.GetIO()
        screen_coords = io.MousePos
        world_ray = ps.screen_coords_to_world_ray(screen_coords)
        self.assertEqual(len(world_ray), 3)
        world_pos = ps.screen_coords_to_world_position(screen_coords)
        self.assertEqual(len(world_pos), 3)

    def test_viewports(self):
        # basic viewport creation and navigation
        ps.create_viewport_grid(2, 2)
        self.assertEqual(ps.get_num_viewports(), 4)
        ps.add_viewport_labels(["a", "b", "c", "d"])
        ps.show(3)
        ps.remove_all_annotations()
        self.assertGreater(ps.get_active_viewport_buffer_width(), 0)
        self.assertGreater(ps.get_active_viewport_buffer_height(), 0)

        ps.activate_viewport(1)
        self.assertEqual(ps.get_active_viewport_index(), 1)
        ps.activate_viewport(0)

        ps.set_viewports_share_navigation(True)
        self.assertEqual(ps.get_viewports_share_navigation(), True)
        ps.set_viewports_share_navigation(False)

        # manual viewport setup
        ps.set_num_viewports(2)
        ps.activate_viewport(0)
        ps.set_active_viewport_relative_location(0.0, 0.0)
        ps.set_active_viewport_relative_size(0.5, 1.0)
        ps.activate_viewport(1)
        ps.set_active_viewport_relative_location(0.5, 0.0)
        ps.set_active_viewport_relative_size(0.5, 1.0)

        ps.show(3)

        # coordinate conversion (logical pixel screen_coords and integer buffer_inds, origin top-left)
        win_w, win_h = ps.get_window_size()
        rect0 = ps.get_viewport_imgui_rect(0)
        rect1 = ps.get_viewport_imgui_rect(1)
        self.assertEqual(len(rect0), 4)
        self.assertAlmostEqual(rect0[0] + rect0[2], rect1[0], places=4)

        left_sc = (0.25 * win_w, 0.5 * win_h)
        right_sc = (0.75 * win_w, 0.5 * win_h)
        self.assertEqual(ps.screen_coords_to_viewport_ind(left_sc), 0)
        self.assertEqual(ps.screen_coords_to_viewport_ind(right_sc), 1)

        right_bi = ps.screen_coords_to_buffer_inds(right_sc)
        self.assertEqual(len(right_bi), 2)
        self.assertEqual(ps.buffer_inds_to_viewport_ind(right_bi), 1)
        recovered_sc = ps.buffer_inds_to_screen_coords(right_bi[0], right_bi[1])
        self.assertAlmostEqual(recovered_sc[0], right_sc[0], delta=2.0)
        self.assertAlmostEqual(recovered_sc[1], right_sc[1], delta=2.0)

        local_coords, iviewport = ps.screen_coords_global_to_viewport(right_sc)
        self.assertEqual(iviewport, 1)
        self.assertEqual(len(local_coords), 2)
        global_sc = ps.screen_coords_viewport_to_global(local_coords, iviewport)
        self.assertAlmostEqual(global_sc[0], right_sc[0], places=3)
        self.assertAlmostEqual(global_sc[1], right_sc[1], places=3)
        # default viewport_ind=-1 uses active viewport (currently 1)
        global_sc_default = ps.screen_coords_viewport_to_global(local_coords)
        self.assertAlmostEqual(global_sc_default[0], right_sc[0], places=3)

        local_inds, iviewport2 = ps.buffer_inds_global_to_viewport(right_bi)
        self.assertEqual(iviewport2, 1)
        global_bi = ps.buffer_inds_viewport_to_global(local_inds, iviewport2)
        self.assertEqual(tuple(global_bi), right_bi)
        global_bi_default = ps.buffer_inds_viewport_to_global(local_inds)
        self.assertEqual(tuple(global_bi_default), right_bi)

        sc = ps.buffer_inds_to_screen_coords_viewport(10, 10, 0)
        self.assertEqual(len(sc), 2)

        bi = ps.screen_coords_to_buffer_inds_viewport((50.0, 50.0), 0)
        self.assertEqual(len(bi), 2)

        # viewport variants take coordinates local to a viewport (active viewport by default)
        ray = ps.buffer_inds_to_world_ray_viewport((10, 10), 0)
        self.assertEqual(len(ray), 3)
        ray = ps.screen_coords_to_world_ray_viewport((50.0, 50.0))
        self.assertEqual(len(ray), 3)

        pos = ps.screen_coords_and_depth_to_world_position_viewport((50.0, 50.0), 0.5, 0)
        self.assertEqual(len(pos), 3)

        # the plain variants take global coordinates
        ray = ps.buffer_inds_to_world_ray(right_bi)
        self.assertEqual(len(ray), 3)

        pos = ps.screen_coords_and_depth_to_world_position(right_sc, 0.5)
        self.assertEqual(len(pos), 3)

        # PickResult exposes viewport fields, and pick() accepts optional viewport_ind
        pr_global = ps.pick(screen_coords=right_sc)
        self.assertEqual(pr_global.viewport_ind, 1)
        self.assertEqual(len(pr_global.viewport_screen_coords), 2)
        self.assertEqual(len(pr_global.viewport_buffer_inds), 2)
        pr_local = ps.pick(buffer_inds=pr_global.viewport_buffer_inds, viewport_ind=1)
        self.assertEqual(pr_local.viewport_ind, 1)
        self.assertEqual(pr_local.buffer_inds, pr_global.buffer_inds)
        pr_active = ps.pick(screen_coords=local_coords, viewport_ind=-1)
        self.assertEqual(pr_active.viewport_ind, 1)

        # reset cleanly to a single full-window viewport
        ps.set_viewports_share_navigation(True)
        ps.create_viewport_grid(1, 1)

    def test_ground_options(self):
        ps.set_ground_plane_mode("none")
        ps.set_ground_plane_mode("tile")
        ps.set_ground_plane_mode("tile_reflection")
        ps.set_ground_plane_mode("shadow_only")

        ps.set_ground_plane_height_factor(1.5, is_relative=False)
        ps.set_ground_plane_height_factor(0.0)

        ps.set_ground_plane_height(0.0)
        ps.set_ground_plane_height_mode("automatic")
        ps.set_ground_plane_height_mode("manual")

        ps.set_shadow_blur_iters(3)
        ps.set_shadow_darkness(0.1)

        ps.show(3)

    def test_transparency_options(self):
        ps.set_transparency_mode("none")
        ps.set_transparency_mode("simple")
        ps.set_transparency_mode("pretty")

        ps.set_transparency_render_passes(6)

        ps.show(3)

        ps.set_transparency_mode("none")

    def test_render_options(self):
        ps.set_SSAA_factor(2)
        ps.show(3)
        ps.set_SSAA_factor(1)

    def test_screenshot(self):
        ps.add_text_label("hello", (0.5, 0.5))  # annotations are included in screenshots
        ps.screenshot()
        ps.screenshot(transparent_bg=False)
        ps.screenshot(include_UI=True)
        ps.screenshot("test_shot.png", transparent_bg=True)

        ps.set_screenshot_extension(".jpg")
        ps.set_screenshot_extension(".png")

        buff = ps.screenshot_to_buffer(False)
        w, h = ps.get_buffer_size()
        self.assertEqual(buff.shape, (h, w, 4))

        buff = ps.screenshot_to_buffer(False, include_UI=True)

        ps.show(3)
        ps.remove_all_annotations()

        # Delete the files which are created
        try:
            os.remove("screenshot_000000.png")
            os.remove("screenshot_000001.png")
            os.remove("screenshot_000002.png")
            os.remove("test_shot.png")
        except FileNotFoundError:
            pass

    def test_screenshot_during_frame(self):
        errors = []

        def callback():
            # the UI cannot be captured while it is being drawn
            for func in [ps.screenshot, ps.screenshot_to_buffer]:
                try:
                    func(include_UI=True)
                except RuntimeError as e:
                    errors.append(str(e))
            ps.screenshot("test_later.png", include_UI=True, after_frame_finishes=True)

        ps.set_user_callback(callback)
        ps.show(3)
        ps.clear_user_callback()

        self.assertIn("after_frame_finishes=True", errors[0])
        self.assertIn("after_frame_finishes=True", errors[1])
        self.assertTrue(os.path.exists("test_later.png"))
        os.remove("test_later.png")

    def test_picking(self):
        res = ps.pick(buffer_inds=(77, 88))
        self.assertIsInstance(res, ps.PickResult)

        res = ps.pick(screen_coords=(0.78, 0.96))
        self.assertIsInstance(res, ps.PickResult)

        ps.show(3)

    def test_scene_extents(self):
        ps.set_automatically_compute_scene_extents(False)

        ps.set_length_scale(3.0)
        self.assertAlmostEqual(ps.get_length_scale(), 3.0)

        low = np.array((-1, -2.0, -3.0))
        high = np.array((1.0, 2.0, 3.0))
        ps.set_bounding_box(low, high)
        plow, phigh = ps.get_bounding_box()
        self.assertTrue(np.abs(plow - low).sum() < 0.0001)
        self.assertTrue(np.abs(phigh - high).sum() < 0.0001)

        ps.set_automatically_compute_scene_extents(True)

    def test_text_label_annotations(self):
        label = ps.add_text_label("hello", (0.5, 0.5), anchor=(0.5, 0.5), color=(1, 0, 0), size=2.0, name="label A")
        self.assertTrue(ps.has_text_label("label A"))
        self.assertEqual(label.get_text(), "hello")
        self.assertEqual(label.get_size(), 2.0)
        np.testing.assert_allclose(label.get_color(), (1, 0, 0, 1))

        label.set_text("goodbye").set_background_color((1, 1, 1, 0.5)).set_position((0.1, 0.9))
        self.assertEqual(ps.get_text_label("label A").get_text(), "goodbye")
        with self.assertRaises(RuntimeError):
            ps.add_text_label("again", (0, 0), name="label A")

        # without a name, a unique one is generated
        unnamed = ps.add_text_label("line 1\nline 2", (0.2, 0.2))
        self.assertTrue(ps.has_text_label(unnamed.get_name()))

        ps.show(3)

        unnamed.remove()
        ps.remove_text_label("label A")
        self.assertFalse(ps.has_text_label("label A"))
        with self.assertRaises(RuntimeError):
            ps.get_text_label("label A")

    def test_ui_advanced_custom_build(self):
        def manual_build_callback():
            ps.build_polyscope_gui()
            ps.build_structure_gui()
            ps.build_pick_gui()

        # disable the standard function
        ps.set_build_gui(False)
        ps.set_user_callback(manual_build_callback)
        ps.show(3)  # smoke test

        # unset
        ps.set_user_callback(None)
        ps.set_build_gui(True)


class TestStructureManagement(unittest.TestCase):
    def test_remove_all(self):
        pass

    def test_get_structure(self):
        # (Gaussian particles are omitted, as they require optional dependencies)
        verts = np.random.rand(4, 3)
        tris = np.array([[0, 1, 2], [0, 2, 3]])
        camera_params = ps.CameraParameters(
            ps.CameraIntrinsics(fov_vertical_deg=60, aspect=2),
            ps.CameraExtrinsics(root=(2.0, 2.0, 2.0), look_dir=(-1.0, -1.0, -1.0), up_dir=(0.0, 1.0, 0.0)),
        )

        # give them all the same name, so the type is what distinguishes them
        registered = {
            "Surface Mesh": ps.register_surface_mesh("test", verts, tris),
            "Simple Triangle Mesh": ps.register_simple_triangle_mesh("test", verts, tris),
            "Point Cloud": ps.register_point_cloud("test", verts),
            "Curve Network": ps.register_curve_network("test", verts, "line"),
            "Volume Mesh": ps.register_volume_mesh("test", verts, tets=np.array([[0, 1, 2, 3]])),
            "Volume Grid": ps.register_volume_grid("test", (3, 4, 5), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)),
            "Sparse Volume Grid": ps.register_sparse_volume_grid(
                "test", (0.0, 0.0, 0.0), (1.0, 1.0, 1.0), np.array([[0, 0, 0]])
            ),
            "Camera View": ps.register_camera_view("test", camera_params),
        }

        for type_name, s in registered.items():
            found = ps.get_structure(type_name, "test")
            self.assertIs(type(found), type(s))
            self.assertEqual(found.get_name(), "test")

        with self.assertRaisesRegex(ValueError, "unknown structure type"):
            ps.get_structure("bad type", "test")
        with self.assertRaises(ValueError):
            ps.get_structure("Point Cloud", "not here")

        ps.remove_all_structures()
