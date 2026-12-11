import unittest

import numpy as np

import polyscope as ps
import polyscope_bindings as psb

try:
    import torch
except ImportError:
    torch = None


class TestCUDADeviceInterop(unittest.TestCase):
    def setUp(self):
        if psb.get_render_engine_backend_name() not in ("openGL3_glfw", "openGL3_egl"):
            self.skipTest("Real OpenGL backend not active")
        if torch is None or not torch.cuda.is_available():
            self.skipTest("PyTorch with CUDA not available")

    def tearDown(self):
        ps.remove_everything()

    def test_cuda_buffer_update_and_resize(self):
        assert torch is not None
        mesh = ps.register_simple_triangle_mesh(
            "cuda_stm", np.zeros((4, 3), dtype=np.float32), np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
        )
        mesh.reserve_mesh_capacity(8, 8)
        ps.show(2)

        vbuf = mesh.get_buffer("vertices")
        fbuf = mesh.get_buffer("faces")

        # Same-size write
        v1 = torch.arange(12, dtype=torch.float32, device="cuda").reshape(4, 3)
        vbuf.update_data_from_device(v1)
        self.assertTrue(np.allclose(vbuf.get_value(2).as_tuple(), v1[2].cpu().numpy()))

        # Shrink within capacity
        v2 = torch.linspace(0.0, 1.0, 9, dtype=torch.float32, device="cuda").reshape(3, 3)
        vbuf.update_data_from_device(v2, allow_resize=True)
        self.assertEqual(mesh.n_vertices(), 3)
        self.assertTrue(np.allclose(vbuf.get_value(1).as_tuple(), v2[1].cpu().numpy()))

        # Grow past capacity (unregisters, reallocates, re-registers)
        v3 = torch.linspace(-1.0, 1.0, 36, dtype=torch.float32, device="cuda").reshape(12, 3)
        vbuf.update_data_from_device(v3, allow_resize=True)
        self.assertEqual(mesh.n_vertices(), 12)
        self.assertTrue(np.allclose(vbuf.get_value(11).as_tuple(), v3[11].cpu().numpy()))

        # Empty resize (0 elements) and allow_resize=False error
        vbuf.update_data_from_device(torch.zeros((0, 3), dtype=torch.float32, device="cuda"), allow_resize=True)
        self.assertEqual(mesh.n_vertices(), 0)
        with self.assertRaises(ValueError):
            vbuf.update_data_from_device(v1, allow_resize=False)

        # Unsigned index buffer accepts int32 device tensors
        f1 = torch.tensor([[0, 1, 2], [1, 2, 3], [0, 2, 3]], dtype=torch.int32, device="cuda")
        fbuf.update_data_from_device(f1, allow_resize=True)
        self.assertEqual(mesh.n_faces(), 3)
        self.assertEqual(fbuf.get_value(1).as_tuple(), (1, 2, 3))

    def test_cuda_texture_2d_update(self):
        assert torch is not None
        q = ps.add_scalar_image_quantity("cuda_img", np.zeros((8, 12), dtype=np.float32), enabled=True)
        ps.show(2)

        img1 = torch.linspace(0.0, 1.0, 8 * 12, dtype=torch.float32, device="cuda").reshape(8, 12)
        q.get_buffer("values").update_data_from_device(img1)
        ps.show(2)

    def test_cuda_arrays_in_general_api(self):
        assert torch is not None
        # Contiguous, non-contiguous slice, and grad-tracked CUDA tensors all work seamlessly
        pts = torch.randn(10, 4, dtype=torch.float32, device="cuda", requires_grad=True)[:, :3]
        vals = torch.linspace(0.0, 1.0, 10, dtype=torch.float32, device="cuda")
        pc = ps.register_point_cloud("cuda_pc", pts)
        pc.add_scalar_quantity("s", vals, enabled=True)
        pc.set_color(torch.tensor([0.2, 0.4, 0.6], device="cuda"))

        verts = torch.tensor([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=torch.float32, device="cuda")
        faces = torch.tensor([[0, 1, 2]], dtype=torch.int32, device="cuda")
        sm = ps.register_surface_mesh("cuda_sm", verts, faces)
        self.assertEqual(sm.n_vertices(), 3)
        self.assertEqual(sm.n_faces(), 1)
        ps.show(2)
