import unittest

import polyscope as ps

from helpers import assertArrayWithShape, test_transforms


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
