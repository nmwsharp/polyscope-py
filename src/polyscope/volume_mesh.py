from typing import Any, Literal, overload, cast

import sys
import polyscope_bindings as psb

from polyscope.core import glm3
from polyscope.enums import to_enum, from_enum
from polyscope.floating_quantities import IntegerLabelQuantity
from polyscope.managed_buffer import ManagedBuffer
from polyscope.quantity import ScalarQuantity, ColorQuantity, VectorQuantity, _register_quantity_type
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
    check_all_args_processed,
    process_integer_label_args,
)

import numpy as np
from numpy.typing import NDArray, ArrayLike

if sys.version_info >= (3, 11):
    from typing import Unpack
else:
    from typing_extensions import Unpack


class VolumeMeshScalarQuantity(ScalarQuantity):
    pass


class VolumeMeshVertexScalarQuantity(VolumeMeshScalarQuantity):
    def set_level_set_enabled(self, val: bool) -> None:
        self.bound_instance.set_level_set_enabled(val)

    def get_level_set_enabled(self) -> bool:
        return self.bound_instance.get_level_set_enabled()

    def set_level_set_value(self, val: float) -> None:
        self.bound_instance.set_level_set_value(val)

    def get_level_set_value(self) -> float:
        return self.bound_instance.get_level_set_value()

    def set_level_set_visible_quantity(self, name: str) -> None:
        self.bound_instance.set_level_set_visible_quantity(name)


class VolumeMeshColorQuantity(ColorQuantity):
    pass


class VolumeMeshVectorQuantity(VectorQuantity):
    pass


_register_quantity_type(psb.VolumeMeshVertexScalarQuantity, VolumeMeshVertexScalarQuantity)
_register_quantity_type(psb.VolumeMeshCellScalarQuantity, VolumeMeshScalarQuantity)
_register_quantity_type(psb.VolumeMeshVertexColorQuantity, VolumeMeshColorQuantity)
_register_quantity_type(psb.VolumeMeshCellColorQuantity, VolumeMeshColorQuantity)
_register_quantity_type(psb.VolumeMeshVertexVectorQuantity, VolumeMeshVectorQuantity)
_register_quantity_type(psb.VolumeMeshCellVectorQuantity, VolumeMeshVectorQuantity)


