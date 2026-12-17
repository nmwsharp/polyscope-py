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
        vbuf.update_data_from_device(v2)
        self.assertEqual(mesh.n_vertices(), 3)
        self.assertTrue(np.allclose(vbuf.get_value(1).as_tuple(), v2[1].cpu().numpy()))

        # Grow past capacity (unregisters, reallocates, re-registers)
        v3 = torch.linspace(-1.0, 1.0, 36, dtype=torch.float32, device="cuda").reshape(12, 3)
        vbuf.update_data_from_device(v3)
        self.assertEqual(mesh.n_vertices(), 12)
        self.assertTrue(np.allclose(vbuf.get_value(11).as_tuple(), v3[11].cpu().numpy()))

        # Empty resize (0 elements)
        vbuf.update_data_from_device(torch.zeros((0, 3), dtype=torch.float32, device="cuda"))
        self.assertEqual(mesh.n_vertices(), 0)

        # Unsigned index buffer accepts int32 device tensors
        f1 = torch.tensor([[0, 1, 2], [1, 2, 3], [0, 2, 3]], dtype=torch.int32, device="cuda")
        fbuf.update_data_from_device(f1)
        self.assertEqual(mesh.n_faces(), 3)
        self.assertEqual(fbuf.get_value(1).as_tuple(), (1, 2, 3))

        # Resizing a fixed-size buffer raises ValueError
        sm = ps.register_surface_mesh(
            "cuda_sm_fixed", np.zeros((4, 3), dtype=np.float32), np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
        )
        with self.assertRaises(ValueError):
            sm.get_buffer("vertexPositions").update_data_from_device(v3)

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

    def test_cuda_simple_triangle_mesh_updates(self):
        assert torch is not None
        verts0 = np.zeros((4, 3), dtype=np.float32)
        faces0 = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
        mesh = ps.register_simple_triangle_mesh("cuda_stm_api", verts0, faces0, edge_width=1.0)
        vsq = mesh.add_scalar_quantity("vs", np.zeros(4, dtype=np.float32), enabled=True)
        fcq = mesh.add_color_quantity("fc", np.zeros((2, 3), dtype=np.float32), defined_on="faces")
        mesh.reserve_mesh_capacity(16, 16)
        vsq.reserve_capacity(16)
        fcq.reserve_capacity(16)
        ps.show(2)

        # Same-size vertex update from GPU
        v1 = torch.arange(12, dtype=torch.float32, device="cuda").reshape(4, 3)
        mesh.update_vertex_positions(v1)
        self.assertTrue(np.allclose(mesh.get_buffer("vertices").get_value(2).as_tuple(), v1[2].cpu().numpy()))

        # Dynamic resize update (GPU verts + GPU faces + GPU quantities)
        v2 = torch.randn(10, 3, dtype=torch.float32, device="cuda")
        f2 = torch.tensor([[0, 1, 2], [1, 2, 3], [2, 3, 4]], dtype=torch.int32, device="cuda")
        mesh.update_mesh(v2, f2)
        vsq.update_data(torch.linspace(0.0, 1.0, 10, dtype=torch.float32, device="cuda"))
        fcq.update_data(torch.rand((3, 3), dtype=torch.float32, device="cuda"))
        self.assertEqual(mesh.n_vertices(), 10)
        self.assertEqual(mesh.n_faces(), 3)
        ps.show(2)

        # Trim capacity after GPU updates (verifies CUDA-GL unregister before glBufferData), then grow again
        mesh.reserve_mesh_capacity(10, 3)
        vsq.reserve_capacity(10)
        fcq.reserve_capacity(3)
        mesh.update_vertex_positions(torch.randn(10, 3, dtype=torch.float32, device="cuda"))
        ps.show(2)

    def test_cuda_point_cloud_updates(self):
        assert torch is not None
        pc = ps.register_point_cloud("cuda_pc_api", np.zeros((4, 3), dtype=np.float32))
        sq = pc.add_scalar_quantity("s", np.zeros(4, dtype=np.float32), enabled=True)
        cq = pc.add_color_quantity("c", np.zeros((4, 3), dtype=np.float32))
        vq = pc.add_vector_quantity("v", np.zeros((4, 3), dtype=np.float32), enabled=True)
        pq = pc.add_parameterization_quantity("uv", np.zeros((4, 2), dtype=np.float32))
        pc.reserve_point_capacity(16)
        sq.reserve_capacity(16)
        cq.reserve_capacity(16)
        vq.reserve_capacity(16)
        pq.reserve_capacity(16)
        ps.show(2)

        # Same-size GPU update
        p1 = torch.arange(12, dtype=torch.float32, device="cuda").reshape(4, 3)
        pc.update_point_positions(p1)
        self.assertTrue(np.allclose(pc.get_buffer("points").get_value(2).as_tuple(), p1[2].cpu().numpy()))
        pc.update_points(p1)

        # Changing count via update_point_positions raises ValueError
        p2 = torch.randn(24, 3, dtype=torch.float32, device="cuda")
        with self.assertRaisesRegex(ValueError, "update_points"):
            pc.update_point_positions(p2)

        # Grow past reserved capacity (GPU points + GPU quantities)
        pc.update_points(p2)
        sq.update_data(torch.linspace(0.0, 1.0, 24, dtype=torch.float32, device="cuda"))
        cq.update_data(torch.rand((24, 3), dtype=torch.float32, device="cuda"))
        vq.update_data(torch.randn((24, 3), dtype=torch.float32, device="cuda"))
        pq.update_data(torch.rand((24, 2), dtype=torch.float32, device="cuda"))
        self.assertEqual(pc.n_points(), 24)
        ps.show(2)

        # Shrink & trim capacity, then update again
        p3 = torch.randn(6, 3, dtype=torch.float32, device="cuda")
        pc.update_points(p3)
        sq.update_data(torch.linspace(0.0, 1.0, 6, dtype=torch.float32, device="cuda"))
        cq.update_data(torch.rand((6, 3), dtype=torch.float32, device="cuda"))
        vq.update_data(torch.randn((6, 3), dtype=torch.float32, device="cuda"))
        pq.update_data(torch.rand((6, 2), dtype=torch.float32, device="cuda"))
        pc.reserve_point_capacity(6)
        sq.reserve_capacity(6)
        cq.reserve_capacity(6)
        vq.reserve_capacity(6)
        pq.reserve_capacity(6)
        pc.update_point_positions(torch.randn(6, 3, dtype=torch.float32, device="cuda"))
        ps.show(2)

    def test_cuda_curve_network_updates(self):
        assert torch is not None
        nodes0 = np.zeros((5, 3), dtype=np.float32)
        edges0 = np.array([[0, 1], [1, 2], [2, 3], [3, 4]], dtype=np.int32)
        cn = ps.register_curve_network("cuda_cn", nodes0, edges0)
        nsq = cn.add_scalar_quantity("ns", np.zeros(5, dtype=np.float32), defined_on="nodes", enabled=True)
        esq = cn.add_scalar_quantity("es", np.zeros(4, dtype=np.float32), defined_on="edges")
        ncq = cn.add_color_quantity("nc", np.zeros((5, 3), dtype=np.float32), defined_on="nodes")
        ecq = cn.add_color_quantity("ec", np.zeros((4, 3), dtype=np.float32), defined_on="edges")
        nvq = cn.add_vector_quantity("nv", np.zeros((5, 3), dtype=np.float32), defined_on="nodes", enabled=True)
        evq = cn.add_vector_quantity("ev", np.zeros((4, 3), dtype=np.float32), defined_on="edges", enabled=True)
        ps.show(2)

        n1 = torch.arange(15, dtype=torch.float32, device="cuda").reshape(5, 3)
        cn.update_node_positions(n1)
        nsq.update_data(torch.linspace(0.0, 1.0, 5, dtype=torch.float32, device="cuda"))
        esq.update_data(torch.linspace(0.0, 1.0, 4, dtype=torch.float32, device="cuda"))
        ncq.update_data(torch.rand((5, 3), dtype=torch.float32, device="cuda"))
        ecq.update_data(torch.rand((4, 3), dtype=torch.float32, device="cuda"))
        nvq.update_data(torch.randn((5, 3), dtype=torch.float32, device="cuda"))
        evq.update_data(torch.randn((4, 3), dtype=torch.float32, device="cuda"))
        ps.show(2)

        # Verify GPU node update and derived edgeCenters buffer
        self.assertTrue(np.allclose(cn.get_buffer("nodePositions").get_value(2).as_tuple(), n1[2].cpu().numpy()))
        expected_mid = 0.5 * (n1[1] + n1[2]).cpu().numpy()
        self.assertTrue(np.allclose(cn.get_buffer("edgeCenters").get_value(1).as_tuple(), expected_mid))

        # Size mismatch raises ValueError directing to update_curve_network
        with self.assertRaisesRegex(ValueError, "update_curve_network"):
            cn.update_node_positions(torch.randn(8, 3, dtype=torch.float32, device="cuda"))

        # Dynamic resize on GPU (nodes + edges + quantities)
        cn.reserve_curve_network_capacity(16, 16)
        n2 = torch.randn(10, 3, dtype=torch.float32, device="cuda")
        e2 = torch.tensor([[i, i + 1] for i in range(9)], dtype=torch.int32, device="cuda")
        cn.update_curve_network(n2, e2)
        nsq.update_data(torch.linspace(0.0, 1.0, 10, dtype=torch.float32, device="cuda"))
        esq.update_data(torch.linspace(0.0, 1.0, 9, dtype=torch.float32, device="cuda"))
        ncq.update_data(torch.rand((10, 3), dtype=torch.float32, device="cuda"))
        ecq.update_data(torch.rand((9, 3), dtype=torch.float32, device="cuda"))
        nvq.update_data(torch.randn((10, 3), dtype=torch.float32, device="cuda"))
        evq.update_data(torch.randn((9, 3), dtype=torch.float32, device="cuda"))
        self.assertEqual(cn.n_nodes(), 10)
        self.assertEqual(cn.n_edges(), 9)
        ps.show(2)

        # Implicit edge presets on GPU (constructed via transform feedback)
        cn.remove_all_quantities()
        cn.update_curve_network(torch.randn(6, 3, dtype=torch.float32, device="cuda"), "loop")
        self.assertEqual(cn.n_edges(), 6)
        self.assertEqual(cn.get_buffer("edgeInds").get_value(5).as_tuple(), (5, 0))
        cn.update_curve_network(torch.randn(6, 3, dtype=torch.float32, device="cuda"), "segments")
        self.assertEqual(cn.n_edges(), 3)
        self.assertEqual(cn.get_buffer("edgeInds").get_value(2).as_tuple(), (4, 5))
        ps.show(2)

    def test_cuda_surface_mesh_updates(self):
        assert torch is not None
        verts0 = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], dtype=np.float32)
        faces0 = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
        sm = ps.register_surface_mesh("cuda_sm_updates", verts0, faces0)
        vsq = sm.add_scalar_quantity("vs", np.zeros(4, dtype=np.float32), enabled=True)
        vcq = sm.add_color_quantity("vc", np.zeros((4, 3), dtype=np.float32))
        pq = sm.add_parameterization_quantity("uv", np.zeros((4, 2), dtype=np.float32))
        tsq = sm.add_scalar_quantity("ts", np.zeros((8, 6), dtype=np.float32), defined_on="texture", param_name="uv")
        tcq = sm.add_color_quantity("tc", np.zeros((8, 6, 3), dtype=np.float32), defined_on="texture", param_name="uv")
        vvq = sm.add_vector_quantity("vv", np.zeros((4, 3), dtype=np.float32), enabled=True)
        bx = np.tile(np.array([1.0, 0.0, 0.0], dtype=np.float32), (2, 1))
        by = np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (2, 1))
        ftq = sm.add_tangent_vector_quantity("ft", np.zeros((2, 2), dtype=np.float32), bx, by, defined_on="faces")
        ps.show(2)

        v1 = torch.tensor([[0, 0, 1], [2, 0, 1], [2, 2, 1], [0, 2, 1]], dtype=torch.float32, device="cuda")
        sm.update_vertex_positions(v1)
        vsq.update_data(torch.linspace(0.0, 1.0, 4, dtype=torch.float32, device="cuda"))
        vcq.update_data(torch.rand((4, 3), dtype=torch.float32, device="cuda"))
        pq.update_data(torch.rand((4, 2), dtype=torch.float32, device="cuda"))
        tsq.update_data(torch.rand((8, 6), dtype=torch.float32, device="cuda"))
        tcq.update_data(torch.rand((8, 6, 3), dtype=torch.float32, device="cuda"))
        vvq.update_data(torch.randn((4, 3), dtype=torch.float32, device="cuda"))
        ftq.update_data(torch.randn((2, 2), dtype=torch.float32, device="cuda"))
        ps.show(2)

        self.assertTrue(np.allclose(sm.get_buffer("vertexPositions").get_value(2).as_tuple(), (2.0, 2.0, 1.0)))
        self.assertTrue(np.allclose(sm.get_buffer("faceCenters").get_value(0).as_tuple(), (4.0 / 3.0, 2.0 / 3.0, 1.0)))
        with self.assertRaises(ValueError):
            sm.update_vertex_positions(torch.randn(5, 3, dtype=torch.float32, device="cuda"))

    def test_cuda_integer_label_updates(self):
        assert torch is not None
        lq = ps.add_integer_label_quantity(
            "cuda_labels",
            np.zeros((4, 3), dtype=np.float32),
            np.arange(4, dtype=np.int32),
            enabled=True,
        )
        lq.reserve_capacity(8)
        ps.show(2)

        p1 = torch.arange(12, dtype=torch.float32, device="cuda").reshape(4, 3)
        v1 = torch.tensor([10, 20, 30, 40], dtype=torch.int32, device="cuda")
        lq.update_positions(p1)
        lq.update_values(v1)
        self.assertTrue(np.allclose(lq.get_buffer("positions").get_value(2).as_tuple(), p1[2].cpu().numpy()))
        self.assertEqual(lq.get_buffer("values").get_value(2), 30)
        with self.assertRaises(ValueError):
            lq.update_positions(torch.randn(6, 3, dtype=torch.float32, device="cuda"))
        with self.assertRaises(ValueError):
            lq.update_values(torch.arange(6, dtype=torch.int32, device="cuda"))

        # Grow past capacity on GPU
        lq.update_data(
            torch.randn(12, 3, dtype=torch.float32, device="cuda"),
            torch.arange(12, dtype=torch.int32, device="cuda"),
        )
        self.assertEqual(lq.n_labels(), 12)
        ps.show(2)

    def test_cuda_volume_mesh_updates(self):
        assert torch is not None
        verts0 = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=np.float32)
        tets0 = np.array([[0, 1, 2, 3]], dtype=np.int32)
        vm = ps.register_volume_mesh("cuda_vm", verts0, tets=tets0)
        vsq = vm.add_scalar_quantity("vs", np.zeros(4, dtype=np.float32), enabled=True)
        csq = vm.add_scalar_quantity("cs", np.zeros(1, dtype=np.float32), defined_on="cells")
        vcq = vm.add_color_quantity("vc", np.zeros((4, 3), dtype=np.float32))
        ccq = vm.add_color_quantity("cc", np.zeros((1, 3), dtype=np.float32), defined_on="cells")
        vvq = vm.add_vector_quantity("vv", np.zeros((4, 3), dtype=np.float32), enabled=True)
        cvq = vm.add_vector_quantity("cv", np.zeros((1, 3), dtype=np.float32), defined_on="cells", enabled=True)
        ps.show(2)

        v1 = torch.tensor([[0, 0, 0], [4, 0, 0], [0, 4, 0], [0, 0, 4]], dtype=torch.float32, device="cuda")
        vm.update_vertex_positions(v1)
        vsq.update_data(torch.linspace(0.0, 1.0, 4, dtype=torch.float32, device="cuda"))
        csq.update_data(torch.tensor([0.5], dtype=torch.float32, device="cuda"))
        vcq.update_data(torch.rand((4, 3), dtype=torch.float32, device="cuda"))
        ccq.update_data(torch.rand((1, 3), dtype=torch.float32, device="cuda"))
        vvq.update_data(torch.randn((4, 3), dtype=torch.float32, device="cuda"))
        cvq.update_data(torch.randn((1, 3), dtype=torch.float32, device="cuda"))
        ps.show(2)

        self.assertTrue(np.allclose(vm.vertex_positions.get_value(1).as_tuple(), (4.0, 0.0, 0.0)))
        self.assertTrue(np.allclose(vm.get_buffer("cellCenters").get_value(0).as_tuple(), (1.0, 1.0, 1.0)))
        with self.assertRaises(ValueError):
            vm.update_vertex_positions(torch.randn(5, 3, dtype=torch.float32, device="cuda"))

    def test_cuda_sparse_volume_grid_updates(self):
        assert torch is not None
        cells0 = np.array([[0, 0, 0], [1, 0, 0]], dtype=np.int32)
        g = ps.register_sparse_volume_grid("cuda_svg", (0.0, 0.0, 0.0), (2.0, 2.0, 2.0), cells0)
        g.reserve_cell_capacity(16)
        cs = g.add_scalar_quantity("cs", np.zeros(2, dtype=np.float32), enabled=True)
        cc = g.add_color_quantity("cc", np.zeros((2, 3), dtype=np.float32))
        nodes0 = g.get_canonical_node_inds()
        ns = g.add_scalar_quantity(
            "ns", np.zeros(len(nodes0), dtype=np.float32), defined_on="nodes", node_indices=nodes0
        )
        ps.show(2)

        # Grow cells + update cell and canonical node quantities on GPU
        cells1 = torch.tensor([[0, 0, 0], [1, 0, 0], [2, 3, 4]], dtype=torch.int32, device="cuda")
        g.update_occupied_cells(cells1)
        cs.update_data(torch.tensor([1.0, 2.0, 3.0], dtype=torch.float32, device="cuda"))
        cc.update_data(torch.rand((3, 3), dtype=torch.float32, device="cuda"))
        n_nodes1 = g.n_nodes()
        ns.update_data(torch.linspace(0.0, 1.0, n_nodes1, dtype=torch.float32, device="cuda"))
        ps.show(2)

        self.assertEqual(g.n_cells(), 3)
        self.assertEqual(g.cell_indices.get_value(2).as_tuple(), (2, 3, 4))
        self.assertTrue(np.allclose(g.cell_positions.get_value(2).as_tuple(), (5.0, 7.0, 9.0)))
        self.assertAlmostEqual(cs.values.get_value(2), 3.0)

    def test_cuda_volume_grid_updates(self):
        assert torch is not None
        node_dim = (4, 5, 6)
        cell_dim = (3, 4, 5)
        g = ps.register_volume_grid("cuda_vg", node_dim, (0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
        q_node = g.add_scalar_quantity(
            "ns", np.ones(node_dim, dtype=np.float32), defined_on="nodes", enabled=True, enable_isosurface_viz=True
        )
        q_cell = g.add_scalar_quantity("cs", np.zeros(cell_dim, dtype=np.float32), defined_on="cells")
        ps.show(2)

        # Direct on-device 3D texture update via update_data_zyx (dimZ, dimY, dimX) + isosurface readback
        node_zyx = torch.ones((6, 5, 4), dtype=torch.float32, device="cuda")
        node_zyx[3, 2, 1] = -3.0
        q_node.update_data_zyx(node_zyx)
        ps.show(2)
        self.assertAlmostEqual(q_node.values.get_value(1 + 4 * 2 + 4 * 5 * 3), -3.0)

        cell_zyx = torch.zeros((5, 4, 3), dtype=torch.float32, device="cuda")
        cell_zyx[3, 2, 1] = 8.5
        q_cell.update_data_zyx(cell_zyx)
        ps.show(2)
        self.assertAlmostEqual(q_cell.values.get_value(1 + 3 * 2 + 3 * 4 * 3), 8.5)

        # Standard (dimX, dimY, dimZ) update_data works via host fallback
        node_xyz = torch.ones(node_dim, dtype=torch.float32, device="cuda")
        node_xyz[1, 2, 3] = -5.0
        q_node.update_data(node_xyz)
        ps.show(2)
        self.assertAlmostEqual(q_node.values.get_value(1 + 4 * 2 + 4 * 5 * 3), -5.0)

        with self.assertRaises(ValueError):
            q_node.update_data_zyx(torch.zeros(node_dim, dtype=torch.float32, device="cuda"))

    def test_cuda_floating_image_and_render_image_updates(self):
        assert torch is not None
        dimX, dimY = 12, 8

        # ScalarImage (1-ch R32F direct) & ColorImage (4-ch RGBA32F direct + 3-ch RGB host fallback)
        sq = ps.add_scalar_image_quantity("cuda_sq", np.zeros((dimY, dimX), dtype=np.float32), enabled=True)
        caq = ps.add_color_alpha_image_quantity("cuda_caq", np.zeros((dimY, dimX, 4), dtype=np.float32), enabled=True)
        cq = ps.add_color_image_quantity("cuda_cq", np.zeros((dimY, dimX, 3), dtype=np.float32))
        ps.show(2)

        s_dev = torch.arange(dimY * dimX, dtype=torch.float32, device="cuda").reshape(dimY, dimX)
        sq.update_data(s_dev)
        self.assertAlmostEqual(sq.values.get_value(2 * dimX + 3), float(2 * dimX + 3))

        rgba_dev = torch.full((dimY, dimX, 4), 0.25, dtype=torch.float32, device="cuda")
        rgba_dev[1, 2] = torch.tensor([0.1, 0.2, 0.3, 0.4], device="cuda")
        rgb_dev = torch.full((dimY, dimX, 3), 0.6, dtype=torch.float32, device="cuda")
        caq.update_data(rgba_dev)
        self.assertTrue(np.allclose(caq.colors.get_value(1 * dimX + 2).as_tuple(), (0.1, 0.2, 0.3, 0.4)))
        with self.assertRaises(ValueError):
            caq.update_data(rgb_dev)
        cq.update_data(rgb_dev)
        self.assertTrue(np.allclose(cq.colors.get_value(0).as_tuple(), (0.6, 0.6, 0.6)))
        with self.assertRaises(ValueError):
            cq.update_data(rgba_dev)

        # RenderImage quantities (1-ch depths/values + 4-ch RGBA direct; 3-ch normals/RGB host fallback)
        d0 = np.ones((dimY, dimX), dtype=np.float32)
        n0 = np.zeros((dimY, dimX, 3), dtype=np.float32)
        c0 = np.zeros((dimY, dimX, 3), dtype=np.float32)
        ca0 = np.zeros((dimY, dimX, 4), dtype=np.float32)
        dq = ps.add_depth_render_image_quantity("cuda_dq", d0, n0)
        crq = ps.add_color_render_image_quantity("cuda_crq", d0, n0, c0)
        srq = ps.add_scalar_render_image_quantity("cuda_srq", d0, n0, d0)
        rcq = ps.add_raw_color_render_image_quantity("cuda_rcq", d0, c0)
        rcaq = ps.add_raw_color_alpha_render_image_quantity("cuda_rcaq", d0, ca0, enabled=True)
        ps.show(2)

        d_dev = torch.full((dimY, dimX), 2.5, dtype=torch.float32, device="cuda")
        n_dev = torch.full((dimY, dimX, 3), 0.5, dtype=torch.float32, device="cuda")
        c_dev = torch.full((dimY, dimX, 3), 0.75, dtype=torch.float32, device="cuda")
        dq.update_buffers(d_dev, n_dev)
        crq.update_buffers(d_dev, n_dev, c_dev)
        srq.update_buffers(d_dev, n_dev, s_dev)
        rcq.update_buffers(d_dev, c_dev)
        rcaq.update_buffers(d_dev, rgba_dev)
        ps.show(2)

        self.assertAlmostEqual(srq.depths.get_value(0), 2.5)
        self.assertAlmostEqual(srq.values.get_value(2 * dimX + 3), float(2 * dimX + 3))
        self.assertTrue(np.allclose(rcaq.colors.get_value(1 * dimX + 2).as_tuple(), (0.1, 0.2, 0.3, 0.4)))

        with self.assertRaises(ValueError):
            sq.update_data(torch.zeros((dimY, dimX), dtype=torch.int32, device="cuda"))
        with self.assertRaises(ValueError):
            rcaq.update_data(torch.zeros((dimY, dimX, 3), dtype=torch.float32, device="cuda"))
