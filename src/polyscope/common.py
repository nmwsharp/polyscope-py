from typing import TypedDict, Any, TYPE_CHECKING, cast

import numpy as np
from numpy.typing import ArrayLike, NDArray

from polyscope.device_interop import (
    copy_device_array_to_host,
    get_device_array_info,
    is_device_array,
    use_device_interop_for,
)

if TYPE_CHECKING:
    from polyscope.core import CameraParameters


def as_numpy_array(arr: Any, dtype: Any = None) -> NDArray:
    """Convert any array-like (including CUDA device arrays and grad-tracked tensors) to a NumPy host array."""
    if isinstance(arr, (np.ndarray, list, tuple)):
        return np.asarray(arr, dtype=dtype)
    if hasattr(arr, "detach"):
        arr = arr.detach()
    if is_device_array(arr):
        arr = copy_device_array_to_host(arr)
    return np.asarray(arr, dtype=dtype)


ShapeSpec = tuple[int | tuple[int, ...] | None, ...]


def _format_shape_spec(expected_shape: ShapeSpec) -> str:
    parts = []
    for i, dim in enumerate(expected_shape):
        if dim is None:
            parts.append("N" if i == 0 and len(expected_shape) <= 2 else "*")
        elif isinstance(dim, tuple):
            parts.append("|".join(str(d) for d in dim))
        else:
            parts.append(str(dim))
    if len(parts) == 1:
        return f"({parts[0]},)"
    return "(" + ", ".join(parts) + ")"


def _matches_shape(actual_shape: tuple[int, ...], expected_shape: ShapeSpec) -> bool:
    if len(actual_shape) != len(expected_shape):
        return False
    for actual, exp in zip(actual_shape, expected_shape):
        if exp is None:
            continue
        if isinstance(exp, tuple):
            if actual not in exp:
                return False
        elif actual != exp:
            return False
    return True


def check_array_shape(
    actual_shape: tuple[int, ...],
    expected_shape: ShapeSpec,
    *,
    name: str = "values",
    hint: str | None = None,
) -> None:
    """Validate that `actual_shape` matches `expected_shape` (None = any size, tuple = allowed sizes)."""
    if not _matches_shape(actual_shape, expected_shape):
        msg = f"'{name}' should have shape {_format_shape_spec(expected_shape)}; got {actual_shape}"
        if hint:
            msg += f". {hint}"
        raise ValueError(msg)


def as_validated_array(
    arr: Any,
    expected_shape: ShapeSpec,
    *,
    name: str = "values",
    dtype: Any = None,
    require_int: bool = False,
    hint: str | None = None,
) -> NDArray:
    """Convert any array-like (including GPU arrays) to a CPU NumPy array and validate its shape/dtype."""
    out = as_numpy_array(arr, dtype=dtype)
    if require_int and not np.issubdtype(out.dtype, np.integer):
        raise ValueError(f"'{name}' should be an integer array; got dtype {out.dtype}")
    check_array_shape(out.shape, expected_shape, name=name, hint=hint)
    return out


def validate_input(
    arr: Any,
    expected_shape: ShapeSpec,
    *,
    device_shape: ShapeSpec | None = None,
    name: str = "values",
    allow_device: bool = True,
    hint: str | None = None,
) -> bool:
    """
    Validate an input array's shape, _without_ copying eligible GPU arrays to host. Throws a ValueError if invalid.

    Returns True if `arr` should be uploaded directly via GPU-to-OpenGL interop (and matches
    `device_shape`, if specified), or False if the caller should use the host-copy path.
    """
    if allow_device and use_device_interop_for(arr):
        _, arr_shape, _, _ = get_device_array_info(arr)
        check_array_shape(arr_shape, expected_shape, name=name, hint=hint)
        has_allowed_device_shape = device_shape is None or _matches_shape(arr_shape, device_shape)
        return has_allowed_device_shape

    shape = tuple(arr.shape) if hasattr(arr, "shape") else as_numpy_array(arr).shape
    check_array_shape(shape, expected_shape, name=name, hint=hint)
    return False


def check_is_scalar_image(values):
    check_array_shape(values.shape, (None, None), name="values")


def check_is_image3(values):
    check_array_shape(values.shape, (None, None, 3), name="values")


def check_is_image4(values):
    check_array_shape(values.shape, (None, None, 4), name="values")


def check_image_dims_compatible(images):
    dimX = None
    dimY = None

    for img in images:
        if dimX is None:
            dimX = img.shape[0]
            dimY = img.shape[1]
        else:
            new_dimX = img.shape[0]
            new_dimY = img.shape[1]

            if (dimX, dimY) != (new_dimX, new_dimY):
                raise ValueError(
                    f"image inputs must have same resolution. One is {(dimX, dimY)} but another is {(new_dimX, new_dimY)}."
                )


