from typing import Any, Literal, overload, cast

import sys
import polyscope_bindings as psb

from polyscope.core import glm3
from polyscope.curve_network import CurveNetwork
from polyscope.device_interop import get_device_array_info, use_device_interop_for
from polyscope.enums import to_enum, from_enum
from polyscope.floating_quantities import IntegerLabelQuantity
from polyscope.managed_buffer import ManagedBuffer
from polyscope.quantity import (
    ScalarQuantity,
    ColorQuantity,
    VectorQuantity,
    ParameterizationQuantity,
    _register_quantity_type,
)
from polyscope.structure import Structure, _register_structure_type
from polyscope.common import (
    as_numpy_array,
    QuantityArgsBase,
    process_quantity_args,
    ScalarQuantityArgs,
    ScalarArgsBase,
    process_scalar_args,
    ColorQuantityArgs,
    ColorArgsBase,
    process_color_args,
    VectorQuantityArgs,
    VectorArgsBase,
    process_vector_args,
    ParameterizationQuantityArgs,
    ParameterizationArgsBase,
    process_texture_map_args,
    process_parameterization_args,
    check_all_args_processed,
    check_is_scalar_image,
    check_is_image3,
    process_integer_label_args,
)

import numpy as np
from numpy.typing import NDArray, ArrayLike
from collections.abc import Sequence

if sys.version_info >= (3, 11):
    from typing import Unpack
else:
    from typing_extensions import Unpack

RaggedList = Sequence[Sequence[int]]


class SurfaceMeshScalarQuantity(ScalarQuantity):
    pass


