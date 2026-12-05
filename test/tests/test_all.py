import os
import os.path as path
import unittest

import numpy as np

import polyscope as ps
import polyscope.imgui as psim

# Path to test assets
assets_prefix = path.join(path.dirname(__file__), "..", "assets")


def assertArrayWithShape(self, arr, shape):
    self.assertTrue(isinstance(arr, np.ndarray))
    self.assertEqual(tuple(arr.shape), tuple(shape))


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

    def test_groups(self):
        pts = np.zeros((10, 3))
        pt_cloud_0 = ps.register_point_cloud("cloud0", pts)
        pt_cloud_1 = ps.register_point_cloud("cloud1", pts)
        pt_cloud_2 = ps.register_point_cloud("cloud2", pts)

        groupA = ps.create_group("group_A")
        groupB = ps.create_group("group_B")
        groupC = ps.create_group("group_C")

        groupA.add_child_group(groupB)
        groupA.add_child_group("group_C")
        self.assertTrue(set(groupA.get_child_group_names()) == set(["group_B", "group_C"]))

        pt_cloud_0.add_to_group(groupA)
        pt_cloud_1.add_to_group("group_A")
        groupA.add_child_structure(pt_cloud_2)
        self.assertTrue(set(groupA.get_child_structure_names()) == set(["cloud0", "cloud1", "cloud2"]))

        groupA.set_enabled(False)
        groupB.set_show_child_details(True)
        groupC.set_hide_descendants_from_structure_lists(True)

        ps.show(3)

        groupA.remove_child_group(groupB)
        groupA.remove_child_group("group_C")
        groupA.remove_child_structure(pt_cloud_0)

        ps.remove_group(groupB, True)
        ps.remove_group("group_C", False)

        ps.show(3)

        ps.remove_all_groups()

        ps.remove_all_structures()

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

    def test_group_iteration(self):
        pts = np.zeros((4, 3))
        group = ps.create_group("group")
        child = ps.create_group("child group")
        group.add_child_group(child)

        # structures of different types which share a name, plus a nested one
        ps.register_point_cloud("shared", pts).add_to_group(group)
        ps.register_curve_network("shared", pts, "line").add_to_group(group)
        ps.register_point_cloud("nested", pts).add_to_group(child)

        # only direct children are returned, as objects of the right types
        found = sorted((type(s).__name__, s.get_name()) for s in group.get_child_structures())
        self.assertEqual(found, [("CurveNetwork", "shared"), ("PointCloud", "shared")])
        self.assertEqual([g.get_name() for g in group.get_child_groups()], ["child group"])

        ps.remove_all_groups()
        ps.remove_all_structures()

    def test_groups_demo_example(self):
        # make a point cloud
        pts = np.zeros((300, 3))
        psCloud = ps.register_point_cloud("my cloud", pts)

        # make a curve network
        nodes = np.zeros((4, 3))
        edges = np.array([[1, 3], [3, 0], [1, 0], [0, 2]])
        psCurve = ps.register_curve_network("my network", nodes, edges)

        # create a group for these two objects
        group = ps.create_group("my group")
        psCurve.add_to_group(group)  # you also say psCurve.add_to_group("my group")
        psCloud.add_to_group(group)

        # toggle the enabled state for everything in the group
        group.set_enabled(False)

        # hide items in group from displaying in the UI
        # (useful if you are registering huge numbers of structures you don't always need to see)
        group.set_hide_descendants_from_structure_lists(True)
        group.set_show_child_details(False)

        # nest groups inside of other groups
        super_group = ps.create_group("py parent group")
        super_group.add_child_group(group)

        ps.show(3)

        ps.remove_all_groups()
        ps.remove_all_structures()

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


