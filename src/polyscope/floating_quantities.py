from typing import Any, Literal, cast

import sys
import polyscope_bindings as psb

from polyscope.core import glm3, glm4_rgba
from polyscope.enums import to_enum
from polyscope.managed_buffer import ManagedBuffer
from polyscope.quantity import Quantity, ScalarQuantity, ColorQuantity, _register_quantity_type
from polyscope.common import (
    ShapeSpec,
    as_numpy_array,
    as_validated_array,
    validate_input,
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


def _update_texture_2d(
    buf: ManagedBuffer, values: ArrayLike, n_channels: int, label: str, *, allow_device: bool = True
) -> None:
    """Update a 2D float texture ManagedBuffer from a (dimY, dimX) or (dimY, dimX, C) host or GPU array."""
    dimX, dimY, _ = buf.get_texture_size()
    shape: ShapeSpec = (dimY, dimX) if n_channels == 1 else (dimY, dimX, n_channels)
    is_gpu = validate_input(values, shape, name=label, allow_device=allow_device)
    if is_gpu:
        buf.update_data_from_device(values)
    else:
        arr = as_numpy_array(values, dtype=np.float32)
        buf.update_data_from_host(arr.flatten() if n_channels == 1 else arr.reshape(-1, n_channels))


def _update_texture_2d_scalar(buf: ManagedBuffer, values: ArrayLike, label: str) -> None:
    _update_texture_2d(buf, values, 1, label)


def _update_texture_2d_rgb(buf: ManagedBuffer, values: ArrayLike, label: str) -> None:
    # CUDA-GL image interop does not support 3-channel RGB32F textures directly, so fall back through host copy.
    _update_texture_2d(buf, values, 3, label, allow_device=False)


def _update_texture_2d_rgba(buf: ManagedBuffer, values: ArrayLike, label: str) -> None:
    _update_texture_2d(buf, values, 4, label)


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

    values_arr = as_validated_array(values, (None, None), name="values", dtype=np.float32)
    dimY, dimX = values_arr.shape

    raw_q = struct_instance_ref.add_scalar_image_quantity(
        name, dimX, dimY, values_arr.flatten(), to_enum(psb.ImageOrigin, image_origin), to_enum(psb.DataType, datatype)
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

    values_arr = as_validated_array(values, (None, None, 3), name="values", dtype=np.float32)
    dimY, dimX = values_arr.shape[:2]

    raw_q = struct_instance_ref.add_color_image_quantity(
        name, dimX, dimY, values_arr.reshape(-1, 3), to_enum(psb.ImageOrigin, image_origin)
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

    values_arr = as_validated_array(values, (None, None, 4), name="values", dtype=np.float32)
    dimY, dimX = values_arr.shape[:2]

    raw_q = struct_instance_ref.add_color_alpha_image_quantity(
        name, dimX, dimY, values_arr.reshape(-1, 4), to_enum(psb.ImageOrigin, image_origin)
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

    depth_values_arr = as_validated_array(depth_values, (None, None), name="depth_values", dtype=np.float32)
    if normal_values is None:
        normal_values_arr = np.zeros((0, 0, 3), dtype=np.float32)
    else:
        normal_values_arr = as_validated_array(normal_values, (None, None, 3), name="normal_values", dtype=np.float32)
        check_image_dims_compatible([depth_values_arr, normal_values_arr])
    dimY, dimX = depth_values_arr.shape

    raw_q = struct_instance_ref.add_depth_render_image_quantity(
        name,
        dimX,
        dimY,
        depth_values_arr.flatten(),
        normal_values_arr.reshape(-1, 3),
        to_enum(psb.ImageOrigin, image_origin),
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

    depth_values_arr = as_validated_array(depth_values, (None, None), name="depth_values", dtype=np.float32)
    color_values_arr = as_validated_array(color_values, (None, None, 3), name="color_values", dtype=np.float32)
    if normal_values is None:
        normal_values_arr = np.zeros((0, 0, 3), dtype=np.float32)
        check_image_dims_compatible([depth_values_arr, color_values_arr])
    else:
        normal_values_arr = as_validated_array(normal_values, (None, None, 3), name="normal_values", dtype=np.float32)
        check_image_dims_compatible([depth_values_arr, normal_values_arr, color_values_arr])
    dimY, dimX = depth_values_arr.shape

    raw_q = struct_instance_ref.add_color_render_image_quantity(
        name,
        dimX,
        dimY,
        depth_values_arr.flatten(),
        normal_values_arr.reshape(-1, 3),
        color_values_arr.reshape(-1, 3),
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

    depth_values_arr = as_validated_array(depth_values, (None, None), name="depth_values", dtype=np.float32)
    scalar_values_arr = as_validated_array(scalar_values, (None, None), name="scalar_values", dtype=np.float32)
    if normal_values is None:
        normal_values_arr = np.zeros((0, 0, 3), dtype=np.float32)
        check_image_dims_compatible([depth_values_arr, scalar_values_arr])
    else:
        normal_values_arr = as_validated_array(normal_values, (None, None, 3), name="normal_values", dtype=np.float32)
        check_image_dims_compatible([depth_values_arr, normal_values_arr, scalar_values_arr])
    dimY, dimX = depth_values_arr.shape

    raw_q = struct_instance_ref.add_scalar_render_image_quantity(
        name,
        dimX,
        dimY,
        depth_values_arr.flatten(),
        normal_values_arr.reshape(-1, 3),
        scalar_values_arr.flatten(),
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

    depth_values_arr = as_validated_array(depth_values, (None, None), name="depth_values", dtype=np.float32)
    color_values_arr = as_validated_array(color_values, (None, None, 3), name="color_values", dtype=np.float32)
    check_image_dims_compatible([depth_values_arr, color_values_arr])
    dimY, dimX = depth_values_arr.shape

    raw_q = struct_instance_ref.add_raw_color_render_image_quantity(
        name,
        dimX,
        dimY,
        depth_values_arr.flatten(),
        color_values_arr.reshape(-1, 3),
        to_enum(psb.ImageOrigin, image_origin),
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

    depth_values_arr = as_validated_array(depth_values, (None, None), name="depth_values", dtype=np.float32)
    color_values_arr = as_validated_array(color_values, (None, None, 4), name="color_values", dtype=np.float32)
    check_image_dims_compatible([depth_values_arr, color_values_arr])
    dimY, dimX = depth_values_arr.shape

    raw_q = struct_instance_ref.add_raw_color_alpha_render_image_quantity(
        name,
        dimX,
        dimY,
        depth_values_arr.flatten(),
        color_values_arr.reshape(-1, 4),
        to_enum(psb.ImageOrigin, image_origin),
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

    positions_arr = as_validated_array(positions, (None, 3), name="positions", dtype=np.float32)
    values_arr = as_validated_array(values, (positions_arr.shape[0],), name="values", dtype=np.int32)

    q = IntegerLabelQuantity(
        struct_instance_ref.add_integer_label_quantity(name, positions_arr, values_arr),
        _resolve_floating_parent(struct_ref),
    )

    process_integer_label_args(struct_ref, q, option_args)
    return q