class VolumeMesh(Structure):
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope
    bound_instance: psb.VolumeMesh

    @overload
    def __init__(
        self,
        name: str,
        vertices: ArrayLike,
        tets: ArrayLike | None = None,
        hexes: ArrayLike | None = None,
        mixed_cells: ArrayLike | None = None,
    ) -> None: ...

    @overload
    def __init__(self, *, instance: psb.VolumeMesh) -> None: ...

    # End users should not call this constrctor, use register_volume_mesh instead
    def __init__(
        self,
        name: str | None = None,
        vertices: ArrayLike | None = None,
        tets: ArrayLike | None = None,
        hexes: ArrayLike | None = None,
        mixed_cells: ArrayLike | None = None,
        instance: psb.VolumeMesh | None = None,
    ) -> None:
        super().__init__()

        if instance is not None:
            # Wrap an existing instance
            self.bound_instance = instance

        else:
            # Create a new instance

            assert name is not None
            assert vertices is not None

            vertices_arr = as_numpy_array(vertices)
            tets_arr = as_numpy_array(tets) if tets is not None else None
            hexes_arr = as_numpy_array(hexes) if hexes is not None else None
            mixed_cells_arr = as_numpy_array(mixed_cells) if mixed_cells is not None else None

            self.check_shape(vertices_arr)
            self.check_index_array(tets_arr, 4, "tets")
            self.check_index_array(hexes_arr, 8, "hexes")
            self.check_index_array(mixed_cells_arr, 8, "mixed_cells")

            if mixed_cells_arr is not None and (tets_arr is not None or hexes_arr is not None):
                raise ValueError("specify EITHER mixed_cells OR tets/hexes but not both")

            if mixed_cells_arr is not None:
                self.bound_instance = psb.register_volume_mesh(name, vertices_arr, mixed_cells_arr)

            else:
                if tets_arr is None:
                    assert hexes_arr is not None
                    self.bound_instance = psb.register_hex_mesh(name, vertices_arr, hexes_arr)
                elif hexes_arr is None:
                    assert tets_arr is not None
                    self.bound_instance = psb.register_tet_mesh(name, vertices_arr, tets_arr)
                else:
                    self.bound_instance = psb.register_tet_hex_mesh(name, vertices_arr, tets_arr, hexes_arr)

    def check_shape(self, points: NDArray) -> None:
        # Helper to validate arrays

        if points is None:
            raise ValueError("must specify volume mesh vertex positions")

        if len(points.shape) != 2 or points.shape[1] != 3:
            raise ValueError("volume mesh vertex positions should have shape (N,3); shape is " + str(points.shape))

    def check_index_array(self, arr: NDArray | None, dim: int, name: str) -> None:
        # Helper to validate arrays

        # check the type
        if arr is None:
            return
        if not isinstance(arr, np.ndarray):
            raise ValueError("volume mesh {} array should be a numpy array, but is {}".format(name, type(arr)))
        if not issubclass(arr.dtype.type, np.integer):
            raise ValueError("volume mesh {} array should be an integer array".format(name))

        # check the dimension
        if (len(arr.shape) != 2) or (arr.shape[1] != dim):
            raise ValueError(
                "volume mesh {} array should have shape (N,{}); shape is {}".format(name, dim, str(arr.shape))
            )

    def n_vertices(self) -> int:
        return self.bound_instance.n_vertices()

    def n_faces(self) -> int:
        return self.bound_instance.n_faces()

    def n_cells(self) -> int:
        return self.bound_instance.n_cells()

    ## Structure management

    @property
    def vertex_positions(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.vertex_positions)

    # Update
    def update_vertex_positions(self, vertices: ArrayLike) -> None:
        """Update vertex positions from a numpy-like or CUDA-resident array. Vertex count must stay the same."""
        self.vertex_positions.update_data(vertices, require_same_size=True)

    ## Options

    # Color
    def set_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_color(glm3(val))

    def get_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_color().as_tuple()

    # Interior Color
    def set_interior_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_interior_color(glm3(val))

    def get_interior_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_interior_color().as_tuple()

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

    # Material
    def set_material(self, mat: str) -> None:
        self.bound_instance.set_material(mat)

    def get_material(self) -> str:
        return self.bound_instance.get_material()

    # Picking
    def append_pick_data(self, pick_result: Any) -> None:
        struct_result = self.bound_instance.interpret_pick_result(pick_result.raw_result)
        pick_result.structure_data["element_type"] = from_enum(struct_result.element_type)
        pick_result.structure_data["index"] = struct_result.index

    ## Index labels

    def add_vertex_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every vertex with its index, as an integer label quantity attached to this mesh."""
        q = IntegerLabelQuantity(self.bound_instance.add_vertex_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    def add_cell_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every cell with its index, at the cell centers, as an integer label quantity attached to this mesh."""
        q = IntegerLabelQuantity(self.bound_instance.add_cell_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    ## Quantities

    # Scalar
    @overload
    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices"] = "vertices",
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> VolumeMeshVertexScalarQuantity: ...

    @overload
    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["cells"] | str,
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> VolumeMeshScalarQuantity: ...

    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "cells"] | str = "vertices",
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> VolumeMeshScalarQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 1:
            raise ValueError("'values' should be a length-N array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
            q: VolumeMeshScalarQuantity = VolumeMeshVertexScalarQuantity(raw_q, self)
        elif defined_on == "cells":
            if values_arr.shape[0] != self.n_cells():
                raise ValueError("'values' should be a length n_cells array")
            raw_q = self.bound_instance.add_cell_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
            q = VolumeMeshScalarQuantity(raw_q, self)
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'cells']".format(defined_on))

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, scalar_args))
        process_scalar_args(self, q, cast(ScalarArgsBase, scalar_args))
        check_all_args_processed(self, q, scalar_args)
        return q

    # Color
    def add_color_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "cells"] | str = "vertices",
        **color_args: Unpack[ColorQuantityArgs],
    ) -> VolumeMeshColorQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 2 or values_arr.shape[1] != 3:
            raise ValueError("'values' should be an Nx3 array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_color_quantity(name, values_arr)
        elif defined_on == "cells":
            if values_arr.shape[0] != self.n_cells():
                raise ValueError("'values' should be a length n_cells array")
            raw_q = self.bound_instance.add_cell_color_quantity(name, values_arr)
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'cells']".format(defined_on))

        q = VolumeMeshColorQuantity(raw_q, self)

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, color_args))
        process_color_args(self, q, cast(ColorArgsBase, color_args))
        check_all_args_processed(self, q, color_args)
        return q

    # Vector
    def add_vector_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["vertices", "cells"] | str = "vertices",
        vectortype: Literal["standard", "ambient"] | str = "standard",
        **vector_args: Unpack[VectorQuantityArgs],
    ) -> VolumeMeshVectorQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 2 or values_arr.shape[1] != 3:
            raise ValueError("'values' should be an Nx3 array")

        if defined_on == "vertices":
            if values_arr.shape[0] != self.n_vertices():
                raise ValueError("'values' should be a length n_vertices array")
            raw_q = self.bound_instance.add_vertex_vector_quantity(
                name, values_arr, to_enum(psb.VectorType, vectortype)
            )
        elif defined_on == "cells":
            if values_arr.shape[0] != self.n_cells():
                raise ValueError("'values' should be a length n_cells array")
            raw_q = self.bound_instance.add_cell_vector_quantity(name, values_arr, to_enum(psb.VectorType, vectortype))
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['vertices', 'cells']".format(defined_on))

        q = VolumeMeshVectorQuantity(raw_q, self)

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, vector_args))
        process_vector_args(self, q, cast(VectorArgsBase, vector_args))
        check_all_args_processed(self, q, vector_args)
        return q