def test_transforms(t, s):
    T = np.array([[1.0, 0.0, 0.0, 3.0], [0.0, 0.0, -1.0, -2.0], [0.0, 1.0, 0.0, 5.0], [0.0, 0.0, 0.0, 1.0]])
    v = np.array([1.0, 2.0, 3.0])

    s.get_transform()
    s.get_position()
    s.center_bounding_box()
    s.rescale_to_unit()

    s.reset_transform()
    t.assertTrue(np.abs(s.get_transform() - np.eye(4)).sum() < 1e-4)
    t.assertTrue(np.abs(s.get_position()).sum() < 1e-4)

    s.set_transform(T)
    t.assertTrue(np.abs(s.get_transform() - T).sum() < 1e-4)

    s.reset_transform()
    s.set_position(v)
    t.assertTrue(np.abs(s.get_position() - v).sum() < 1e-4)

    s.translate(v)
    t.assertTrue(np.abs(s.get_position() - 2.0 * v).sum() < 1e-4)

    s.set_transform_gizmo_enabled(True)
    t.assertTrue(s.get_transform_gizmo_enabled())
    s.set_transform_gizmo_enabled(False)


def test_viewport_visibility_helper(t, s):
    ps.create_viewport_grid(2, 1)

    s.set_viewport_visibility(0, False)
    t.assertFalse(s.get_viewport_visibility(0))
    s.set_viewport_visibility(0, True)
    t.assertTrue(s.get_viewport_visibility(0))

    s.set_viewport_visibility_all(False)
    t.assertFalse(s.get_viewport_visibility(0))
    t.assertFalse(s.get_viewport_visibility(1))

    s.set_viewport_visibility_exclusive(1)
    t.assertFalse(s.get_viewport_visibility(0))
    t.assertTrue(s.get_viewport_visibility(1))

    s.set_viewport_visibility_all(True)
    ps.set_num_viewports(1)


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
        ps.show(3)

        newPos = self.generate_points() - 0.5
        p.update_node_positions(newPos)

        ps.show(3)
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
        for style in ["smooth", "flat", "tri_flat"]:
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
        p = ps.register_surface_mesh("test_mesh", self.generate_verts(), self.generate_faces())
        ps.show(3)

        newPos = self.generate_verts() - 0.5
        p.update_vertex_positions(newPos)

        ps.show(3)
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

            extra_args = {}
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

            extra_args = {}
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

        p.add_one_form_vector_quantity("test_vals1", vals, orients)
        p.add_one_form_vector_quantity("test_vals2", vals, orients, enabled=True)
        p.add_one_form_vector_quantity("test_vals3", vals, orients, enabled=True)
        p.add_one_form_vector_quantity("test_vals4", vals, orients, enabled=True, length=0.005)
        p.add_one_form_vector_quantity("test_vals5", vals, orients, enabled=True, radius=0.001)
        p.add_one_form_vector_quantity("test_vals6", vals, orients, enabled=True, color=(0.2, 0.5, 0.5))
        p.add_one_form_vector_quantity("test_vals7", vals, orients, enabled=True, radius=0.001)

        ps.show(3)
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
        p = ps.register_volume_mesh("test_mesh", self.generate_verts(), self.generate_tets())
        ps.show(3)

        newPos = self.generate_verts() - 0.5
        p.update_vertex_positions(newPos)

        ps.show(3)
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


