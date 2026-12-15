from typing import Any, Literal, TYPE_CHECKING

import numpy as np
from numpy.typing import ArrayLike

import polyscope_bindings as psb

from polyscope.common import as_numpy_array
from polyscope.core import glm2, glm3
from polyscope.device_interop import get_device_array_info, use_device_interop_for
from polyscope.enums import to_enum, from_enum
from polyscope.managed_buffer import ManagedBuffer

if TYPE_CHECKING:
    from polyscope.structure import Structure


# Base class for common properties and methods on quantities
class Quantity:
    # This class wraps a _reference_ to the underlying C++ quantity object, whose lifetime is managed by Polyscope.
    bound_instance: Any
    parent: "Structure"

    def __init__(self, instance: Any, parent: "Structure") -> None:
        self.bound_instance = instance
        self.parent = parent

    def get_name(self) -> str:
        """Get the quantity name"""
        return self.bound_instance.get_name()

    def remove(self) -> None:
        """Remove this quantity from its parent structure"""
        self.parent.remove_quantity(self.get_name())

    def set_enabled(self, val: bool = True) -> None:
        self.bound_instance.set_enabled(val)

    def is_enabled(self) -> bool:
        return self.bound_instance.is_enabled()

    def get_buffer(self, buffer_name: str) -> ManagedBuffer:
        return self.parent.get_quantity_buffer(self.get_name(), buffer_name)


class ScalarQuantity(Quantity):
    def __init__(self, instance: Any, parent: "Structure") -> None:
        super().__init__(instance, parent)

    @property
    def values(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.values)

    def update_data(self, values: ArrayLike) -> None:
        """Update scalar values from a numpy-like or CUDA-resident array."""
        if use_device_interop_for(values):
            self.values.update_data_from_device(values)
        else:
            arr = as_numpy_array(values, dtype=np.float32)
            if arr.ndim != 1:
                raise ValueError("scalar quantity values should have shape (N,); got " + str(arr.shape))
            self.bound_instance.update_data(arr)

    def reserve_capacity(self, n: int) -> None:
        """
        Reserve capacity so that future calls to update_data() do not reallocate. This does not
        change the current data size, and is optional (otherwise amortized doubling will be used).
        """
        if not hasattr(self.bound_instance, "reserve_capacity"):
            raise RuntimeError(f"scalar quantity '{self.get_name()}' does not support dynamic size updates")
        self.bound_instance.reserve_capacity(n)

    ## Visualization options

    def set_color_map(self, val: str) -> None:
        self.bound_instance.set_color_map(val)

    def get_color_map(self) -> str:
        return self.bound_instance.get_color_map()

    def set_map_range(self, val: tuple[float, float]) -> None:
        self.bound_instance.set_map_range((float(val[0]), float(val[1])))

    def get_map_range(self) -> tuple[float, float]:
        return tuple(self.bound_instance.get_map_range())

    def reset_map_range(self) -> None:
        self.bound_instance.reset_map_range()

    def get_data_range(self) -> tuple[float, float]:
        return tuple(self.bound_instance.get_data_range())

    def set_onscreen_colorbar_enabled(self, val: bool) -> None:
        self.bound_instance.set_onscreen_colorbar_enabled(val)

    def get_onscreen_colorbar_enabled(self) -> bool:
        return self.bound_instance.get_onscreen_colorbar_enabled()

    def set_onscreen_colorbar_location(self, val: ArrayLike) -> None:
        self.bound_instance.set_onscreen_colorbar_location(glm2(val))

    def get_onscreen_colorbar_location(self) -> tuple[float, float]:
        return self.bound_instance.get_onscreen_colorbar_location().as_tuple()

    def export_colorbar_to_svg(self, filename: str) -> None:
        self.bound_instance.export_colorbar_to_svg(filename)

    def set_isolines_enabled(self, val: bool) -> None:
        self.bound_instance.set_isolines_enabled(val)

    def get_isolines_enabled(self) -> bool:
        return self.bound_instance.get_isolines_enabled()

    def set_isoline_style(self, val: Literal["stripe", "contour"] | str) -> None:
        self.bound_instance.set_isoline_style(to_enum(psb.IsolineStyle, val))

    def get_isoline_style(self) -> str:
        return from_enum(self.bound_instance.get_isoline_style())

    def set_isoline_period(self, val: float, relative: bool = False) -> None:
        self.bound_instance.set_isoline_period(val, relative)

    def get_isoline_period(self) -> float:
        return self.bound_instance.get_isoline_period()

    # deprecated alias for isoline_period
    def set_isoline_width(self, val: float, relative: bool = False) -> None:
        self.bound_instance.set_isoline_width(val, relative)

    def get_isoline_width(self) -> float:
        return self.bound_instance.get_isoline_width()

    def set_isoline_darkness(self, val: float) -> None:
        self.bound_instance.set_isoline_darkness(val)

    def get_isoline_darkness(self) -> float:
        return self.bound_instance.get_isoline_darkness()

    def set_isoline_contour_thickness(self, val: float) -> None:
        self.bound_instance.set_isoline_contour_thickness(val)

    def get_isoline_contour_thickness(self) -> float:
        return self.bound_instance.get_isoline_contour_thickness()