def check_and_pop_arg(d, argname):
    if argname in d:
        return d.pop(argname)
    return None


# ==========================================================================
# ==== Basic Arguments
# ==========================================================================


class QuantityArgsBase(TypedDict, total=False):
    enabled: bool


# Process args, removing them from the dict if they are present
def process_quantity_args(structure, quantity, quantity_args):
    val = check_and_pop_arg(quantity_args, "enabled")
    if val is not None:
        quantity.set_enabled(val)


# ==========================================================================
# ==== Color Arguments
# ==========================================================================


class ColorArgsBase(TypedDict, total=False):
    is_premultiplied: bool


class ColorQuantityArgs(QuantityArgsBase, ColorArgsBase, total=False):
    pass


# Process args, removing them from the dict if they are present
def process_color_args(structure, quantity, color_args: ColorArgsBase):

    val = check_and_pop_arg(color_args, "is_premultiplied")
    if val is not None:
        quantity.set_is_premultiplied(val)


# ==========================================================================
# ==== Scalar Arguments
# ==========================================================================


class ScalarArgsBase(TypedDict, total=False):
    vminmax: tuple[float, float]
    cmap: str
    onscreen_colorbar_enabled: bool
    onscreen_colorbar_location: tuple[float, float]
    isolines_enabled: bool
    isoline_style: str
    isoline_period: float
    isoline_period_relative: bool
    isoline_width: float  # deprecated name
    isoline_width_relative: bool  # deprecated name
    isoline_darkness: float
    isoline_contour_thickness: float


class ScalarQuantityArgs(QuantityArgsBase, ScalarArgsBase, total=False):
    pass


# Process args, removing them from the dict if they are present
# def process_scalar_args(structure, quantity, scalar_args: ScalarArgs | MutableMapping[str, Any]):
def process_scalar_args(structure, quantity, scalar_args: ScalarArgsBase):
    val = check_and_pop_arg(scalar_args, "vminmax")
    if val is not None:
        quantity.set_map_range(val)

    val = check_and_pop_arg(scalar_args, "cmap")
    if val is not None:
        quantity.set_color_map(val)

    val = check_and_pop_arg(scalar_args, "onscreen_colorbar_enabled")
    if val is not None:
        quantity.set_onscreen_colorbar_enabled(val)

    val = check_and_pop_arg(scalar_args, "onscreen_colorbar_location")
    if val is not None:
        quantity.set_onscreen_colorbar_location(val)

    val = check_and_pop_arg(scalar_args, "isolines_enabled")
    if val is not None:
        quantity.set_isolines_enabled(val)

    val = check_and_pop_arg(scalar_args, "isoline_style")
    if val is not None:
        quantity.set_isoline_style(val)

    val = check_and_pop_arg(scalar_args, "isoline_period")
    val_relative = check_and_pop_arg(scalar_args, "isoline_period_relative")
    if val is not None:
        if val_relative is None:
            val_relative = False
        quantity.set_isoline_period(val, val_relative)

    # deprecated name
    val = check_and_pop_arg(scalar_args, "isoline_width")
    val_relative = check_and_pop_arg(scalar_args, "isoline_width_relative")
    if val is not None:
        if val_relative is None:
            val_relative = False
        quantity.set_isoline_width(val, val_relative)

    val = check_and_pop_arg(scalar_args, "isoline_darkness")
    if val is not None:
        quantity.set_isoline_darkness(val)

    val = check_and_pop_arg(scalar_args, "isoline_contour_thickness")
    if val is not None:
        quantity.set_isoline_contour_thickness(val)


# ==========================================================================
# ==== Vector Arguments
# ==========================================================================


class VectorArgsBase(TypedDict, total=False):
    length: float
    radius: float
    color: tuple[float, float, float]
    material: str


class VectorQuantityArgs(QuantityArgsBase, VectorArgsBase, total=False):
    pass


# Process args, removing them from the dict if they are present
def process_vector_args(structure, quantity, vector_args: VectorArgsBase):
    val = check_and_pop_arg(vector_args, "length")
    if val is not None:
        quantity.set_length(val, True)

    val = check_and_pop_arg(vector_args, "radius")
    if val is not None:
        quantity.set_radius(val, True)

    val = check_and_pop_arg(vector_args, "color")
    if val is not None:
        quantity.set_color(val)

    val = check_and_pop_arg(vector_args, "material")
    if val is not None:
        quantity.set_material(val)