def register_volume_mesh(
    name: str,
    vertices: ArrayLike,
    tets: ArrayLike | None = None,
    hexes: ArrayLike | None = None,
    mixed_cells: ArrayLike | None = None,
    enabled: bool | None = None,
    color: ArrayLike | None = None,
    interior_color: ArrayLike | None = None,
    edge_color: ArrayLike | None = None,
    edge_width: float | None = None,
    material: str | None = None,
    transparency: float | None = None,
) -> VolumeMesh:
    """
    Register a new volume mesh.

    Pass index arrays of tets (N,4), hexes (N,8) or mixed_cells (N,8) to specify the cell connectivity.

    The mixed_cells argument supports a mixture of tets, hexes, prisms, and pyramid elements; for each
    row of indices, right-pad with -1 indices when not needed for that element type, for example a
    pyramid cell row might be [72, 33, 86, 91, 15, -1, -1, -1].

    It is not supported to specify both tets/hexes and the general mixed_cells; in this case, just pass
    all cells as mixed_cells. You may pass both the tets and hexes arrays simultaneously, if so the cells
    are presumed to be ordered with all tetrahedral cells coming first, then hexahedral cells.
    """

    if not psb.is_initialized():
        raise RuntimeError("Polyscope has not been initialized")

    p = VolumeMesh(name, vertices=vertices, tets=tets, hexes=hexes, mixed_cells=mixed_cells)

    # == Apply options
    if enabled is not None:
        p.set_enabled(enabled)
    if color is not None:
        p.set_color(color)
    if interior_color is not None:
        p.set_interior_color(interior_color)
    if edge_color is not None:
        p.set_edge_color(edge_color)
    if edge_width is not None:
        p.set_edge_width(edge_width)
    if material is not None:
        p.set_material(material)
    if transparency is not None:
        p.set_transparency(transparency)

    return p


def remove_volume_mesh(name: str, error_if_absent: bool = True) -> None:
    """Remove a volume mesh by name"""
    psb.remove_volume_mesh(name, error_if_absent)


def get_volume_mesh(name: str) -> VolumeMesh:
    """Get volume mesh by name"""
    if not has_volume_mesh(name):
        raise ValueError("no volume mesh with name " + str(name))

    raw = psb.get_volume_mesh(name)

    # Wrap the instance
    return VolumeMesh(instance=raw)


def has_volume_mesh(name: str) -> bool:
    """Check if a volume mesh exists by name"""
    return psb.has_volume_mesh(name)


_register_structure_type(psb.VolumeMesh, "Volume Mesh", lambda inst: VolumeMesh(instance=inst))