class ColorQuantity(Quantity):
    def __init__(self, instance: Any, parent: "Structure") -> None:
        super().__init__(instance, parent)

    @property
    def colors(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.colors)

    def update_data(self, values: ArrayLike) -> None:
        """Update color values from a numpy-like or CUDA-resident array."""
        if use_device_interop_for(values):
            self.colors.update_data_from_device(values)
        elif hasattr(self.bound_instance, "update_data"):
            arr = as_numpy_array(values, dtype=np.float32)
            if arr.ndim != 2 or arr.shape[1] != 3:
                raise ValueError("color quantity values should have shape (N, 3); got " + str(arr.shape))
            self.bound_instance.update_data(arr)
        else:
            self.colors.update_data_from_host(values)

    def reserve_capacity(self, n: int) -> None:
        """
        Reserve capacity so that future calls to update_data() do not reallocate. This does not
        change the current data size, and is optional (otherwise amortized doubling will be used).
        """
        if not hasattr(self.bound_instance, "reserve_capacity"):
            raise RuntimeError(f"color quantity '{self.get_name()}' does not support dynamic size updates")
        self.bound_instance.reserve_capacity(n)


class VectorQuantity(Quantity):
    def __init__(self, instance: Any, parent: "Structure") -> None:
        super().__init__(instance, parent)

    @property
    def values(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.values)

    def update_data(self, values: ArrayLike) -> None:
        """Update vector values from a numpy-like or CUDA-resident array."""
        if use_device_interop_for(values):
            _, arr_shape, _, _ = get_device_array_info(values)
            is_2d_for_3d_vec = (
                hasattr(self.bound_instance, "update_data_2d")
                and arr_shape is not None
                and len(arr_shape) == 2
                and arr_shape[1] == 2
            )
            if not is_2d_for_3d_vec:
                self.values.update_data_from_device(values)
                return

        arr = as_numpy_array(values, dtype=np.float32)
        if arr.ndim != 2 or arr.shape[1] not in (2, 3):
            raise ValueError("vector quantity values should have shape (N, 2) or (N, 3); got " + str(arr.shape))
        if arr.shape[1] == 2 and hasattr(self.bound_instance, "update_data_2d"):
            self.bound_instance.update_data_2d(arr)
        else:
            self.bound_instance.update_data(arr)

    def reserve_capacity(self, n: int) -> None:
        """
        Reserve capacity so that future calls to update_data() do not reallocate. This does not
        change the current data size, and is optional (otherwise amortized doubling will be used).
        """
        if not hasattr(self.bound_instance, "reserve_capacity"):
            raise RuntimeError(f"vector quantity '{self.get_name()}' does not support dynamic size updates")
        self.bound_instance.reserve_capacity(n)

    ## Visualization options

    def set_length(self, val: float, relative: bool = True) -> None:
        self.bound_instance.set_length(val, relative)

    def get_length(self) -> float:
        return self.bound_instance.get_length()

    def set_length_range(self, val: float) -> None:
        self.bound_instance.set_length_range(val)

    def get_length_range(self) -> float:
        return self.bound_instance.get_length_range()

    def set_radius(self, val: float, relative: bool = True) -> None:
        self.bound_instance.set_radius(val, relative)

    def get_radius(self) -> float:
        return self.bound_instance.get_radius()

    def set_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_color(glm3(val))

    def get_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_color().as_tuple()

    def set_material(self, mat: str) -> None:
        self.bound_instance.set_material(mat)

    def get_material(self) -> str:
        return self.bound_instance.get_material()


