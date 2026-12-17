from typing import Any, Literal, cast

import sys
import polyscope_bindings as psb

from polyscope.core import glm3, glm4_rgba
from polyscope.device_interop import get_device_array_info, use_device_interop_for
from polyscope.enums import to_enum
from polyscope.managed_buffer import ManagedBuffer
from polyscope.quantity import Quantity, ScalarQuantity, ColorQuantity, _register_quantity_type
from polyscope.common import (
    as_numpy_array,
    check_is_scalar_image,
    check_is_image3,
    check_is_image4,
    check_image_dims_compatible,
    QuantityArgsBase,
    process_quantity_args,
    ScalarArgsBase,
    process_scalar_args,
    ColorArgsBase,
    process_color_args,
    ImageArgsBase,
    ScalarImageArgs,
    ColorImageArgs,
    RenderImageArgsBase,
    ScalarRenderImageArgs,
    ColorRenderImageArgs,
    DepthRenderImageArgs,
    process_image_args,
    process_render_image_args,
    check_all_args_processed,
    IntegerLabelArgs,
    process_integer_label_args,
)

import numpy as np
from numpy.typing import ArrayLike

if sys.version_info >= (3, 11):
    from typing import Unpack
else:
    from typing_extensions import Unpack


def _update_texture_2d_scalar(buf: ManagedBuffer, values: ArrayLike, label: str) -> None:
    """Update a 2D R32F ManagedBuffer from a (dimY, dimX) numpy-like or CUDA-resident array."""
    dimX, dimY, _ = buf.get_texture_size()
    if use_device_interop_for(values):
        _, arr_shape, arr_dtype, _ = get_device_array_info(values)
        if arr_dtype is not None and arr_dtype != np.dtype(np.float32):
            raise ValueError(f"{label} GPU array must have float32 dtype; got {arr_dtype}")
        if arr_shape is not None and arr_shape != (dimY, dimX):
            raise ValueError(f"{label} should have shape {(dimY, dimX)}; got {arr_shape}")
        buf.update_data_from_device(values)
    else:
        arr = as_numpy_array(values, dtype=np.float32)
        check_is_scalar_image(arr)
        if arr.shape != (dimY, dimX):
            raise ValueError(f"{label} should have shape {(dimY, dimX)}; got {arr.shape}")
        buf.update_data_from_host(arr.flatten())


def _update_texture_2d_rgb(buf: ManagedBuffer, values: ArrayLike, label: str) -> None:
    """Update a 2D RGB32F ManagedBuffer from a (dimY, dimX, 3) numpy-like or CUDA-resident array."""
    # CUDA-GL image interop does not support 3-channel RGB32F textures directly, so CUDA-resident
    # arrays fall back through as_numpy_array().
    dimX, dimY, _ = buf.get_texture_size()
    arr = as_numpy_array(values, dtype=np.float32)
    check_is_image3(arr)
    if arr.shape[:2] != (dimY, dimX):
        raise ValueError(f"{label} should have shape {(dimY, dimX, 3)}; got {arr.shape}")
    buf.update_data_from_host(arr.reshape(-1, 3))


def _update_texture_2d_rgba(buf: ManagedBuffer, values: ArrayLike, label: str) -> None:
    """Update a 2D RGBA32F ManagedBuffer from a (dimY, dimX, 4) numpy-like or CUDA-resident array."""
    dimX, dimY, _ = buf.get_texture_size()
    if use_device_interop_for(values):
        _, arr_shape, arr_dtype, _ = get_device_array_info(values)
        if arr_dtype is not None and arr_dtype != np.dtype(np.float32):
            raise ValueError(f"{label} GPU array must have float32 dtype; got {arr_dtype}")
        if arr_shape is not None and arr_shape != (dimY, dimX, 4):
            raise ValueError(f"{label} should have shape {(dimY, dimX, 4)}; got {arr_shape}")
        buf.update_data_from_device(values)
    else:
        arr = as_numpy_array(values, dtype=np.float32)
        check_is_image4(arr)
        if arr.shape[:2] != (dimY, dimX):
            raise ValueError(f"{label} should have shape {(dimY, dimX, 4)}; got {arr.shape}")
        buf.update_data_from_host(arr.reshape(-1, 4))