# ==========================================================================
# ==== Parameterization Arguments
# ==========================================================================


class ParameterizationArgsBase(TypedDict, total=False):
    grid_colors: tuple[tuple[float, float, float], tuple[float, float, float]]
    checker_colors: tuple[tuple[float, float, float], tuple[float, float, float]]
    checker_size: float
    cmap: str
    island_labels: Any  # NDArray
    create_curve_network_from_seams: str
    viz_style: str


class ParameterizationQuantityArgs(QuantityArgsBase, ParameterizationArgsBase, total=False):
    pass


# Process args, removing them from the dict if they are present
def process_parameterization_args(
    structure, quantity, parameterization_args: ParameterizationArgsBase, is_surface=True
):
    val = check_and_pop_arg(parameterization_args, "grid_colors")
    if val is not None:
        quantity.set_grid_colors(val)

    val = check_and_pop_arg(parameterization_args, "checker_colors")
    if val is not None:
        quantity.set_checker_colors(val)

    val = check_and_pop_arg(parameterization_args, "checker_size")
    if val is not None:
        quantity.set_checker_size(val)

    val = check_and_pop_arg(parameterization_args, "cmap")
    if val is not None:
        quantity.set_color_map(val)

    if is_surface:
        val = check_and_pop_arg(parameterization_args, "island_labels")
        if val is not None:
            quantity.set_island_labels(val)

        val = check_and_pop_arg(parameterization_args, "create_curve_network_from_seams")
        if val is not None:
            quantity.create_curve_network_from_seams(val)

    # this has to come after island_labels above
    val = check_and_pop_arg(parameterization_args, "viz_style")
    if val is not None:
        quantity.set_style(val)


# Process args, removing them from the dict if they are present
def process_texture_map_args(structure, quantity, texture_map_args):
    val = check_and_pop_arg(texture_map_args, "filter_mode")
    if val is not None:
        quantity.set_filter_mode(val)


# ==========================================================================
# ==== Volume Grid Arguments
# ==========================================================================


class VolumeGridArgsBase(TypedDict, total=False):
    enable_gridcube_viz: bool
    enable_isosurface_viz: bool
    isosurface_level: float
    isosurface_color: tuple[float, float, float]
    slice_planes_affect_isosurface: bool
    register_isosurface_as_mesh_with_name: str


class VolumeGridScalarQuantityArgs(ScalarQuantityArgs, VolumeGridArgsBase, total=False):
    pass


def process_volume_grid_scalar_args(
    structure: Any, quantity: Any, volume_grid_args: VolumeGridArgsBase, defined_on: str
) -> None:

    val = check_and_pop_arg(volume_grid_args, "enable_gridcube_viz")
    if val is not None:
        quantity.set_gridcube_viz_enabled(val)

    if defined_on == "nodes":
        val = check_and_pop_arg(volume_grid_args, "enable_isosurface_viz")
        if val is not None:
            quantity.set_isosurface_viz_enabled(val)

        val = check_and_pop_arg(volume_grid_args, "isosurface_level")
        if val is not None:
            quantity.set_isosurface_level(val)

        val = check_and_pop_arg(volume_grid_args, "isosurface_color")
        if val is not None:
            quantity.set_isosurface_color(val)

        val = check_and_pop_arg(volume_grid_args, "slice_planes_affect_isosurface")
        if val is not None:
            quantity.set_slice_planes_affect_isosurface(val)

        val = check_and_pop_arg(volume_grid_args, "register_isosurface_as_mesh_with_name")
        if val is not None:
            quantity.register_isosurface_as_mesh(val)


# ==========================================================================
# ==== Image Arguments
# ==========================================================================


class ImageArgsBase(TypedDict, total=False):
    show_fullscreen: bool
    show_in_imgui_window: bool
    show_in_camera_billboard: bool
    transparency: float


class ScalarImageArgs(ScalarQuantityArgs, ImageArgsBase, total=False):
    pass


class ColorImageArgs(ColorQuantityArgs, ImageArgsBase, total=False):
    pass


# Process args, removing them from the dict if they are present
def process_image_args(structure, quantity, image_args: ImageArgsBase):
    val = check_and_pop_arg(image_args, "show_fullscreen")
    if val is not None:
        quantity.set_show_fullscreen(val)

    val = check_and_pop_arg(image_args, "show_in_imgui_window")
    if val is not None:
        quantity.set_show_in_imgui_window(val)

    val = check_and_pop_arg(image_args, "show_in_camera_billboard")
    if val is not None:
        quantity.set_show_in_camera_billboard(val)

    val = check_and_pop_arg(image_args, "transparency")
    if val is not None:
        quantity.set_transparency(val)