class SurfaceMeshTextureScalarQuantity(SurfaceMeshScalarQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D texture scalar values from a numpy-like or CUDA-resident array of shape (dimY, dimX)."""
        dimX, dimY, _ = self.values.get_texture_size()
        if use_device_interop_for(values):
            _, arr_shape, _, _ = get_device_array_info(values)
            if arr_shape is not None and arr_shape != (dimY, dimX):
                raise ValueError(f"texture scalar quantity values should have shape {(dimY, dimX)}; got {arr_shape}")
            self.values.update_data_from_device(values)
        else:
            arr = as_numpy_array(values, dtype=np.float32)
            check_is_scalar_image(arr)
            if arr.shape != (dimY, dimX):
                raise ValueError(f"texture scalar quantity values should have shape {(dimY, dimX)}; got {arr.shape}")
            self.bound_instance.update_data(arr.flatten())

    def set_filter_mode(self, val: Literal["linear", "nearest"] | str) -> None:
        self.bound_instance.set_filter_mode(to_enum(psb.FilterMode, val))

    def get_filter_mode(self) -> str:
        return from_enum(self.bound_instance.get_filter_mode())


class SurfaceMeshColorQuantity(ColorQuantity):
    pass


class SurfaceMeshTextureColorQuantity(SurfaceMeshColorQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D texture color values from a numpy-like or CUDA-resident array of shape (dimY, dimX, 3)."""
        # SurfaceTextureColorQuantity stores RGB32F (3-channel) textures, which CUDA-GL image interop does not
        # support directly, so CUDA-resident arrays fall back through as_numpy_array().
        dimX, dimY, _ = self.colors.get_texture_size()
        arr = as_numpy_array(values, dtype=np.float32)
        check_is_image3(arr)
        if arr.shape[:2] != (dimY, dimX):
            raise ValueError(f"texture color quantity values should have shape {(dimY, dimX, 3)}; got {arr.shape}")
        self.bound_instance.update_data(arr.reshape(-1, 3))

    def set_filter_mode(self, val: Literal["linear", "nearest"] | str) -> None:
        self.bound_instance.set_filter_mode(to_enum(psb.FilterMode, val))

    def get_filter_mode(self) -> str:
        return from_enum(self.bound_instance.get_filter_mode())


class SurfaceMeshParameterizationQuantity(ParameterizationQuantity):
    def set_island_labels(self, labels: ArrayLike) -> None:
        labels_arr = as_numpy_array(labels, dtype=np.float32)
        if labels_arr.ndim != 1:
            raise ValueError("'labels' should be an (N_faces,) array")
        self.bound_instance.set_island_labels(labels_arr)

    def create_curve_network_from_seams(self, structure_name: str = "") -> CurveNetwork:
        return CurveNetwork(instance=self.bound_instance.create_curve_network_from_seams(structure_name))


class SurfaceMeshVectorQuantity(VectorQuantity):
    pass


class SurfaceMeshTangentVectorQuantity(SurfaceMeshVectorQuantity):
    @property
    def tangent_basis_x(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.tangent_basis_x)

    @property
    def tangent_basis_y(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.tangent_basis_y)

    def update_tangent_basis(self, basis_x: ArrayLike, basis_y: ArrayLike) -> None:
        """Update tangent basis directions from numpy-like or CUDA-resident (N, 3) arrays."""
        x_dev = use_device_interop_for(basis_x)
        y_dev = use_device_interop_for(basis_y)
        if x_dev and y_dev:
            self.tangent_basis_x.update_data_from_device(basis_x)
            self.tangent_basis_y.update_data_from_device(basis_y)
            return

        arr_x = as_numpy_array(basis_x, dtype=np.float32)
        arr_y = as_numpy_array(basis_y, dtype=np.float32)
        if arr_x.ndim != 2 or arr_x.shape[1] != 3:
            raise ValueError("'basis_x' should have shape (N, 3); got " + str(arr_x.shape))
        if arr_y.ndim != 2 or arr_y.shape[1] != 3:
            raise ValueError("'basis_y' should have shape (N, 3); got " + str(arr_y.shape))
        self.bound_instance.update_tangent_basis(arr_x, arr_y)


class SurfaceMeshOneFormVectorQuantity(SurfaceMeshVectorQuantity):
    def update_data(self, values: ArrayLike, orientations: ArrayLike | None = None) -> None:
        """Update 1-form edge values (and optionally edge orientations)."""
        values_arr = as_numpy_array(values, dtype=np.float32)
        if values_arr.ndim != 1:
            raise ValueError("'values' should be a 1D array of length n_edges; got shape " + str(values_arr.shape))
        if orientations is None:
            self.bound_instance.update_data(values_arr)
        else:
            orientations_arr = as_numpy_array(orientations, dtype=bool)
            if orientations_arr.ndim != 1:
                raise ValueError(
                    "'orientations' should be a 1D boolean array of length n_edges; got shape "
                    + str(orientations_arr.shape)
                )
            self.bound_instance.update_data(values_arr, orientations_arr)


_register_quantity_type(psb.SurfaceVertexScalarQuantity, SurfaceMeshScalarQuantity)
_register_quantity_type(psb.SurfaceFaceScalarQuantity, SurfaceMeshScalarQuantity)
_register_quantity_type(psb.SurfaceEdgeScalarQuantity, SurfaceMeshScalarQuantity)
_register_quantity_type(psb.SurfaceHalfedgeScalarQuantity, SurfaceMeshScalarQuantity)
_register_quantity_type(psb.SurfaceCornerScalarQuantity, SurfaceMeshScalarQuantity)
_register_quantity_type(psb.SurfaceTextureScalarQuantity, SurfaceMeshTextureScalarQuantity)
_register_quantity_type(psb.SurfaceVertexColorQuantity, SurfaceMeshColorQuantity)
_register_quantity_type(psb.SurfaceFaceColorQuantity, SurfaceMeshColorQuantity)
_register_quantity_type(psb.SurfaceTextureColorQuantity, SurfaceMeshTextureColorQuantity)
_register_quantity_type(psb.SurfaceCornerParameterizationQuantity, SurfaceMeshParameterizationQuantity)
_register_quantity_type(psb.SurfaceVertexParameterizationQuantity, SurfaceMeshParameterizationQuantity)
_register_quantity_type(psb.SurfaceVertexVectorQuantity, SurfaceMeshVectorQuantity)
_register_quantity_type(psb.SurfaceFaceVectorQuantity, SurfaceMeshVectorQuantity)
_register_quantity_type(psb.SurfaceVertexTangentVectorQuantity, SurfaceMeshTangentVectorQuantity)
_register_quantity_type(psb.SurfaceFaceTangentVectorQuantity, SurfaceMeshTangentVectorQuantity)
_register_quantity_type(psb.SurfaceOneFormTangentVectorQuantity, SurfaceMeshOneFormVectorQuantity)


class SurfaceMesh(Structure):
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope
    bound_instance: psb.SurfaceMesh

    @overload
    def __init__(self, name: str, vertices: ArrayLike, faces: ArrayLike) -> None: ...

    @overload
    def __init__(self, *, instance: psb.SurfaceMesh) -> None: ...

    # End users should not call this constrctor, use register_surface_mesh instead
    def __init__(
        self,
        name: str | None = None,
        vertices: ArrayLike | None = None,
        faces: ArrayLike | RaggedList | None = None,
        instance: psb.SurfaceMesh | None = None,
    ) -> None:
        super().__init__()

        if instance is not None:
            # Wrap an existing instance
            self.bound_instance = instance

        else:
            # Create a new instance
            assert name is not None
            assert vertices is not None
            assert faces is not None

            vertices_arr = as_numpy_array(vertices)
            self.check_shape(vertices_arr)

            # Check if the faces list is a rectangular array or
            # a ragged array
            try:
                faces_arr = as_numpy_array(faces, dtype=np.int32)
                is_rectangular_arr = True
            except ValueError:
                # ValueError raised here by asarray() if ragged
                faces_ragged = cast(Sequence[Sequence[int]], faces)
                is_rectangular_arr = False

            if is_rectangular_arr:
                if len(faces_arr.shape) != 2:
                    raise ValueError(
                        "surface mesh face array should have shape (F,D) for some D; shape is " + str(faces_arr.shape)
                    )

                if vertices_arr.shape[1] == 3:
                    self.bound_instance = psb.register_surface_mesh(name, vertices_arr, faces_arr)
                elif vertices_arr.shape[1] == 2:
                    self.bound_instance = psb.register_surface_mesh2D(name, vertices_arr, faces_arr)

            else:
                # Faces is something else, try to iterate through it to build a list of lists
                faces_copy = []
                for f in faces_ragged:
                    f_copy = [v for v in f]
                    faces_copy.append(f_copy)

                if vertices_arr.shape[1] == 3:
                    self.bound_instance = psb.register_surface_mesh_list(name, vertices_arr, faces_ragged)
                elif vertices_arr.shape[1] == 2:
                    self.bound_instance = psb.register_surface_mesh_list2D(name, vertices_arr, faces_ragged)

    def check_shape(self, points: NDArray) -> None:
        # Helper to validate arrays
        if (len(points.shape) != 2) or (points.shape[1] not in (2, 3)):
            raise ValueError(
                "surface mesh vertex positions should have shape (N,3) or (N,2); shape is " + str(points.shape)
            )

    def n_vertices(self) -> int:
        return self.bound_instance.n_vertices()

    def n_faces(self) -> int:
        return self.bound_instance.n_faces()

    def n_edges(self) -> int:
        return self.bound_instance.n_edges()

    def n_halfedges(self) -> int:
        return self.bound_instance.n_halfedges()

    def n_corners(self) -> int:
        return self.bound_instance.n_corners()

    @property
    def vertex_positions(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.vertex_positions)

    # Update
    def update_vertex_positions(self, vertices: ArrayLike) -> None:
        """Update vertex positions from a numpy-like or CUDA-resident array. Vertex count must stay the same."""
        if use_device_interop_for(vertices):
            _, arr_shape, _, _ = get_device_array_info(vertices)
            if arr_shape is None or len(arr_shape) != 2 or arr_shape[1] != 2:
                self.vertex_positions.update_data_from_device(vertices, require_same_size=True)
                return

        vertices_arr = as_numpy_array(vertices, dtype=np.float32)
        self.check_shape(vertices_arr)

        if vertices_arr.shape[1] == 3:
            self.bound_instance.update_vertex_positions(vertices_arr)
        elif vertices_arr.shape[1] == 2:
            self.bound_instance.update_vertex_positions2D(vertices_arr)
        else:
            raise ValueError("bad vertex shape")

    # Custom transparency quantity
    def set_transparency_quantity(self, quantity_name: str) -> None:
        self.bound_instance.set_transparency_quantity(quantity_name)

    def clear_transparency_quantity(self) -> None:
        self.bound_instance.clear_transparency_quantity()

    # Picking
    def append_pick_data(self, pick_result: Any) -> None:
        struct_result = self.bound_instance.interpret_pick_result(pick_result.raw_result)
        pick_result.structure_data["element_type"] = from_enum(struct_result.element_type)
        pick_result.structure_data["index"] = struct_result.index
        bary_coords = np.array(struct_result.bary_coords.as_tuple())
        if not (bary_coords == np.array((-1, -1, -1))).all():
            pick_result.structure_data["bary_coords"] = bary_coords

    ## Options

    # Color
    def set_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_color(glm3(val))

    def get_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_color().as_tuple()

    # Edge Color
    def set_edge_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_edge_color(glm3(val))

    def get_edge_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_edge_color().as_tuple()

    # Edge width
    def set_edge_width(self, val: float) -> None:
        self.bound_instance.set_edge_width(val)

    def get_edge_width(self) -> float:
        return self.bound_instance.get_edge_width()

    # Smooth shade
    def set_smooth_shade(self, val: bool) -> None:
        self.bound_instance.set_smooth_shade(val)

    def get_smooth_shade(self) -> bool:
        return self.bound_instance.get_smooth_shade()

    # Shade style
    def set_shade_style(self, val: Literal["smooth", "flat"] | str) -> None:
        self.bound_instance.set_shade_style(to_enum(psb.MeshShadeStyle, val))

    def get_shade_style(self) -> str:
        return from_enum(self.bound_instance.get_shade_style())

    # Selection Mode
    def set_selection_mode(self, val: Literal["auto", "vertices_only", "faces_only"] | str) -> None:
        self.bound_instance.set_selection_mode(to_enum(psb.MeshSelectionMode, val))

    def get_selection_mode(self) -> str:
        return from_enum(self.bound_instance.get_selection_mode())

    # Material
    def set_material(self, mat: str) -> None:
        self.bound_instance.set_material(mat)

    def get_material(self) -> str:
        return self.bound_instance.get_material()

    # Back face policy
    def set_back_face_policy(self, val: Literal["identical", "different", "custom", "cull"] | str) -> None:
        self.bound_instance.set_back_face_policy(to_enum(psb.BackFacePolicy, val))

    def get_back_face_policy(self) -> str:
        return from_enum(self.bound_instance.get_back_face_policy())

    # Back face color
    def set_back_face_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_back_face_color(glm3(val))

    def get_back_face_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_back_face_color().as_tuple()

    def mark_edges_as_used(self) -> None:
        self.bound_instance.mark_edges_as_used()

    def mark_halfedges_as_used(self) -> None:
        self.bound_instance.mark_halfedges_as_used()

    def mark_corners_as_used(self) -> None:
        self.bound_instance.mark_corners_as_used()

    ## Index labels

    def add_vertex_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every vertex with its index, as an integer label quantity attached to this mesh."""
        q = IntegerLabelQuantity(self.bound_instance.add_vertex_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    def add_face_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every face with its index, at the face centers, as an integer label quantity attached to this mesh."""
        q = IntegerLabelQuantity(self.bound_instance.add_face_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    ## Permutations and bases

    def set_edge_permutation(self, perm: ArrayLike, expected_size: int | None = None) -> None:
        perm_arr = as_numpy_array(perm)
        if len(perm_arr.shape) != 1 or perm_arr.shape[0] != self.n_edges():
            raise ValueError("'perm' should be an array with one entry per edge")
        if expected_size is None:
            expected_size = 0
        self.bound_instance.set_edge_permutation(perm_arr, expected_size)

    def set_corner_permutation(self, perm: ArrayLike, expected_size: int | None = None) -> None:
        perm_arr = as_numpy_array(perm)
        if len(perm_arr.shape) != 1 or perm_arr.shape[0] != self.n_corners():
            raise ValueError("'perm' should be an array with one entry per corner")
        if expected_size is None:
            expected_size = 0
        self.bound_instance.set_corner_permutation(perm_arr, expected_size)

    def set_halfedge_permutation(self, perm: ArrayLike, expected_size: int | None = None) -> None:
        perm_arr = as_numpy_array(perm)
        if len(perm_arr.shape) != 1 or perm_arr.shape[0] != self.n_halfedges():
            raise ValueError("'perm' should be an array with one entry per halfedge")
        if expected_size is None:
            expected_size = 0
        self.bound_instance.set_halfedge_permutation(perm_arr, expected_size)

    def set_all_permutations(
        self,
        vertex_perm: ArrayLike | None = None,
        vertex_perm_size: int | None = None,  # now ignored
        face_perm: ArrayLike | None = None,
        face_perm_size: int | None = None,  # now ignored
        edge_perm: ArrayLike | None = None,
        edge_perm_size: int | None = None,
        corner_perm: ArrayLike | None = None,
        corner_perm_size: int | None = None,
        halfedge_perm: ArrayLike | None = None,
        halfedge_perm_size: int | None = None,
    ) -> None:
        if edge_perm is not None:
            self.set_edge_permutation(edge_perm, edge_perm_size)
        if corner_perm is not None:
            self.set_corner_permutation(corner_perm, corner_perm_size)
        if halfedge_perm is not None:
            self.set_halfedge_permutation(halfedge_perm, halfedge_perm_size)

    ## Quantities

    # Scalar
    @overload
    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["texture"],
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        param_name: str | None = None,
        image_origin: Literal["lower_left", "upper_left"] | str = "upper_left",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> SurfaceMeshTextureScalarQuantity: ...

    @overload
    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "faces", "edges", "halfedges", "corners"] | str = "vertices",
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        param_name: str | None = None,
        image_origin: Literal["lower_left", "upper_left"] | str = "upper_left",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> SurfaceMeshScalarQuantity: ...

    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "faces", "edges", "halfedges", "corners", "texture"] | str = "vertices",
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        param_name: str | None = None,
        image_origin: Literal["lower_left", "upper_left"] | str = "upper_left",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> SurfaceMeshScalarQuantity:
        values_arr = as_numpy_array(values)
        if defined_on != "texture" and len(values_arr.shape) != 1:
            raise ValueError("'values' should be a length-N array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
            q: SurfaceMeshScalarQuantity = SurfaceMeshScalarQuantity(raw_q, self)

        elif defined_on == "faces":
            if values_arr.shape[0] != self.n_faces():
                raise ValueError("'values' should be a length n_faces array")
            raw_q = self.bound_instance.add_face_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
            q = SurfaceMeshScalarQuantity(raw_q, self)

        elif defined_on == "edges":
            if values_arr.shape[0] != self.n_edges():
                raise ValueError("'values' should be a length n_edges array")
            raw_q = self.bound_instance.add_edge_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
            q = SurfaceMeshScalarQuantity(raw_q, self)

        elif defined_on == "halfedges":
            if values_arr.shape[0] != self.n_halfedges():
                raise ValueError("'values' should be a length n_halfedges array")
            raw_q = self.bound_instance.add_halfedge_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
            q = SurfaceMeshScalarQuantity(raw_q, self)

        elif defined_on == "corners":
            if values_arr.shape[0] != self.n_corners():
                raise ValueError("'values' should be a length n_corners array")
            raw_q = self.bound_instance.add_corner_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
            q = SurfaceMeshScalarQuantity(raw_q, self)

        elif defined_on == "texture":
            check_is_scalar_image(values_arr)
            dimY = values_arr.shape[0]
            dimX = values_arr.shape[1]
            if not isinstance(param_name, str):
                raise ValueError(
                    "when adding a quantity defined in a texture, you must pass 'param_name' as a string giving the name of a parameterization quantity on this structure, which provides the UV coords"
                )
            raw_q = self.bound_instance.add_texture_scalar_quantity(
                name,
                param_name,
                dimX,
                dimY,
                values_arr.flatten(),
                to_enum(psb.ImageOrigin, image_origin),
                to_enum(psb.DataType, datatype),
            )
            q = SurfaceMeshTextureScalarQuantity(raw_q, self)

        else:
            raise ValueError(
                "bad `defined_on` value {}, should be one of ['vertices', 'faces', 'edges', 'halfedges', 'corners', 'texture']".format(
                    defined_on
                )
            )

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, scalar_args))
        process_scalar_args(self, q, cast(ScalarArgsBase, scalar_args))
        process_texture_map_args(self, q, scalar_args)
        check_all_args_processed(self, q, scalar_args)
        return q

    # Color
    @overload
    def add_color_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["texture"],
        param_name: str | None = None,
        image_origin: Literal["lower_left", "upper_left"] | str = "upper_left",
        **color_args: Unpack[ColorQuantityArgs],
    ) -> SurfaceMeshTextureColorQuantity: ...

    @overload
    def add_color_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "faces"] | str = "vertices",
        param_name: str | None = None,
        image_origin: Literal["lower_left", "upper_left"] | str = "upper_left",
        **color_args: Unpack[ColorQuantityArgs],
    ) -> SurfaceMeshColorQuantity: ...

    def add_color_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "faces", "texture"] | str = "vertices",
        param_name: str | None = None,
        image_origin: Literal["lower_left", "upper_left"] | str = "upper_left",
        **color_args: Unpack[ColorQuantityArgs],
    ) -> SurfaceMeshColorQuantity:
        values_arr = as_numpy_array(values)
        if defined_on != "texture" and (len(values_arr.shape) != 2 or values_arr.shape[1] != 3):
            raise ValueError("'values' should be an Nx3 array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_color_quantity(name, values_arr)
            q: SurfaceMeshColorQuantity = SurfaceMeshColorQuantity(raw_q, self)
        elif defined_on == "faces":
            if values_arr.shape[0] != self.n_faces():
                raise ValueError("'values' should be a length n_faces array")
            raw_q = self.bound_instance.add_face_color_quantity(name, values_arr)
            q = SurfaceMeshColorQuantity(raw_q, self)
        elif defined_on == "texture":
            check_is_image3(values_arr)
            dimY = values_arr.shape[0]
            dimX = values_arr.shape[1]
            if not isinstance(param_name, str):
                raise ValueError(
                    "when adding a quantity defined in a texture, you must pass 'param_name' as a string giving the name of a parameterization quantity on this structure, which provides the UV coords"
                )
            raw_q = self.bound_instance.add_texture_color_quantity(
                name,
                param_name,
                dimX,
                dimY,
                values_arr.reshape(-1, 3),
                to_enum(psb.ImageOrigin, image_origin),
            )
            q = SurfaceMeshTextureColorQuantity(raw_q, self)
        else:
            raise ValueError(
                "bad `defined_on` value {}, should be one of ['vertices', 'faces', 'texture']".format(defined_on)
            )

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, color_args))
        process_color_args(self, q, cast(ColorArgsBase, color_args))
        process_texture_map_args(self, q, color_args)
        check_all_args_processed(self, q, color_args)
        return q

    # Distance
    # [deprecated], this is just a special set of options for a scalar quantity now
    def add_distance_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices"] | str = "vertices",
        enabled: bool | None = None,
        signed: bool = False,
        vminmax: Any = None,
        stripe_size: float | None = None,
        stripe_size_relative: bool = True,
        cmap: Any = None,
    ) -> SurfaceMeshScalarQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 1:
            raise ValueError("'values' should be a length-N array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")

            if signed:
                raw_q = self.bound_instance.add_vertex_signed_distance_quantity(name, values_arr)
            else:
                raw_q = self.bound_instance.add_vertex_distance_quantity(name, values_arr)
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices']".format(defined_on))

        q = SurfaceMeshScalarQuantity(raw_q, self)

        # Support optional params
        if enabled is not None:
            q.set_enabled(enabled)
        if stripe_size is not None:
            q.set_isoline_width(stripe_size, stripe_size_relative)
        if vminmax is not None:
            q.set_map_range(vminmax)
        if cmap is not None:
            q.set_color_map(cmap)
        return q

    # Parameterization
    def add_parameterization_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "corners"] | str = "vertices",
        coords_type: Literal["unit", "world"] | str = "unit",
        **parameterization_args: Unpack[ParameterizationQuantityArgs],
    ) -> SurfaceMeshParameterizationQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 2 or values_arr.shape[1] != 2:
            raise ValueError("'values' should be an (Nx2) array")

        # parse the coords type in to an enum
        coords_type_enum = to_enum(psb.ParamCoordsType, coords_type)

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_parameterization_quantity(name, values_arr, coords_type_enum)
        elif defined_on == "corners":
            if values_arr.shape[0] != self.n_corners():
                raise ValueError("'values' should be a length n_faces array")
            raw_q = self.bound_instance.add_corner_parameterization_quantity(name, values_arr, coords_type_enum)
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'corners']".format(defined_on))

        q = SurfaceMeshParameterizationQuantity(raw_q, self)

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, parameterization_args))
        process_parameterization_args(self, q, cast(ParameterizationArgsBase, parameterization_args))
        check_all_args_processed(self, q, parameterization_args)
        return q

    # Vector
    def add_vector_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "faces"] | str = "vertices",
        vectortype: Literal["standard", "ambient"] | str = "standard",
        **vector_args: Unpack[VectorQuantityArgs],
    ) -> SurfaceMeshVectorQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 2 or values_arr.shape[1] not in [2, 3]:
            raise ValueError("'values' should be an Nx3 array (or Nx2 for 2D)")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")

            if values_arr.shape[1] == 2:
                raw_q = self.bound_instance.add_vertex_vector_quantity2D(
                    name, values_arr, to_enum(psb.VectorType, vectortype)
                )
            elif values_arr.shape[1] == 3:
                raw_q = self.bound_instance.add_vertex_vector_quantity(
                    name, values_arr, to_enum(psb.VectorType, vectortype)
                )
            else:
                raise ValueError("'values' should be an Nx3 array (or Nx2 for 2D)")

        elif defined_on == "faces":
            if values_arr.shape[0] != self.n_faces():
                raise ValueError("'values' should be a length n_faces array")

            if values_arr.shape[1] == 2:
                raw_q = self.bound_instance.add_face_vector_quantity2D(
                    name, values_arr, to_enum(psb.VectorType, vectortype)
                )
            elif values_arr.shape[1] == 3:
                raw_q = self.bound_instance.add_face_vector_quantity(
                    name, values_arr, to_enum(psb.VectorType, vectortype)
                )
            else:
                raise ValueError("'values' should be an Nx3 array (or Nx2 for 2D)")

        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'faces']".format(defined_on))

        q = SurfaceMeshVectorQuantity(raw_q, self)

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, vector_args))
        process_vector_args(self, q, cast(VectorArgsBase, vector_args))
        check_all_args_processed(self, q, vector_args)
        return q

    def add_tangent_vector_quantity(
        self,
        name: str,
        values: ArrayLike,
        basisX: ArrayLike,
        basisY: ArrayLike,
        n_sym: int = 1,
        defined_on: Literal["vertices", "faces"] | str = "vertices",
        vectortype: Literal["standard", "ambient"] | str = "standard",
        **vector_args: Unpack[VectorQuantityArgs],
    ) -> SurfaceMeshTangentVectorQuantity:
        values_arr = as_numpy_array(values)
        basisX_arr = as_numpy_array(basisX)
        basisY_arr = as_numpy_array(basisY)
        if len(values_arr.shape) != 2 or values_arr.shape[1] != 2:
            raise ValueError("'values' should be an Nx2 array")
        if len(basisX_arr.shape) != 2 or basisX_arr.shape[1] != 3:
            raise ValueError("'basisX' should be an Nx3 array")
        if len(basisY_arr.shape) != 2 or basisY_arr.shape[1] != 3:
            raise ValueError("'basisY' should be an Nx3 array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            if basisX_arr.shape[0] != self.n_vertices():
                raise ValueError("'basisX' should be a length n_vertices array")
            if basisY_arr.shape[0] != self.n_vertices():
                raise ValueError("'basisY' should be a length n_vertices array")

            raw_q = self.bound_instance.add_vertex_tangent_vector_quantity(
                name, values_arr, basisX_arr, basisY_arr, n_sym, to_enum(psb.VectorType, vectortype)
            )

        elif defined_on == "faces":
            if values_arr.shape[0] != self.n_faces():
                raise ValueError("'values' should be a length n_faces array")
            if basisX_arr.shape[0] != self.n_faces():
                raise ValueError("'basisX' should be a length n_faces array")
            if basisY_arr.shape[0] != self.n_faces():
                raise ValueError("'basisY' should be a length n_faces array")

            raw_q = self.bound_instance.add_face_tangent_vector_quantity(
                name, values_arr, basisX_arr, basisY_arr, n_sym, to_enum(psb.VectorType, vectortype)
            )

        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'faces']".format(defined_on))

        q = SurfaceMeshTangentVectorQuantity(raw_q, self)

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, vector_args))
        process_vector_args(self, q, cast(VectorArgsBase, vector_args))
        check_all_args_processed(self, q, vector_args)
        return q

    def add_one_form_vector_quantity(
        self, name: str, values: ArrayLike, orientations: ArrayLike, **vector_args: Any
    ) -> SurfaceMeshOneFormVectorQuantity:
        values_arr = as_numpy_array(values)
        orientations_arr = as_numpy_array(orientations)
        if len(values_arr.shape) != 1 or values_arr.shape[0] != self.n_edges():
            raise ValueError("'values' should be length n_edges array")
        if len(orientations_arr.shape) != 1 or orientations_arr.shape[0] != self.n_edges():
            raise ValueError("'orientations' should be length n_edges array")

        q = SurfaceMeshOneFormVectorQuantity(
            self.bound_instance.add_one_form_tangent_vector_quantity(name, values_arr, orientations_arr), self
        )

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, vector_args))
        process_vector_args(self, q, cast(VectorArgsBase, vector_args))
        check_all_args_processed(self, q, vector_args)
        return q