class TestSparseVolumeGrid(unittest.TestCase):
    def generate_test_grid(self, name="test_sparse_grid"):
        # Create a small set of occupied cells
        occupied_cells = np.array(
            [
                [0, 0, 0],
                [1, 0, 0],
                [0, 1, 0],
                [0, 0, 1],
                [1, 1, 0],
                [1, 0, 1],
                [0, 1, 1],
                [1, 1, 1],
            ],
            dtype=np.int32,
        )
        origin = (0.0, 0.0, 0.0)
        grid_cell_width = (0.1, 0.1, 0.1)
        return ps.register_sparse_volume_grid(name, origin, grid_cell_width, occupied_cells), occupied_cells

    def test_add_remove(self):
        # add
        n, _ = self.generate_test_grid("test_sparse_grid")
        self.assertTrue(ps.has_sparse_volume_grid("test_sparse_grid"))
        self.assertFalse(ps.has_sparse_volume_grid("nope"))
        self.assertEqual(n.n_cells(), 8)

        # remove by name
        self.generate_test_grid("test_sparse_grid2")
        ps.remove_sparse_volume_grid("test_sparse_grid2")
        self.assertTrue(ps.has_sparse_volume_grid("test_sparse_grid"))
        self.assertFalse(ps.has_sparse_volume_grid("test_sparse_grid2"))

        # remove by ref
        c, _ = self.generate_test_grid("test_sparse_grid2")
        c.remove()
        self.assertTrue(ps.has_sparse_volume_grid("test_sparse_grid"))
        self.assertFalse(ps.has_sparse_volume_grid("test_sparse_grid2"))

        # get by name
        self.generate_test_grid("test_sparse_grid3")
        p = ps.get_sparse_volume_grid("test_sparse_grid3")
        self.assertTrue(isinstance(p, ps.SparseVolumeGrid))

        ps.remove_all_structures()

    def test_index_labels(self):
        grid, _ = self.generate_test_grid()
        grid.add_cell_index_labels()
        ps.show(3)
        ps.remove_all_structures()

    def test_render(self):
        self.generate_test_grid("test_sparse_grid")
        ps.show(3)
        ps.remove_all_structures()

    def test_options(self):
        p, _ = self.generate_test_grid("test_sparse_grid")

        # misc getters
        p.n_nodes()
        p.n_cells()
        p.get_origin()
        p.get_grid_cell_width()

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
        occupied_cells = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=np.int32)
        ps.register_sparse_volume_grid(
            "test_sparse_grid",
            (0.0, 0.0, 0.0),
            (0.1, 0.1, 0.1),
            occupied_cells,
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
        p, _ = self.generate_test_grid("test_sparse_grid")
        test_transforms(self, p)
        ps.remove_all_structures()

    def test_slice_plane(self):
        p, _ = self.generate_test_grid("test_sparse_grid")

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

    def test_cell_scalar(self):
        p, occupied_cells = self.generate_test_grid("test_sparse_grid")
        n_cells = len(occupied_cells)

        vals = np.random.rand(n_cells).astype(np.float32)

        p.add_scalar_quantity("test_vals", vals, defined_on="cells")
        p.add_scalar_quantity("test_vals2", vals, defined_on="cells", enabled=True)
        p.add_scalar_quantity("test_vals_with_range", vals, defined_on="cells", vminmax=(-5.0, 5.0), enabled=True)
        p.add_scalar_quantity("test_vals_with_datatype", vals, defined_on="cells", enabled=True, datatype="symmetric")
        p.add_scalar_quantity("test_vals_with_cmap", vals, defined_on="cells", enabled=True, cmap="blues")

        ps.show(3)

        # test some additions/removal while we're at it
        p.remove_quantity("test_vals")
        p.remove_quantity("not_here")  # should not error
        p.remove_all_quantities()
        p.remove_all_quantities()

        ps.remove_all_structures()

    def test_node_scalar(self):
        p, occupied_cells = self.generate_test_grid("test_sparse_grid")

        # Build node indices: for each cell (i,j,k) the 8 corner nodes are (i+dx, j+dy, k+dz)
        node_set = set()
        for cell in occupied_cells:
            for dx in range(2):
                for dy in range(2):
                    for dz in range(2):
                        node_set.add((cell[0] + dx, cell[1] + dy, cell[2] + dz))
        node_indices = np.array(list(node_set), dtype=np.int32)
        node_values = np.random.rand(len(node_indices)).astype(np.float32)

        p.add_scalar_quantity("test_vals", node_values, defined_on="nodes", node_indices=node_indices)
        p.add_scalar_quantity("test_vals2", node_values, defined_on="nodes", node_indices=node_indices, enabled=True)
        p.add_scalar_quantity(
            "test_vals_with_range",
            node_values,
            defined_on="nodes",
            node_indices=node_indices,
            vminmax=(-5.0, 5.0),
            enabled=True,
        )
        p.add_scalar_quantity(
            "test_vals_with_datatype",
            node_values,
            defined_on="nodes",
            node_indices=node_indices,
            enabled=True,
            datatype="symmetric",
        )

        ps.show(3)

        p.remove_all_quantities()
        ps.remove_all_structures()

    def test_cell_color(self):
        p, occupied_cells = self.generate_test_grid("test_sparse_grid")
        n_cells = len(occupied_cells)

        colors = np.random.rand(n_cells, 3).astype(np.float32)

        p.add_color_quantity("test_colors", colors, defined_on="cells")
        p.add_color_quantity("test_colors2", colors, defined_on="cells", enabled=True)

        ps.show(3)

        p.remove_all_quantities()
        ps.remove_all_structures()

    def test_node_color(self):
        p, occupied_cells = self.generate_test_grid("test_sparse_grid")

        # Build node indices
        node_set = set()
        for cell in occupied_cells:
            for dx in range(2):
                for dy in range(2):
                    for dz in range(2):
                        node_set.add((cell[0] + dx, cell[1] + dy, cell[2] + dz))
        node_indices = np.array(list(node_set), dtype=np.int32)
        node_colors = np.random.rand(len(node_indices), 3).astype(np.float32)

        p.add_color_quantity("test_colors", node_colors, defined_on="nodes", node_indices=node_indices)
        p.add_color_quantity("test_colors2", node_colors, defined_on="nodes", node_indices=node_indices, enabled=True)

        ps.show(3)

        p.remove_all_quantities()
        ps.remove_all_structures()

    def test_mark_nodes_as_used(self):
        p, _ = self.generate_test_grid("test_sparse_grid")
        p.mark_nodes_as_used()
        ps.show(3)
        ps.remove_all_structures()

    def test_render_mode(self):
        p, _ = self.generate_test_grid("test_sparse_grid")

        # Default should be gridcube
        self.assertEqual(p.get_render_mode(), "gridcube")
        ps.show(3)

        # Switch to wireframe
        p.set_render_mode("wireframe")
        self.assertEqual(p.get_render_mode(), "wireframe")
        ps.show(3)

        # Wireframe radius
        p.set_wireframe_radius(2.0)
        self.assertAlmostEqual(p.get_wireframe_radius(), 2.0)
        ps.show(3)

        p.set_wireframe_radius(0.5)
        self.assertAlmostEqual(p.get_wireframe_radius(), 0.5)
        ps.show(3)

        # Wireframe color
        wf_color = (1.0, 0.0, 0.0)
        p.set_wireframe_color(wf_color)
        ret_color = p.get_wireframe_color()
        for i in range(3):
            self.assertAlmostEqual(ret_color[i], wf_color[i])
        ps.show(3)

        # Switch back
        p.set_render_mode("gridcube")
        self.assertEqual(p.get_render_mode(), "gridcube")
        ps.show(3)

        # Register with wireframe mode
        occupied_cells = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=np.int32)
        p2 = ps.register_sparse_volume_grid(
            "test_sparse_grid_wf",
            (0.0, 0.0, 0.0),
            (0.1, 0.1, 0.1),
            occupied_cells,
            render_mode="wireframe",
        )
        self.assertEqual(p2.get_render_mode(), "wireframe")
        ps.show(3)

        ps.remove_all_structures()


