from typing import Any, Callable, Literal, cast

import sys
import polyscope_bindings as psb

from polyscope.common import (
    QuantityArgsBase,
    process_quantity_args,
    ScalarArgsBase,
    process_scalar_args,
    ColorArgsBase,
    process_color_args,
    RenderImageArgsBase,
    process_render_image_args,
    ImplicitDepthRenderArgs,
    ImplicitColorRenderArgs,
    ImplicitScalarRenderArgs,
    process_implicit_render_args,
    check_all_args_processed,
)

from polyscope.enums import to_enum
from polyscope.floating_quantities import (
    DepthRenderImageQuantity,
    ColorRenderImageQuantity,
    ScalarRenderImageQuantity,
    RawColorRenderImageQuantity,
    _resolve_floating_parent,
)

from numpy.typing import ArrayLike

if sys.version_info >= (3, 11):
    from typing import Unpack
else:
    from typing_extensions import Unpack


def render_implicit_surface(
    name: str,
    func: Callable,
    mode: Literal["fixed_step", "sphere_march"] | str,
    camera_view: Any = None,
    color: ArrayLike | None = None,
    **option_args: Unpack[ImplicitDepthRenderArgs],
) -> DepthRenderImageQuantity:
    # prep args
    mode_str = to_enum(psb.ImplicitRenderMode, mode)
    opts = psb.ImplicitRenderOpts()
    opts = process_implicit_render_args(opts, option_args)

    if camera_view is None:
        struct_ref = psb.get_global_floating_quantity_structure()
        cam = None
    else:
        struct_ref = camera_view
        cam = camera_view.bound_instance

    raw_q = psb.render_implicit_surface_batch(name, func, mode_str, opts, cam)
    q = DepthRenderImageQuantity(raw_q, _resolve_floating_parent(camera_view))

    if color is not None:
        q.set_color(color)

    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def render_implicit_surface_color(
    name: str,
    func: Callable,
    func_color: Callable,
    mode: Literal["fixed_step", "sphere_march"] | str,
    camera_view: Any = None,
    **option_args: Unpack[ImplicitColorRenderArgs],
) -> ColorRenderImageQuantity:
    # prep args
    mode_str = to_enum(psb.ImplicitRenderMode, mode)
    opts = psb.ImplicitRenderOpts()
    opts = process_implicit_render_args(opts, option_args)

    if camera_view is None:
        struct_ref = psb.get_global_floating_quantity_structure()
        cam = None
    else:
        struct_ref = camera_view
        cam = camera_view.bound_instance

    raw_q = psb.render_implicit_surface_color_batch(name, func, func_color, mode_str, opts, cam)
    q = ColorRenderImageQuantity(raw_q, _resolve_floating_parent(camera_view))

    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    process_color_args(struct_ref, q, cast(ColorArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def render_implicit_surface_scalar(
    name: str,
    func: Callable,
    func_scalar: Callable,
    mode: Literal["fixed_step", "sphere_march"] | str,
    camera_view: Any = None,
    **option_args: Unpack[ImplicitScalarRenderArgs],
) -> ScalarRenderImageQuantity:
    # prep args
    mode_str = to_enum(psb.ImplicitRenderMode, mode)
    opts = psb.ImplicitRenderOpts()
    opts = process_implicit_render_args(opts, option_args)

    if camera_view is None:
        struct_ref = psb.get_global_floating_quantity_structure()
        cam = None
    else:
        struct_ref = camera_view
        cam = camera_view.bound_instance

    raw_q = psb.render_implicit_surface_scalar_batch(name, func, func_scalar, mode_str, opts, cam)
    q = ScalarRenderImageQuantity(raw_q, _resolve_floating_parent(camera_view))

    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    process_scalar_args(struct_ref, q, cast(ScalarArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q


def render_implicit_surface_raw_color(
    name: str,
    func: Callable,
    func_color: Callable,
    mode: Literal["fixed_step", "sphere_march"] | str,
    camera_view: Any = None,
    **option_args: Unpack[ImplicitColorRenderArgs],
) -> RawColorRenderImageQuantity:
    # prep args
    mode_str = to_enum(psb.ImplicitRenderMode, mode)
    opts = psb.ImplicitRenderOpts()
    opts = process_implicit_render_args(opts, option_args)

    if camera_view is None:
        struct_ref = psb.get_global_floating_quantity_structure()
        cam = None
    else:
        struct_ref = camera_view
        cam = camera_view.bound_instance

    raw_q = psb.render_implicit_surface_raw_color_batch(name, func, func_color, mode_str, opts, cam)
    q = RawColorRenderImageQuantity(raw_q, _resolve_floating_parent(camera_view))

    process_quantity_args(struct_ref, q, cast(QuantityArgsBase, option_args))
    process_render_image_args(struct_ref, q, cast(RenderImageArgsBase, option_args))
    process_color_args(struct_ref, q, cast(ColorArgsBase, option_args))
    check_all_args_processed(struct_ref, q, option_args)
    return q