def register_surface_mesh(
    name: str,
    vertices: ArrayLike,
    faces: ArrayLike,
    enabled: bool | None = None,
    color: ArrayLike | None = None,
    edge_color: ArrayLike | None = None,
    smooth_shade: bool | None = None,
    shade_style: Literal["smooth", "flat"] | str | None = None,
    edge_width: float | None = None,
    material: str | None = None,
    back_face_policy: Literal["identical", "different", "custom", "cull"] | str | None = None,
    back_face_color: ArrayLike | None = None,
    transparency: float | None = None,
) -> SurfaceMesh:
    """Register a new surface mesh"""

    if not psb.is_initialized():
        raise RuntimeError("Polyscope has not been initialized")

    p = SurfaceMesh(name, vertices, faces)

    # == Apply options
    if enabled is not None:
        p.set_enabled(enabled)
    if color is not None:
        p.set_color(color)
    if edge_color is not None:
        p.set_edge_color(edge_color)
    if edge_width is not None:
        p.set_edge_width(edge_width)
    if smooth_shade is not None:
        p.set_smooth_shade(smooth_shade)
    if shade_style is not None:
        p.set_shade_style(shade_style)
    if material is not None:
        p.set_material(material)
    if back_face_policy is not None:
        p.set_back_face_policy(back_face_policy)
    if back_face_color is not None:
        p.set_back_face_color(back_face_color)
    if transparency is not None:
        p.set_transparency(transparency)

    return p


def remove_surface_mesh(name: str, error_if_absent: bool = True) -> None:
    """Remove a surface mesh by name"""
    psb.remove_surface_mesh(name, error_if_absent)


def get_surface_mesh(name: str) -> SurfaceMesh:
    """Get surface mesh by name"""
    if not has_surface_mesh(name):
        raise ValueError("no surface mesh with name " + str(name))

    raw = psb.get_surface_mesh(name)

    # Wrap the instance
    return SurfaceMesh(instance=raw)


def has_surface_mesh(name: str) -> bool:
    """Check if a surface mesh exists by name"""
    return psb.has_surface_mesh(name)


_register_structure_type(psb.SurfaceMesh, "Surface Mesh", lambda inst: SurfaceMesh(instance=inst))