class TestCameraView(unittest.TestCase):
    def generate_parameters(self):
        intrinsics = ps.CameraIntrinsics(fov_vertical_deg=60, aspect=2)
        extrinsics = ps.CameraExtrinsics(root=(2.0, 2.0, 2.0), look_dir=(-1.0, -1.0, -1.0), up_dir=(0.0, 1.0, 0.0))
        return ps.CameraParameters(intrinsics, extrinsics)

    def test_add_remove(self):
        # add
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        self.assertIsInstance(cam, ps.CameraView)
        self.assertTrue(ps.has_camera_view("cam1"))
        self.assertFalse(ps.has_camera_view("nope"))

        # remove by name
        ps.register_camera_view("cam2", self.generate_parameters())
        ps.remove_camera_view("cam2")
        self.assertTrue(ps.has_camera_view("cam1"))
        self.assertFalse(ps.has_camera_view("cam2"))

        # remove by ref
        c = ps.register_camera_view("cam3", self.generate_parameters())
        c.remove()
        self.assertTrue(ps.has_camera_view("cam1"))
        self.assertFalse(ps.has_camera_view("cam3"))

        # get by name
        ps.register_camera_view("cam3", self.generate_parameters())
        p = ps.get_camera_view("cam3")  # should be wrapped instance, not underlying PSB instance
        self.assertTrue(isinstance(p, ps.CameraView))

        ps.remove_all_structures()

    def test_render(self):
        ps.register_camera_view("cam1", self.generate_parameters())
        ps.show(3)
        ps.remove_all_structures()

    def test_transform(self):
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        test_transforms(self, cam)
        ps.remove_all_structures()

    def test_options(self):
        cam = ps.register_camera_view("cam1", self.generate_parameters())

        # widget color
        color = (0.3, 0.3, 0.5)
        cam.set_widget_color(color)
        ret_color = cam.get_widget_color()
        for i in range(3):
            self.assertAlmostEqual(ret_color[i], color[i])

        # widget thickness
        cam.set_widget_thickness(0.03)
        self.assertAlmostEqual(0.03, cam.get_widget_thickness())

        # widget focal length
        cam.set_widget_focal_length(0.03, False)
        self.assertAlmostEqual(0.03, cam.get_widget_focal_length())

        ps.show(3)
        ps.remove_all_structures()

    def test_update(self):
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        cam.update_camera_parameters(self.generate_parameters())

        ps.show(3)
        ps.remove_all_structures()

    def test_camera_things(self):
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        cam.set_view_to_this_camera()
        ps.show(3)
        cam.set_view_to_this_camera(with_flight=True)
        ps.show(3)

        ps.remove_all_structures()

    def test_camera_parameters(self):
        cam = ps.register_camera_view("cam1", self.generate_parameters())
        params = cam.get_camera_parameters()

        self.assertTrue(isinstance(params.get_intrinsics(), ps.CameraIntrinsics))
        self.assertTrue(isinstance(params.get_extrinsics(), ps.CameraExtrinsics))

        assertArrayWithShape(self, params.get_R(), [3, 3])
        assertArrayWithShape(self, params.get_T(), [3])
        assertArrayWithShape(self, params.get_view_mat(), [4, 4])
        assertArrayWithShape(self, params.get_E(), [4, 4])
        assertArrayWithShape(self, params.get_position(), [3])
        assertArrayWithShape(self, params.get_look_dir(), [3])
        assertArrayWithShape(self, params.get_up_dir(), [3])
        assertArrayWithShape(self, params.get_right_dir(), [3])
        assertArrayWithShape(self, params.get_camera_frame()[0], [3])
        assertArrayWithShape(self, params.get_camera_frame()[1], [3])
        assertArrayWithShape(self, params.get_camera_frame()[2], [3])

        self.assertTrue(isinstance(params.get_fov_vertical_deg(), float))
        self.assertTrue(isinstance(params.get_aspect(), float))

        dimX = 300
        dimY = 200
        rays = params.generate_camera_rays((dimX, dimY))
        assertArrayWithShape(self, rays, [dimY, dimX, 3])
        ray_corners = params.generate_camera_ray_corners()
        assertArrayWithShape(self, ray_corners, [4, 3])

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
        ps.add_integer_label_quantity(
            "labels", positions, values, enabled=True, color=(1, 0, 0), background_color=(0, 0, 0, 0.5), size=1.5
        )
        with self.assertRaises(ValueError):
            ps.add_integer_label_quantity("bad labels", positions, [1, 2])
        cloud = ps.register_point_cloud("cloud", positions)
        cloud.add_integer_label_quantity("cloud labels", positions, values, enabled=True)

        ps.show(3)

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


