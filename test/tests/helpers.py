import os.path as path

import numpy as np

import polyscope as ps

# Path to test assets
assets_prefix = path.join(path.dirname(__file__), "..", "assets")


def assertArrayWithShape(self, arr, shape):
    self.assertTrue(isinstance(arr, np.ndarray))
    self.assertEqual(tuple(arr.shape), tuple(shape))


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
