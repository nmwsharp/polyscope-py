from typing import Any, Literal, cast

import sys
import polyscope_bindings as psb

from polyscope.core import glm3
from polyscope.device_interop import use_device_interop_for
from polyscope.enums import to_enum, from_enum
from polyscope.floating_quantities import IntegerLabelQuantity
from polyscope.managed_buffer import ManagedBuffer
from polyscope.quantity import ScalarQuantity, ColorQuantity, _register_quantity_type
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
    check_all_args_processed,
    process_integer_label_args,
)

import numpy as np
from numpy.typing import ArrayLike

if sys.version_info >= (3, 11):
    from typing import Unpack
else:
    from typing_extensions import Unpack


class SimpleTriangleMeshScalarQuantity(ScalarQuantity):
    pass


class SimpleTriangleMeshColorQuantity(ColorQuantity):
    pass


_register_quantity_type(psb.SimpleTriangleMeshVertexScalarQuantity, SimpleTriangleMeshScalarQuantity)
_register_quantity_type(psb.SimpleTriangleMeshFaceScalarQuantity, SimpleTriangleMeshScalarQuantity)
_register_quantity_type(psb.SimpleTriangleMeshVertexColorQuantity, SimpleTriangleMeshColorQuantity)
_register_quantity_type(psb.SimpleTriangleMeshFaceColorQuantity, SimpleTriangleMeshColorQuantity)