class TestManagedBuffers(unittest.TestCase):
    def test_managed_buffer_basics(self):
        # NOTE: this only tests the float & vec3 versions, really there are variant methods for each type

        def generate_points(n_pts=10):
            np.random.seed(777)
            return np.random.rand(n_pts, 3)

        def generate_scalar(n_pts=10):
            np.random.seed(777)
            return np.random.rand(n_pts)

        # create a dummy point cloud;
        ps_cloud = ps.register_point_cloud("test_cloud", generate_points())
        ps_cloud.add_scalar_quantity("test_vals", generate_scalar())
        ps.show(3)

        # test a quantity buffer of float
        scalar_buf = ps_cloud.get_quantity_buffer("test_vals", "values")
        self.assertEqual(scalar_buf.size(), 10)
        self.assertTrue(scalar_buf.has_data())
        scalar_buf.get_value(3)
        scalar_buf.update_data(generate_scalar())

        # test a structure buffer of vec3
        pos_buf = ps_cloud.get_buffer("points")
        self.assertEqual(pos_buf.size(), 10)
        self.assertTrue(pos_buf.has_data())
        pos_buf.summary_string()
        pos_buf.get_value(3)
        pos_buf.update_data(generate_points())

        ps.show(3)

        # test a free-floating quantity buffer
        dimX = 200
        dimY = 300
        ps.add_scalar_image_quantity("test_float_img", np.zeros((dimY, dimX)))
        img_buf = ps.get_quantity_buffer("test_float_img", "values")
        self.assertEqual(img_buf.size(), dimX * dimY)
        self.assertTrue(img_buf.has_data())
        img_buf.summary_string()
        img_buf.get_value(3)
        img_buf.update_data(np.zeros(dimX * dimY))

        # test key presses
        # if psim.IsKeyPressed(psim.ImGuiKey_A):
        #     pass

        ps.show(3)