class ImageQuantity(Quantity):
    def set_show_fullscreen(self, val: bool) -> None:
        self.bound_instance.set_show_fullscreen(val)

    def get_show_fullscreen(self) -> bool:
        return self.bound_instance.get_show_fullscreen()

    def set_show_in_imgui_window(self, val: bool) -> None:
        self.bound_instance.set_show_in_imgui_window(val)

    def get_show_in_imgui_window(self) -> bool:
        return self.bound_instance.get_show_in_imgui_window()

    def set_show_in_camera_billboard(self, val: bool) -> None:
        self.bound_instance.set_show_in_camera_billboard(val)

    def get_show_in_camera_billboard(self) -> bool:
        return self.bound_instance.get_show_in_camera_billboard()

    def set_transparency(self, val: float) -> None:
        self.bound_instance.set_transparency(val)

    def get_transparency(self) -> float:
        return self.bound_instance.get_transparency()


class ScalarImageQuantity(ImageQuantity, ScalarQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D scalar image values from a numpy-like or CUDA-resident array of shape (dimY, dimX)."""
        _update_texture_2d_scalar(self.values, values, "scalar image values")


class ColorImageQuantity(ImageQuantity, ColorQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D RGB color image values from a numpy-like or CUDA-resident array of shape (dimY, dimX, 3)."""
        _update_texture_2d_rgb(self.colors, values, "color image values")


class ColorAlphaImageQuantity(ImageQuantity, ColorQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D RGBA color image values from a numpy-like or CUDA-resident array of shape (dimY, dimX, 4)."""
        _update_texture_2d_rgba(self.colors, values, "color alpha image values")

    def set_is_premultiplied(self, val: bool) -> None:
        self.bound_instance.set_is_premultiplied(val)

    def get_is_premultiplied(self) -> bool:
        return self.bound_instance.get_is_premultiplied()


class RenderImageQuantity(Quantity):
    @property
    def depths(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.depths)

    def set_transparency(self, val: float) -> None:
        self.bound_instance.set_transparency(val)

    def get_transparency(self) -> float:
        return self.bound_instance.get_transparency()

    def set_allow_fullscreen_compositing(self, val: bool) -> None:
        self.bound_instance.set_allow_fullscreen_compositing(val)

    def get_allow_fullscreen_compositing(self) -> bool:
        return self.bound_instance.get_allow_fullscreen_compositing()


class _ShadedRenderImageQuantity(RenderImageQuantity):
    @property
    def normals(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.normals)

    def _update_normals(self, normal_values: ArrayLike | None) -> None:
        if normal_values is None:
            return
        if self.normals.size() == 0:
            raise ValueError(f"cannot update normals on render image '{self.get_name()}' created without normals")
        _update_texture_2d_rgb(self.normals, normal_values, "render image normal values")

    def set_material(self, mat: str) -> None:
        self.bound_instance.set_material(mat)

    def get_material(self) -> str:
        return self.bound_instance.get_material()


class DepthRenderImageQuantity(_ShadedRenderImageQuantity):
    def update_buffers(self, depth_values: ArrayLike, normal_values: ArrayLike | None = None) -> None:
        """Update depth (and optional normal) buffers from numpy-like or CUDA-resident arrays."""
        _update_texture_2d_scalar(self.depths, depth_values, "render image depth values")
        self._update_normals(normal_values)

    def set_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_color(glm3(val))

    def get_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_color().as_tuple()


class ColorRenderImageQuantity(_ShadedRenderImageQuantity, ColorQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D color values from a numpy-like or CUDA-resident array of shape (dimY, dimX, 3)."""
        _update_texture_2d_rgb(self.colors, values, "render image color values")

    def update_buffers(self, depth_values: ArrayLike, normal_values: ArrayLike | None, color_values: ArrayLike) -> None:
        """Update depth, optional normal, and color buffers from numpy-like or CUDA-resident arrays."""
        _update_texture_2d_scalar(self.depths, depth_values, "render image depth values")
        self._update_normals(normal_values)
        self.update_data(color_values)


class ScalarRenderImageQuantity(_ShadedRenderImageQuantity, ScalarQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D scalar values from a numpy-like or CUDA-resident array of shape (dimY, dimX)."""
        _update_texture_2d_scalar(self.values, values, "render image scalar values")

    def update_buffers(
        self, depth_values: ArrayLike, normal_values: ArrayLike | None, scalar_values: ArrayLike
    ) -> None:
        """Update depth, optional normal, and scalar buffers from numpy-like or CUDA-resident arrays."""
        _update_texture_2d_scalar(self.depths, depth_values, "render image depth values")
        self._update_normals(normal_values)
        self.update_data(scalar_values)


class RawColorRenderImageQuantity(RenderImageQuantity, ColorQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D color values from a numpy-like or CUDA-resident array of shape (dimY, dimX, 3)."""
        _update_texture_2d_rgb(self.colors, values, "render image color values")

    def update_buffers(self, depth_values: ArrayLike, color_values: ArrayLike) -> None:
        """Update depth and color buffers from numpy-like or CUDA-resident arrays."""
        _update_texture_2d_scalar(self.depths, depth_values, "render image depth values")
        self.update_data(color_values)


class RawColorAlphaRenderImageQuantity(RenderImageQuantity, ColorQuantity):
    def update_data(self, values: ArrayLike) -> None:
        """Update 2D RGBA color values from a numpy-like or CUDA-resident array of shape (dimY, dimX, 4)."""
        _update_texture_2d_rgba(self.colors, values, "render image color values")

    def update_buffers(self, depth_values: ArrayLike, color_values: ArrayLike) -> None:
        """Update depth and RGBA color buffers from numpy-like or CUDA-resident arrays."""
        _update_texture_2d_scalar(self.depths, depth_values, "render image depth values")
        self.update_data(color_values)

    def set_is_premultiplied(self, val: bool) -> None:
        self.bound_instance.set_is_premultiplied(val)

    def get_is_premultiplied(self) -> bool:
        return self.bound_instance.get_is_premultiplied()


class IntegerLabelQuantity(Quantity):
    @property
    def positions(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.positions)

    @property
    def values(self) -> ManagedBuffer:
        if not hasattr(self.bound_instance, "values"):
            raise RuntimeError(f"integer label quantity '{self.get_name()}' does not have an explicit values buffer")
        return ManagedBuffer(self.bound_instance.values)

    def n_labels(self) -> int:
        return self.bound_instance.n_labels()

    def update_data(self, positions: ArrayLike, values: ArrayLike) -> None:
        """Update label positions and values from numpy-like or CUDA-resident arrays; count may change."""
        if not hasattr(self.bound_instance, "update_data"):
            raise RuntimeError(f"integer label quantity '{self.get_name()}' does not support explicit data updates")
        self.positions.update_data(positions)
        self.values.update_data(values)
        if self.positions.size() != self.values.size():
            raise ValueError(
                f"positions ({self.positions.size()}) and values ({self.values.size()}) must have the same length"
            )

    def update_positions(self, positions: ArrayLike) -> None:
        """
        Update label positions from a numpy-like or CUDA-resident array. Label count must stay the same
        (use `update_data()` to change the number of labels).
        """
        if not hasattr(self.bound_instance, "update_positions"):
            raise RuntimeError(f"integer label quantity '{self.get_name()}' does not support explicit position updates")
        self.positions.update_data(positions, require_same_size=True)

    def update_values(self, values: ArrayLike) -> None:
        """
        Update label values from a numpy-like or CUDA-resident array. Label count must stay the same
        (use `update_data()` to change the number of labels).
        """
        if not hasattr(self.bound_instance, "update_values"):
            raise RuntimeError(f"integer label quantity '{self.get_name()}' does not support explicit value updates")
        self.values.update_data(values, require_same_size=True)

    def reserve_capacity(self, n: int) -> None:
        """
        Reserve capacity so that future calls to update_data() do not reallocate. This does not
        change the current data size, and is optional (otherwise amortized doubling will be used).
        """
        if not hasattr(self.bound_instance, "reserve_capacity"):
            raise RuntimeError(f"integer label quantity '{self.get_name()}' does not support dynamic size updates")
        self.bound_instance.reserve_capacity(n)

    def set_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_color(glm3(val))

    def get_color(self) -> tuple[float, float, float]:
        vals = self.bound_instance.get_color().tolist()
        return (float(vals[0]), float(vals[1]), float(vals[2]))

    def set_background_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_background_color(glm4_rgba(val))

    def get_background_color(self) -> tuple[float, float, float, float]:
        vals = self.bound_instance.get_background_color().tolist()
        return (float(vals[0]), float(vals[1]), float(vals[2]), float(vals[3]))

    def set_size(self, val: float) -> None:
        self.bound_instance.set_size(val)

    def get_size(self) -> float:
        return self.bound_instance.get_size()

    def set_depth_offset(self, val: float, relative: bool = True) -> None:
        self.bound_instance.set_depth_offset(val, relative)

    def set_label_depth_offset(self, val: float) -> None:
        self.bound_instance.set_label_depth_offset(val)


_register_quantity_type(psb.ScalarImageQuantity, ScalarImageQuantity)
_register_quantity_type(psb.ColorImageQuantity, ColorImageQuantity)
_register_quantity_type(psb.ColorAlphaImageQuantity, ColorAlphaImageQuantity)
_register_quantity_type(psb.DepthRenderImageQuantity, DepthRenderImageQuantity)
_register_quantity_type(psb.ColorRenderImageQuantity, ColorRenderImageQuantity)
_register_quantity_type(psb.ScalarRenderImageQuantity, ScalarRenderImageQuantity)
_register_quantity_type(psb.RawColorRenderImageQuantity, RawColorRenderImageQuantity)
_register_quantity_type(psb.RawColorAlphaRenderImageQuantity, RawColorAlphaRenderImageQuantity)
_register_quantity_type(psb.IntegerLabelQuantity, IntegerLabelQuantity)
_register_quantity_type(psb.IndexLabelQuantity, IntegerLabelQuantity)


def _resolve_floating_parent(struct_ref: Any) -> Any:
    if struct_ref is not None:
        return struct_ref
    from polyscope.global_floating_quantity_structure import FloatingQuantityStructure

    return FloatingQuantityStructure()


def _resolve_floating_struct_instance(struct_ref: Any) -> Any:
    if struct_ref is None:
        return psb.get_global_floating_quantity_structure()
    else:
        return struct_ref.bound_instance


def get_quantity_buffer(quantity_name: str, buffer_name: str) -> Any:
    from polyscope.global_floating_quantity_structure import FloatingQuantityStructure

    floating_struct = FloatingQuantityStructure()
    return floating_struct.get_quantity_buffer(quantity_name, buffer_name)


def has_floating_quantity(name: str) -> bool:
    """Check if a floating quantity with the given name exists at the root level of the scene"""
    return _resolve_floating_parent(None).has_quantity(name)


def get_floating_quantity(name: str) -> Quantity:
    """Get a floating quantity by name from the root level of the scene"""
    return _resolve_floating_parent(None).get_quantity(name)


def remove_floating_quantity(name: str, error_if_absent: bool = False) -> None:
    """Remove a floating quantity which was added at the root level of the scene"""
    psb.remove_floating_quantity(name, error_if_absent)


def add_scalar_image_quantity(
    name: str,
    values: ArrayLike,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
    struct_ref: Any = None,
    **option_args: Unpack[ScalarImageArgs],
) -> ScalarImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    values_arr = as_numpy_array(values)
    check_is_scalar_image(values_arr)
    dimY = values_arr.shape[0]
    dimX = values_arr.shape[1]

    values_flat = values_arr.flatten().astype(np.float32)

    raw_q = struct_instance_ref.add_scalar_image_quantity(
        name, dimX, dimY, values_flat, to_enum(psb.ImageOrigin, image_origin), to_enum(psb.DataType, datatype)
    )
    q = ScalarImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_image_args(struct_ref, q, cast(ImageArgsBase, option_args))
    process_scalar_args(struct_ref, q, cast(ScalarArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_color_image_quantity(
    name: str,
    values: ArrayLike,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    struct_ref: Any = None,
    **option_args: Unpack[ColorImageArgs],
) -> ColorImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    values_arr = as_numpy_array(values)
    check_is_image3(values_arr)
    dimY = values_arr.shape[0]
    dimX = values_arr.shape[1]

    values_flat = values_arr.reshape(-1, 3).astype(np.float32)

    raw_q = struct_instance_ref.add_color_image_quantity(
        name, dimX, dimY, values_flat, to_enum(psb.ImageOrigin, image_origin)
    )
    q = ColorImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_image_args(struct_ref, q, cast(ImageArgsBase, option_args))
    process_color_args(struct_ref, q, cast(ColorArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_color_alpha_image_quantity(
    name: str,
    values: ArrayLike,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    struct_ref: Any = None,
    **option_args: Unpack[ColorImageArgs],
) -> ColorAlphaImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    values_arr = as_numpy_array(values)
    check_is_image4(values_arr)
    dimY = values_arr.shape[0]
    dimX = values_arr.shape[1]

    values_flat = values_arr.reshape(-1, 4).astype(np.float32)

    raw_q = struct_instance_ref.add_color_alpha_image_quantity(
        name, dimX, dimY, values_flat, to_enum(psb.ImageOrigin, image_origin)
    )
    q = ColorAlphaImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_image_args(struct_ref, q, cast(ImageArgsBase, option_args))
    process_color_args(struct_ref, q, cast(ColorArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_depth_render_image_quantity(
    name: str,
    depth_values: ArrayLike,
    normal_values: ArrayLike | None,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    color: ArrayLike | None = None,
    struct_ref: Any = None,
    **option_args: Unpack[DepthRenderImageArgs],
) -> DepthRenderImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    depth_values_arr = as_numpy_array(depth_values)
    check_is_scalar_image(depth_values_arr)
    if normal_values is None:
        normal_values_arr = np.zeros((0, 0, 3))
    else:
        normal_values_arr = as_numpy_array(normal_values)
        check_is_image3(normal_values_arr)
        check_image_dims_compatible([depth_values_arr, normal_values_arr])
    dimY = depth_values_arr.shape[0]
    dimX = depth_values_arr.shape[1]

    depth_values_flat = depth_values_arr.flatten().astype(np.float32)
    normal_values_flat = normal_values_arr.reshape(-1, 3).astype(np.float32)

    raw_q = struct_instance_ref.add_depth_render_image_quantity(
        name, dimX, dimY, depth_values_flat, normal_values_flat, to_enum(psb.ImageOrigin, image_origin)
    )
    q = DepthRenderImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    if color is not None:
        q.set_color(color)

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_color_render_image_quantity(
    name: str,
    depth_values: ArrayLike,
    normal_values: ArrayLike | None,
    color_values: ArrayLike,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    struct_ref: Any = None,
    **option_args: Unpack[ColorRenderImageArgs],
) -> ColorRenderImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    depth_values_arr = as_numpy_array(depth_values)
    color_values_arr = as_numpy_array(color_values)
    check_is_scalar_image(depth_values_arr)
    check_is_image3(color_values_arr)
    if normal_values is None:
        normal_values_arr = np.zeros((0, 0, 3))
        check_image_dims_compatible([depth_values_arr, color_values_arr])
    else:
        normal_values_arr = as_numpy_array(normal_values)
        check_is_image3(normal_values_arr)
        check_image_dims_compatible([depth_values_arr, normal_values_arr, color_values_arr])
    dimY = depth_values_arr.shape[0]
    dimX = depth_values_arr.shape[1]

    depth_values_flat = depth_values_arr.flatten()
    normal_values_flat = normal_values_arr.reshape(-1, 3)
    color_values_flat = color_values_arr.reshape(-1, 3)

    raw_q = struct_instance_ref.add_color_render_image_quantity(
        name,
        dimX,
        dimY,
        depth_values_flat,
        normal_values_flat,
        color_values_flat,
        to_enum(psb.ImageOrigin, image_origin),
    )
    q = ColorRenderImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_color_args(struct_ref, q, cast(ColorArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_scalar_render_image_quantity(
    name: str,
    depth_values: ArrayLike,
    normal_values: ArrayLike | None,
    scalar_values: ArrayLike,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    struct_ref: Any = None,
    **option_args: Unpack[ScalarRenderImageArgs],
) -> ScalarRenderImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    depth_values_arr = as_numpy_array(depth_values)
    scalar_values_arr = as_numpy_array(scalar_values)
    check_is_scalar_image(depth_values_arr)
    check_is_scalar_image(scalar_values_arr)
    if normal_values is None:
        normal_values_arr = np.zeros((0, 0, 3))
        check_image_dims_compatible([depth_values_arr, scalar_values_arr])
    else:
        normal_values_arr = as_numpy_array(normal_values)
        check_is_image3(normal_values_arr)
        check_image_dims_compatible([depth_values_arr, normal_values_arr, scalar_values_arr])
    dimY = depth_values_arr.shape[0]
    dimX = depth_values_arr.shape[1]

    depth_values_flat = depth_values_arr.flatten().astype(np.float32)
    normal_values_flat = normal_values_arr.reshape(-1, 3).astype(np.float32)
    scalar_values_flat = scalar_values_arr.flatten().astype(np.float32)

    raw_q = struct_instance_ref.add_scalar_render_image_quantity(
        name,
        dimX,
        dimY,
        depth_values_flat,
        normal_values_flat,
        scalar_values_flat,
        to_enum(psb.ImageOrigin, image_origin),
    )
    q = ScalarRenderImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_scalar_args(struct_ref, q, cast(ScalarArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_raw_color_render_image_quantity(
    name: str,
    depth_values: ArrayLike,
    color_values: ArrayLike,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    struct_ref: Any = None,
    **option_args: Unpack[ColorRenderImageArgs],
) -> RawColorRenderImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    depth_values_arr = as_numpy_array(depth_values)
    color_values_arr = as_numpy_array(color_values)
    check_is_scalar_image(depth_values_arr)
    check_is_image3(color_values_arr)
    check_image_dims_compatible([depth_values_arr, color_values_arr])
    dimY = depth_values_arr.shape[0]
    dimX = depth_values_arr.shape[1]

    depth_values_flat = depth_values_arr.flatten().astype(np.float32)
    color_values_flat = color_values_arr.reshape(-1, 3).astype(np.float32)

    raw_q = struct_instance_ref.add_raw_color_render_image_quantity(
        name, dimX, dimY, depth_values_flat, color_values_flat, to_enum(psb.ImageOrigin, image_origin)
    )
    q = RawColorRenderImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_color_args(struct_ref, q, cast(ColorArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_raw_color_alpha_render_image_quantity(
    name: str,
    depth_values: ArrayLike,
    color_values: ArrayLike,
    image_origin: Literal["upper_left", "lower_left"] | str = "upper_left",
    struct_ref: Any = None,
    **option_args: Unpack[ColorRenderImageArgs],
) -> RawColorAlphaRenderImageQuantity:
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    depth_values_arr = as_numpy_array(depth_values)
    color_values_arr = as_numpy_array(color_values)
    check_is_scalar_image(depth_values_arr)
    check_is_image4(color_values_arr)
    check_image_dims_compatible([depth_values_arr, color_values_arr])
    dimY = depth_values_arr.shape[0]
    dimX = depth_values_arr.shape[1]

    depth_values_flat = depth_values_arr.flatten().astype(np.float32)
    color_values_flat = color_values_arr.reshape(-1, 4).astype(np.float32)

    raw_q = struct_instance_ref.add_raw_color_alpha_render_image_quantity(
        name, dimX, dimY, depth_values_flat, color_values_flat, to_enum(psb.ImageOrigin, image_origin)
    )
    q = RawColorAlphaRenderImageQuantity(raw_q, _resolve_floating_parent(struct_ref))

    # process and act on additional arguments
    # note: each step modifies the option_args dict and removes processed args
    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_color_args(struct_ref, q, cast(ColorArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def add_integer_label_quantity(
    name: str,
    positions: ArrayLike,
    values: ArrayLike,
    struct_ref: Any = None,
    **option_args: Unpack[IntegerLabelArgs],
) -> IntegerLabelQuantity:
    """Add integer labels at 3D positions, drawn as the digits of the integers in a fixed-width font.

    There must be one integer per position. Options are `enabled`,
    `color`, `background_color` (RGBA, alpha 0 for none), and `size` (a multiplier on the default UI font size).
    """
    struct_instance_ref = _resolve_floating_struct_instance(struct_ref)

    positions_arr = as_numpy_array(positions, dtype=np.float32)
    values_arr = as_numpy_array(values)
    if positions_arr.ndim != 2 or positions_arr.shape[1] != 3:
        raise ValueError("positions should be an [N,3] array. Got shape " + str(positions_arr.shape))
    if values_arr.shape != (positions_arr.shape[0],):
        raise ValueError(
            f"values should be a length-{positions_arr.shape[0]} array, one integer per position. Got shape "
            + str(values_arr.shape)
        )

    q = IntegerLabelQuantity(
        struct_instance_ref.add_integer_label_quantity(name, positions_arr, values_arr.astype(np.int32)),
        _resolve_floating_parent(struct_ref),
    )

    process_integer_label_args(struct_ref, q, option_args)
    return q