class SimpleTriangleMesh(Structure):
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope
    bound_instance: psb.SimpleTriangleMesh

    def __init__(
        self,
        name: str | None = None,
        vertices: ArrayLike | None = None,
        faces: ArrayLike | None = None,
        instance: psb.SimpleTriangleMesh | None = None,
    ) -> None:
        super().__init__()

        if instance is not None:
            self.bound_instance = instance
        else:
            assert name is not None
            assert vertices is not None
            assert faces is not None

            vertices_arr = as_numpy_array(vertices, dtype=np.float32)
            faces_arr = as_numpy_array(faces, dtype=np.int32)

            if vertices_arr.ndim != 2 or vertices_arr.shape[1] != 3:
                raise ValueError(
                    "simple triangle mesh vertices should have shape (N, 3); got " + str(vertices_arr.shape)
                )
            if faces_arr.ndim != 2 or faces_arr.shape[1] != 3:
                raise ValueError("simple triangle mesh faces should have shape (F, 3); got " + str(faces_arr.shape))

            self.bound_instance = psb.register_simple_triangle_mesh(name, vertices_arr, faces_arr)

    def n_vertices(self) -> int:
        return self.bound_instance.n_vertices()

    def n_faces(self) -> int:
        return self.bound_instance.n_faces()

    @property
    def vertices(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.vertices)

    @property
    def faces(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.faces)

    def update_vertex_positions(self, vertices: ArrayLike) -> None:
        """Update vertex positions from a numpy-like or CUDA-resident array. Vertex count must stay the same."""
        if use_device_interop_for(vertices):
            self.vertices.update_data_from_device(vertices, require_same_size=True)
        else:
            vertices_arr = as_numpy_array(vertices, dtype=np.float32)
            if vertices_arr.ndim != 2 or vertices_arr.shape[1] != 3:
                raise ValueError(
                    "simple triangle mesh vertices should have shape (N, 3); got " + str(vertices_arr.shape)
                )
            self.bound_instance.update_vertex_positions(vertices_arr)

    def update_mesh(self, vertices: ArrayLike, faces: ArrayLike) -> None:
        """Update vertices and faces from numpy-like or CUDA-resident arrays; counts may change."""
        if use_device_interop_for(vertices) or use_device_interop_for(faces):
            self.vertices.update_data(vertices)
            self.faces.update_data(faces)
        else:
            vertices_arr = as_numpy_array(vertices, dtype=np.float32)
            faces_arr = as_numpy_array(faces, dtype=np.int32)
            if vertices_arr.ndim != 2 or vertices_arr.shape[1] != 3:
                raise ValueError(
                    "simple triangle mesh vertices should have shape (N, 3); got " + str(vertices_arr.shape)
                )
            if faces_arr.ndim != 2 or faces_arr.shape[1] != 3:
                raise ValueError("simple triangle mesh faces should have shape (F, 3); got " + str(faces_arr.shape))
            self.bound_instance.update_mesh(vertices_arr, faces_arr)

    def reserve_mesh_capacity(self, n_verts: int, n_faces: int) -> None:
        """
        Reserve capacity so that future calls to update_mesh() do not reallocate. This does not 
        change the current mesh size, and is optional (otherwise amortized doubling will be used).
        """
        self.bound_instance.reserve_mesh_capacity(n_verts, n_faces)

    # Picking
    def append_pick_data(self, pick_result: Any) -> None:
        struct_result = self.bound_instance.interpret_pick_result(pick_result.raw_result)
        pick_result.structure_data["element_type"] = from_enum(struct_result.element_type)
        pick_result.structure_data["index"] = struct_result.index

    ## Options

    def set_color(self, val: ArrayLike) -> "SimpleTriangleMesh":
        self.bound_instance.set_color(glm3(val))
        return self

    def get_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_color().as_tuple()

    def set_edge_color(self, val: ArrayLike) -> "SimpleTriangleMesh":
        self.bound_instance.set_edge_color(glm3(val))
        return self

    def get_edge_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_edge_color().as_tuple()

    def set_edge_width(self, val: float) -> "SimpleTriangleMesh":
        self.bound_instance.set_edge_width(val)
        return self

    def get_edge_width(self) -> float:
        return self.bound_instance.get_edge_width()

    def set_back_face_policy(self, val: str) -> "SimpleTriangleMesh":
        self.bound_instance.set_back_face_policy(to_enum(psb.BackFacePolicy, val))
        return self

    def get_back_face_policy(self) -> str:
        return from_enum(self.bound_instance.get_back_face_policy())

    def set_back_face_color(self, val: ArrayLike) -> "SimpleTriangleMesh":
        self.bound_instance.set_back_face_color(glm3(val))
        return self

    def get_back_face_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_back_face_color().as_tuple()

    def set_material(self, mat: str) -> "SimpleTriangleMesh":
        self.bound_instance.set_material(mat)
        return self

    def get_material(self) -> str:
        return self.bound_instance.get_material()

    def set_selection_mode(self, val: str) -> "SimpleTriangleMesh":
        self.bound_instance.set_selection_mode(to_enum(psb.MeshSelectionMode, val))
        return self

    def get_selection_mode(self) -> str:
        return from_enum(self.bound_instance.get_selection_mode())

    ## Index labels

    def add_vertex_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every vertex with its index, as an integer label quantity attached to this mesh."""
        q = IntegerLabelQuantity(self.bound_instance.add_vertex_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    ## Quantities

    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "faces"] | str = "vertices",
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> SimpleTriangleMeshScalarQuantity:
        values_arr = as_numpy_array(values, dtype=np.float32)
        if len(values_arr.shape) != 1:
            raise ValueError("'values' should be a length-N array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
        elif defined_on == "faces":
            if values_arr.shape[0] != self.n_faces():
                raise ValueError("'values' should be a length n_faces array")
            raw_q = self.bound_instance.add_face_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'faces']".format(defined_on))

        q = SimpleTriangleMeshScalarQuantity(raw_q, self)
        process_quantity_args(self, q, cast(QuantityArgsBase, scalar_args))
        process_scalar_args(self, q, cast(ScalarArgsBase, scalar_args))
        check_all_args_processed(self, q, scalar_args)
        return q

    def add_color_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "faces"] | str = "vertices",
        **color_args: Unpack[ColorQuantityArgs],
    ) -> SimpleTriangleMeshColorQuantity:
        values_arr = as_numpy_array(values, dtype=np.float32)
        if values_arr.ndim != 2 or values_arr.shape[1] != 3:
            raise ValueError("'values' should be an Nx3 array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_color_quantity(name, values_arr)
        elif defined_on == "faces":
            if values_arr.shape[0] != self.n_faces():
                raise ValueError("'values' should be a length n_faces array")
            raw_q = self.bound_instance.add_face_color_quantity(name, values_arr)
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'faces']".format(defined_on))

        q = SimpleTriangleMeshColorQuantity(raw_q, self)
        process_quantity_args(self, q, cast(QuantityArgsBase, color_args))
        process_color_args(self, q, cast(ColorArgsBase, color_args))
        check_all_args_processed(self, q, color_args)
        return q


def register_simple_triangle_mesh(
    name: str,
    vertices: ArrayLike,
    faces: ArrayLike,
    enabled: bool | None = None,
    color: ArrayLike | None = None,
    edge_color: ArrayLike | None = None,
    edge_width: float | None = None,
    material: str | None = None,
    back_face_policy: Literal["identical", "different", "custom", "cull"] | str | None = None,
    back_face_color: ArrayLike | None = None,
    transparency: float | None = None,
) -> SimpleTriangleMesh:
    """Register a new simple triangle mesh"""

    if not psb.is_initialized():
        raise RuntimeError("Polyscope has not been initialized")

    p = SimpleTriangleMesh(name=name, vertices=vertices, faces=faces)

    # == Apply options
    if enabled is not None:
        p.set_enabled(enabled)
    if color is not None:
        p.set_color(color)
    if edge_color is not None:
        p.set_edge_color(edge_color)
    if edge_width is not None:
        p.set_edge_width(edge_width)
    if material is not None:
        p.set_material(material)
    if back_face_policy is not None:
        p.set_back_face_policy(back_face_policy)
    if back_face_color is not None:
        p.set_back_face_color(back_face_color)
    if transparency is not None:
        p.set_transparency(transparency)

    return p


def remove_simple_triangle_mesh(name: str = "", error_if_absent: bool = False) -> None:
    psb.remove_simple_triangle_mesh(name, error_if_absent)


def get_simple_triangle_mesh(name: str = "") -> SimpleTriangleMesh:
    return SimpleTriangleMesh(instance=psb.get_simple_triangle_mesh(name))


def has_simple_triangle_mesh(name: str = "") -> bool:
    return psb.has_simple_triangle_mesh(name)


_register_structure_type(
    psb.SimpleTriangleMesh, "Simple Triangle Mesh", lambda inst: SimpleTriangleMesh(instance=inst)
)