def make_simple_triangle_mesh(n_verts=20, n_faces=30, seed=42):
    """Helper: random simple triangle mesh with given counts."""
    np.random.seed(seed)
    verts = np.random.rand(n_verts, 3).astype(np.float32)
    faces = np.random.randint(0, n_verts, size=(n_faces, 3)).astype(np.int32)
    return verts, faces


class TestSimpleTriangleMesh(unittest.TestCase):
    def generate_verts(self, n_pts=10):
        np.random.seed(777)
        return np.random.rand(n_pts, 3)

    def generate_faces(self, n_pts=10):
        np.random.seed(777)
        return np.random.randint(0, n_pts, size=(2 * n_pts, 3))

    def test_add_remove(self):
        # add
        m = ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())
        self.assertTrue(ps.has_simple_triangle_mesh("test_stm"))
        self.assertFalse(ps.has_simple_triangle_mesh("nope"))
        self.assertEqual(m.n_vertices(), 10)
        self.assertEqual(m.n_faces(), 20)

        # remove by name
        ps.register_simple_triangle_mesh("test_stm2", self.generate_verts(), self.generate_faces())
        ps.remove_simple_triangle_mesh("test_stm2")
        self.assertTrue(ps.has_simple_triangle_mesh("test_stm"))
        self.assertFalse(ps.has_simple_triangle_mesh("test_stm2"))

        # remove by ref
        c = ps.register_simple_triangle_mesh("test_stm2", self.generate_verts(), self.generate_faces())
        c.remove()
        self.assertTrue(ps.has_simple_triangle_mesh("test_stm"))
        self.assertFalse(ps.has_simple_triangle_mesh("test_stm2"))

        # get by name
        ps.register_simple_triangle_mesh("test_stm3", self.generate_verts(), self.generate_faces())
        p = ps.get_simple_triangle_mesh("test_stm3")
        self.assertTrue(isinstance(p, ps.SimpleTriangleMesh))

        ps.remove_all_structures()

    def test_index_labels(self):
        m = ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())
        m.add_vertex_index_labels()
        ps.show(3)
        ps.remove_all_structures()

    def test_render(self):
        ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())
        ps.show(3)
        ps.remove_all_structures()

    def test_options(self):
        p = ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())

        # Enabled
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

        # Edge color and width
        edge_color = (0.1, 0.8, 0.2)
        p.set_edge_color(edge_color)
        ret_edge_color = p.get_edge_color()
        for i in range(3):
            self.assertAlmostEqual(ret_edge_color[i], edge_color[i])
        p.set_edge_width(1.5)
        self.assertAlmostEqual(p.get_edge_width(), 1.5)
        ps.show(3)
        p.set_edge_width(0.0)
        self.assertAlmostEqual(p.get_edge_width(), 0.0)

        # Back face policy
        p.set_back_face_policy("different")
        self.assertEqual("different", p.get_back_face_policy())
        p.set_back_face_policy("custom")
        self.assertEqual("custom", p.get_back_face_policy())
        p.set_back_face_color((0.25, 0.25, 0.25))
        self.assertEqual((0.25, 0.25, 0.25), p.get_back_face_color())
        p.set_back_face_policy("cull")

        # Material
        p.set_material("candy")
        self.assertEqual("candy", p.get_material())
        p.set_material("clay")

        # Selection mode
        p.set_selection_mode("vertices_only")
        self.assertEqual("vertices_only", p.get_selection_mode())
        p.set_selection_mode("faces_only")
        self.assertEqual("faces_only", p.get_selection_mode())

        ps.show(3)
        ps.remove_all_structures()

    def test_update(self):
        p = ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())

        # update vertex positions (same count)
        new_verts = np.random.rand(10, 3).astype(np.float32)
        p.update_vertex_positions(new_verts)
        ps.show(3)

        # update both vertices and faces (counts may change)
        new_verts2 = np.random.rand(8, 3).astype(np.float32)
        new_faces2 = np.random.randint(0, 8, size=(12, 3)).astype(np.int32)
        p.update_mesh(new_verts2, new_faces2)
        self.assertEqual(p.n_vertices(), 8)
        self.assertEqual(p.n_faces(), 12)
        ps.show(3)

        ps.remove_all_structures()

    def test_reserve(self):
        p = ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())
        p.reserve_mesh_capacity(100, 200)  # should not raise
        ps.remove_all_structures()

    def test_scalar(self):
        p = ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())
        n_verts = p.n_vertices()
        n_faces = p.n_faces()

        # vertex scalar
        vals = np.random.rand(n_verts).astype(np.float32)
        p.add_scalar_quantity("vert_scalar", vals, enabled=True)
        ps.show(3)

        # vertex scalar with options
        p.add_scalar_quantity("vert_scalar_sym", vals, datatype="symmetric")
        p.add_scalar_quantity("vert_scalar_mag", vals, datatype="magnitude")
        ps.show(3)

        # face scalar
        f_vals = np.random.rand(n_faces).astype(np.float32)
        p.add_scalar_quantity("face_scalar", f_vals, defined_on="faces", enabled=True)
        ps.show(3)

        ps.remove_all_structures()

    def test_color(self):
        p = ps.register_simple_triangle_mesh("test_stm", self.generate_verts(), self.generate_faces())
        n_verts = p.n_vertices()
        n_faces = p.n_faces()

        # vertex color
        cols = np.random.rand(n_verts, 3).astype(np.float32)
        p.add_color_quantity("vert_color", cols, enabled=True)
        ps.show(3)

        # face color
        f_cols = np.random.rand(n_faces, 3).astype(np.float32)
        p.add_color_quantity("face_color", f_cols, defined_on="faces", enabled=True)
        ps.show(3)

        ps.remove_all_structures()

    def test_update_sizes_and_quantities(self):
        sizes = [
            (5, 8),  # small
            (50, 80),  # grow big
            (10, 15),  # shrink back down
            (200, 350),  # grow very large
            (3, 4),  # shrink to minimum
            (100, 180),  # mid-size to finish
        ]

        verts0, faces0 = make_simple_triangle_mesh(*sizes[0])
        p = ps.register_simple_triangle_mesh("stm_sz", verts0, faces0)

        # Add all four quantity types before any update — they'll be replaced
        # on each iteration as the size changes.
        v_scalar = p.add_scalar_quantity("v_scalar", np.zeros(sizes[0][0], dtype=np.float32), enabled=True)
        f_scalar = p.add_scalar_quantity(
            "f_scalar", np.zeros(sizes[0][1], dtype=np.float32), defined_on="faces", enabled=True
        )
        v_color = p.add_color_quantity("v_color", np.zeros((sizes[0][0], 3), dtype=np.float32), enabled=True)
        f_color = p.add_color_quantity(
            "f_color", np.zeros((sizes[0][1], 3), dtype=np.float32), defined_on="faces", enabled=True
        )

        ps.show(3)

        for n_verts, n_faces in sizes[1:]:
            verts, faces = make_simple_triangle_mesh(n_verts, n_faces, seed=n_verts)

            # Update the mesh geometry (counts change)
            p.update_mesh(verts, faces)
            self.assertEqual(p.n_vertices(), n_verts)
            self.assertEqual(p.n_faces(), n_faces)

            # Update quantities in-place with the new size
            v_scalar.update_data(np.random.rand(n_verts).astype(np.float32))
            f_scalar.update_data(np.random.rand(n_faces).astype(np.float32))
            v_color.update_data(np.random.rand(n_verts, 3).astype(np.float32))
            f_color.update_data(np.random.rand(n_faces, 3).astype(np.float32))

            ps.show(3)

            # Re-add quantities with the new size (replaces old ones)
            v_scalar_data = np.random.rand(n_verts).astype(np.float32)
            f_scalar_data = np.random.rand(n_faces).astype(np.float32)
            v_color_data = np.random.rand(n_verts, 3).astype(np.float32)
            f_color_data = np.random.rand(n_faces, 3).astype(np.float32)

            v_scalar = p.add_scalar_quantity("v_scalar", v_scalar_data, enabled=True)
            f_scalar = p.add_scalar_quantity("f_scalar", f_scalar_data, defined_on="faces", enabled=True)
            v_color = p.add_color_quantity("v_color", v_color_data, enabled=True)
            f_color = p.add_color_quantity("f_color", f_color_data, defined_on="faces", enabled=True)

            ps.show(3)

        ps.remove_all_structures()

    def test_wireframe_with_quantities(self):
        verts, faces = make_simple_triangle_mesh(20, 30)
        p = ps.register_simple_triangle_mesh("stm_wf", verts, faces, edge_width=1.5, edge_color=(0.1, 0.1, 0.1))
        ps.show(3)

        p.add_scalar_quantity("v_scalar", np.random.rand(20).astype(np.float32), enabled=True)
        ps.show(3)
        p.add_scalar_quantity("f_scalar", np.random.rand(30).astype(np.float32), defined_on="faces", enabled=True)
        ps.show(3)
        f_color = p.add_color_quantity(
            "f_color", np.random.rand(30, 3).astype(np.float32), defined_on="faces", enabled=True
        )
        ps.show(3)

        verts2, faces2 = make_simple_triangle_mesh(50, 80, seed=99)
        p.update_mesh(verts2, faces2)
        f_color.update_data(np.random.rand(80, 3).astype(np.float32))
        ps.show(3)

        ps.remove_all_structures()