class ParameterizationQuantity(Quantity):
    def __init__(self, instance: Any, parent: "Structure") -> None:
        super().__init__(instance, parent)

    @property
    def coords(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.coords)

    def update_data(self, values: ArrayLike) -> None:
        """Update parameterization coordinates from a numpy-like or CUDA-resident array."""
        if use_device_interop_for(values):
            self.coords.update_data_from_device(values)
        else:
            arr = as_numpy_array(values, dtype=np.float32)
            if arr.ndim != 2 or arr.shape[1] != 2:
                raise ValueError("parameterization quantity values should have shape (N, 2); got " + str(arr.shape))
            self.bound_instance.update_coords(arr)

    def reserve_capacity(self, n: int) -> None:
        """
        Reserve capacity so that future calls to update_data() do not reallocate. This does not
        change the current data size, and is optional (otherwise amortized doubling will be used).
        """
        if not hasattr(self.bound_instance, "reserve_capacity"):
            raise RuntimeError(f"parameterization quantity '{self.get_name()}' does not support dynamic size updates")
        self.bound_instance.reserve_capacity(n)

    ## Visualization options

    def set_style(
        self,
        val: Literal["checker", "grid", "local_check", "local_rad", "checker_islands"] | str,
    ) -> None:
        self.bound_instance.set_style(to_enum(psb.ParamVizStyle, val))

    def get_style(self) -> str:
        return from_enum(self.bound_instance.get_style())

    def set_grid_colors(self, colors: tuple[ArrayLike, ArrayLike]) -> None:
        self.bound_instance.set_grid_colors((glm3(colors[0]), glm3(colors[1])))

    def get_grid_colors(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        c0, c1 = self.bound_instance.get_grid_colors()
        return (c0.as_tuple(), c1.as_tuple())

    def set_checker_colors(self, colors: tuple[ArrayLike, ArrayLike]) -> None:
        self.bound_instance.set_checker_colors((glm3(colors[0]), glm3(colors[1])))

    def get_checker_colors(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        c0, c1 = self.bound_instance.get_checker_colors()
        return (c0.as_tuple(), c1.as_tuple())

    def set_checker_size(self, val: float) -> None:
        self.bound_instance.set_checker_size(val)

    def get_checker_size(self) -> float:
        return self.bound_instance.get_checker_size()

    def set_color_map(self, val: str) -> None:
        self.bound_instance.set_color_map(val)

    def get_color_map(self) -> str:
        return self.bound_instance.get_color_map()


### Quantity type registry

# Maps a concrete bound C++ quantity class (e.g. psb.SurfaceVertexScalarQuantity) to its Python wrapper class.
# Each structure / floating-quantity module registers its own entries so Structure.get_quantity() returns the
# right concrete Python subclass automatically.
_quantity_wrapper_registry: dict[type, type[Quantity]] = {}


def _register_quantity_type(bound_cls: type, wrapper_cls: type[Quantity]) -> None:
    _quantity_wrapper_registry[bound_cls] = wrapper_cls


def _wrap_quantity(bound_q: Any, parent: "Structure") -> Quantity:
    wrapper_cls = _quantity_wrapper_registry.get(type(bound_q), Quantity)
    return wrapper_cls(bound_q, parent)