class RenderImageArgsBase(TypedDict, total=False):
    transparency: float
    material: str
    allow_fullscreen_compositing: bool


class DepthRenderImageArgs(ColorQuantityArgs, RenderImageArgsBase, total=False):
    pass


class ScalarRenderImageArgs(ScalarQuantityArgs, RenderImageArgsBase, total=False):
    pass


class ColorRenderImageArgs(ColorQuantityArgs, RenderImageArgsBase, total=False):
    pass


# Process args, removing them from the dict if they are present
def process_render_image_args(structure, quantity, image_args: RenderImageArgsBase):
    val = check_and_pop_arg(image_args, "transparency")
    if val is not None:
        quantity.set_transparency(val)

    val = check_and_pop_arg(image_args, "material")
    if val is not None:
        quantity.set_material(val)

    val = check_and_pop_arg(image_args, "allow_fullscreen_compositing")
    if val is not None:
        quantity.set_allow_fullscreen_compositing(val)


# ==========================================================================
# ==== Implicit Render Arguments
# ==========================================================================


class ImplicitRenderArgs(TypedDict, total=False):
    camera_parameters: "CameraParameters"
    dim: tuple[int, int]
    subsample_factor: int
    miss_dist: float
    miss_dist_relative: bool
    hit_dist: float
    hit_dist_relative: bool
    step_factor: float
    normal_sample_eps: float
    step_size: float
    step_size_relative: bool
    n_max_steps: int


class ImplicitDepthRenderArgs(DepthRenderImageArgs, ImplicitRenderArgs, total=False):
    pass


class ImplicitColorRenderArgs(ColorRenderImageArgs, ImplicitRenderArgs, total=False):
    pass


class ImplicitScalarRenderArgs(ScalarRenderImageArgs, ImplicitRenderArgs, total=False):
    pass


# Process args, removing them from the dict if they are present
def process_implicit_render_args(opts, implicit_args):
    val = check_and_pop_arg(implicit_args, "camera_parameters")
    if val is not None:
        opts.cameraParameters = val.instance

    val = check_and_pop_arg(implicit_args, "dim")
    if val is not None:
        opts.dimX = int(val[0])
        opts.dimY = int(val[1])

    val = check_and_pop_arg(implicit_args, "subsample_factor")
    if val is not None:
        opts.subsampleFactor = int(val)

    val = check_and_pop_arg(implicit_args, "miss_dist")
    val_relative = check_and_pop_arg(implicit_args, "miss_dist_relative")
    if val is not None:
        if val_relative is None:
            val_relative = True
        opts.set_missDist(float(val), val_relative)

    val = check_and_pop_arg(implicit_args, "hit_dist")
    val_relative = check_and_pop_arg(implicit_args, "hit_dist_relative")
    if val is not None:
        if val_relative is None:
            val_relative = True
        opts.set_hitDist(float(val), val_relative)

    val = check_and_pop_arg(implicit_args, "step_factor")
    if val is not None:
        opts.stepFactor = float(val)

    val = check_and_pop_arg(implicit_args, "normal_sample_eps")
    if val is not None:
        opts.normalSampleEps = float(val)

    val = check_and_pop_arg(implicit_args, "step_size")
    val_relative = check_and_pop_arg(implicit_args, "step_size_relative")
    if val is not None:
        if val_relative is None:
            val_relative = True
        opts.set_stepSize(float(val), val_relative)

    val = check_and_pop_arg(implicit_args, "n_max_steps")
    if val is not None:
        opts.nMaxSteps = int(val)

    return opts


def check_all_args_processed(structure, quantity, args):
    for arg, val in args.items():
        raise ValueError(f"Polyscope: Unrecognized quantity keyword argument {arg}: {val}")


class IntegerLabelArgs(QuantityArgsBase, total=False):
    color: ArrayLike
    background_color: ArrayLike
    size: float


def process_integer_label_args(structure: Any, quantity: Any, option_args: Any) -> None:
    """Handle the options for an integer label quantity, removing them from the dict if they are present"""
    process_quantity_args(structure, quantity, cast(QuantityArgsBase, option_args))

    val = check_and_pop_arg(option_args, "color")
    if val is not None:
        quantity.set_color(val)

    val = check_and_pop_arg(option_args, "background_color")
    if val is not None:
        quantity.set_background_color(val)

    val = check_and_pop_arg(option_args, "size")
    if val is not None:
        quantity.set_size(val)

    check_all_args_processed(structure, quantity, option_args)
