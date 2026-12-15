from typing import Any, Literal, overload, cast

import sys
import polyscope_bindings as psb

from polyscope.core import glm3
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
    process_parameterization_args,
    check_all_args_processed,
    process_integer_label_args,
)

import numpy as np
from numpy.typing import NDArray, ArrayLike

if sys.version_info >= (3, 11):
    from typing import Unpack
else:
    from typing_extensions import Unpack


class PointCloudScalarQuantity(ScalarQuantity):
    pass


class PointCloudColorQuantity(ColorQuantity):
    pass


class PointCloudVectorQuantity(VectorQuantity):
    pass


class PointCloudParameterizationQuantity(ParameterizationQuantity):
    pass


_register_quantity_type(psb.PointCloudScalarQuantity, PointCloudScalarQuantity)
_register_quantity_type(psb.PointCloudColorQuantity, PointCloudColorQuantity)
_register_quantity_type(psb.PointCloudVectorQuantity, PointCloudVectorQuantity)
_register_quantity_type(psb.PointCloudParameterizationQuantity, PointCloudParameterizationQuantity)


class PointCloud(Structure):
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope
    bound_instance: psb.PointCloud

    @overload
    def __init__(self, name: str, points: ArrayLike) -> None: ...

    @overload
    def __init__(self, *, instance: psb.PointCloud) -> None: ...

    # End users should not call this constrctor, use register_point_cloud instead
    def __init__(
        self,
        name: str | None = None,
        points: ArrayLike | None = None,
        instance: psb.PointCloud | None = None,
    ) -> None:
        super().__init__()

        if instance is not None:
            # Wrap an existing instance
            self.bound_instance = instance

        else:
            # Create a new instance
            assert name is not None
            assert points is not None

            points_arr = as_numpy_array(points)
            self.check_shape(points_arr)

            if points_arr.shape[1] == 3:
                self.bound_instance = psb.register_point_cloud(name, points_arr)
            elif points_arr.shape[1] == 2:
                self.bound_instance = psb.register_point_cloud2D(name, points_arr)
            else:
                raise ValueError("bad point cloud shape")

    def check_shape(self, points: NDArray) -> None:
        # Helper to validate arrays

        if (len(points.shape) != 2) or (points.shape[1] not in (2, 3)):
            raise ValueError("Point cloud positions should have shape (N,3); shape is " + str(points.shape))

    def n_points(self) -> int:
        return self.bound_instance.n_points()

    # Point render mode
    def set_point_render_mode(self, val: Literal["sphere", "quad"] | str) -> None:
        self.bound_instance.set_point_render_mode(to_enum(psb.PointRenderMode, val))

    def get_point_render_mode(self) -> str:
        return from_enum(self.bound_instance.get_point_render_mode())

    @property
    def points(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.points)

    # Update
    def update_point_positions(self, points: ArrayLike) -> None:
        """
        Update point positions from a numpy-like or CUDA-resident array. Point count must stay the same
        (use `update_points()` to change the number of points).
        """
        if use_device_interop_for(points):
            _, arr_shape, _, _ = get_device_array_info(points)
            if arr_shape is None or len(arr_shape) != 2 or arr_shape[1] != 2:
                if arr_shape is not None and len(arr_shape) == 2 and arr_shape[0] != self.n_points():
                    raise ValueError(
                        f"PointCloud update_point_positions() size mismatch: expected {self.n_points()} points, "
                        f"got {arr_shape[0]}. Use update_points() to change the number of points."
                    )
                self.points.update_data_from_device(points, require_same_size=True)
                return

        points_arr = as_numpy_array(points, dtype=np.float32)
        self.check_shape(points_arr)

        if points_arr.shape[0] != self.n_points():
            raise ValueError(
                f"PointCloud update_point_positions() size mismatch: expected {self.n_points()} points, "
                f"got {points_arr.shape[0]}. Use update_points() to change the number of points."
            )

        if points_arr.shape[1] == 3:
            self.bound_instance.update_point_positions(points_arr)
        elif points_arr.shape[1] == 2:
            self.bound_instance.update_point_positions2D(points_arr)
        else:
            raise ValueError("bad point cloud shape")

    def update_points(self, points: ArrayLike) -> None:
        """Update point positions from a numpy-like or CUDA-resident array; point count may change."""
        if use_device_interop_for(points):
            _, arr_shape, _, _ = get_device_array_info(points)
            if arr_shape is None or len(arr_shape) != 2 or arr_shape[1] != 2:
                if arr_shape is not None and len(arr_shape) == 2 and arr_shape[0] == self.n_points():
                    self.update_point_positions(points)
                    return
                self.points.update_data_from_device(points)
                return

        points_arr = as_numpy_array(points, dtype=np.float32)
        self.check_shape(points_arr)

        if points_arr.shape[0] == self.n_points():
            self.update_point_positions(points_arr)
            return

        if points_arr.shape[1] == 3:
            self.bound_instance.update_points(points_arr)
        elif points_arr.shape[1] == 2:
            self.bound_instance.update_points2D(points_arr)
        else:
            raise ValueError("bad point cloud shape")

    def reserve_point_capacity(self, n_points: int) -> None:
        """
        Reserve capacity so that future calls to update_points() do not reallocate. This does not
        change the current point count, and is optional (otherwise amortized doubling will be used).
        """
        self.bound_instance.reserve_point_capacity(n_points)

    # Custom radius quantity
    def set_point_radius_quantity(self, quantity_name: str, autoscale: bool = True) -> None:
        self.bound_instance.set_point_radius_quantity(quantity_name, autoscale)

    def clear_point_radius_quantity(self) -> None:
        self.bound_instance.clear_point_radius_quantity()

    # Custom transparency quantity
    def set_transparency_quantity(self, quantity_name: str) -> None:
        self.bound_instance.set_transparency_quantity(quantity_name)

    def clear_transparency_quantity(self) -> None:
        self.bound_instance.clear_transparency_quantity()

    ## Options

    # Point radius
    def set_radius(self, rad: float, relative: bool = True) -> None:
        self.bound_instance.set_radius(rad, relative)

    def get_radius(self) -> float:
        return self.bound_instance.get_radius()

    # Point color
    def set_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_color(glm3(val))

    def get_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_color().as_tuple()

    # Point material
    def set_material(self, mat: str) -> None:
        self.bound_instance.set_material(mat)

    def get_material(self) -> str:
        return self.bound_instance.get_material()

    def append_pick_data(self, pick_result: Any) -> None:
        struct_result = self.bound_instance.interpret_pick_result(pick_result.raw_result)
        pick_result.structure_data["index"] = struct_result.index

    ## Index labels

    def add_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every point with its index, as an integer label quantity attached to this point cloud."""
        q = IntegerLabelQuantity(self.bound_instance.add_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    ## Quantities

    # Scalar
    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> PointCloudScalarQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 1 or values_arr.shape[0] != self.n_points():
            raise ValueError("'values' should be a length-N array")

        q = PointCloudScalarQuantity(
            self.bound_instance.add_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype)), self
        )

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, scalar_args))
        process_scalar_args(self, q, cast(ScalarArgsBase, scalar_args))
        check_all_args_processed(self, q, scalar_args)
        return q

    # Color
    def add_color_quantity(
        self, name: str, values: ArrayLike, **color_args: Unpack[ColorQuantityArgs]
    ) -> PointCloudColorQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 2 or values_arr.shape[0] != self.n_points() or values_arr.shape[1] != 3:
            raise ValueError("'values' should be an Nx3 array")

        q = PointCloudColorQuantity(self.bound_instance.add_color_quantity(name, values_arr), self)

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
        vectortype: Literal["standard", "ambient"] | str = "standard",
        **vector_args: Unpack[VectorQuantityArgs],
    ) -> PointCloudVectorQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 2 or values_arr.shape[0] != self.n_points() or values_arr.shape[1] not in [2, 3]:
            raise ValueError("'values' should be an Nx3 array (or Nx2 for 2D)")

        if values_arr.shape[1] == 2:
            raw_q = self.bound_instance.add_vector_quantity2D(name, values_arr, to_enum(psb.VectorType, vectortype))
        elif values_arr.shape[1] == 3:
            raw_q = self.bound_instance.add_vector_quantity(name, values_arr, to_enum(psb.VectorType, vectortype))
        else:
            raise ValueError("'values' should be an Nx3 array (or Nx2 for 2D)")

        q = PointCloudVectorQuantity(raw_q, self)

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, vector_args))
        process_vector_args(self, q, cast(VectorArgsBase, vector_args))
        check_all_args_processed(self, q, vector_args)
        return q

    # Parameterization
    def add_parameterization_quantity(
        self,
        name: str,
        values: ArrayLike,
        coords_type: Literal["unit", "world"] | str = "unit",
        **parameterization_args: Unpack[ParameterizationQuantityArgs],
    ) -> PointCloudParameterizationQuantity:
        values_arr = as_numpy_array(values)
        if len(values_arr.shape) != 2 or values_arr.shape[0] != self.n_points() or values_arr.shape[1] != 2:
            raise ValueError("'values' should be an Nx2 array")

        # parse the coords type in to an enum
        coords_type_enum = to_enum(psb.ParamCoordsType, coords_type)

        q = PointCloudParameterizationQuantity(
            self.bound_instance.add_parameterization_quantity(name, values_arr, coords_type_enum), self
        )

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, parameterization_args))
        process_parameterization_args(self, q, cast(ParameterizationArgsBase, parameterization_args), is_surface=False)
        check_all_args_processed(self, q, parameterization_args)
        return q


def register_point_cloud(
    name: str,
    points: ArrayLike,
    enabled: bool | None = None,
    radius: float | None = None,
    point_render_mode: Literal["sphere", "quad"] | str | None = None,
    color: ArrayLike | None = None,
    material: str | None = None,
    transparency: float | None = None,
) -> PointCloud:
    """Register a new point cloud"""
    if not psb.is_initialized():
        raise RuntimeError("Polyscope has not been initialized")

    p = PointCloud(name, points)

    # == Apply options
    if enabled is not None:
        p.set_enabled(enabled)
    if radius is not None:
        p.set_radius(radius)
    if point_render_mode is not None:
        p.set_point_render_mode(point_render_mode)
    if color is not None:
        p.set_color(color)
    if material is not None:
        p.set_material(material)
    if transparency is not None:
        p.set_transparency(transparency)

    return p


def remove_point_cloud(name: str, error_if_absent: bool = True) -> None:
    """Remove a point cloud by name"""
    psb.remove_point_cloud(name, error_if_absent)


def get_point_cloud(name: str) -> PointCloud:
    """Get point cloud by name"""
    if not has_point_cloud(name):
        raise ValueError("no point cloud with name " + str(name))

    raw_cloud = psb.get_point_cloud(name)

    # Wrap the instance
    return PointCloud(instance=raw_cloud)


def has_point_cloud(name: str) -> bool:
    """Check if a point cloud exists by name"""
    return psb.has_point_cloud(name)


_register_structure_type(psb.PointCloud, "Point Cloud", lambda inst: PointCloud(instance=inst))
