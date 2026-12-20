from typing import Literal, overload, cast, Any

import sys
import polyscope_bindings as psb

from polyscope.core import glm3
from polyscope.device_interop import get_device_array_info
from polyscope.enums import to_enum, from_enum
from polyscope.floating_quantities import IntegerLabelQuantity
from polyscope.managed_buffer import ManagedBuffer
from polyscope.quantity import ScalarQuantity, ColorQuantity, VectorQuantity, _register_quantity_type
from polyscope.structure import Structure, _register_structure_type
from polyscope.common import (
    as_numpy_array,
    as_validated_array,
    validate_input,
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
from numpy.typing import ArrayLike

if sys.version_info >= (3, 11):
    from typing import Unpack
else:
    from typing_extensions import Unpack


class CurveNetworkScalarQuantity(ScalarQuantity):
    pass


class CurveNetworkColorQuantity(ColorQuantity):
    pass


class CurveNetworkVectorQuantity(VectorQuantity):
    pass


_register_quantity_type(psb.CurveNetworkNodeScalarQuantity, CurveNetworkScalarQuantity)
_register_quantity_type(psb.CurveNetworkEdgeScalarQuantity, CurveNetworkScalarQuantity)
_register_quantity_type(psb.CurveNetworkNodeColorQuantity, CurveNetworkColorQuantity)
_register_quantity_type(psb.CurveNetworkEdgeColorQuantity, CurveNetworkColorQuantity)
_register_quantity_type(psb.CurveNetworkNodeVectorQuantity, CurveNetworkVectorQuantity)
_register_quantity_type(psb.CurveNetworkEdgeVectorQuantity, CurveNetworkVectorQuantity)


class CurveNetwork(Structure):
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope

    bound_instance: psb.CurveNetwork

    @overload
    def __init__(
        self, name: str, nodes: ArrayLike, edges: ArrayLike | Literal["line", "loop", "segments"] | str
    ) -> None: ...

    @overload
    def __init__(self, *, instance: psb.CurveNetwork) -> None: ...

    # End users should not call this constrctor, use register_curve_network instead
    def __init__(
        self,
        name: str | None = None,
        nodes: ArrayLike | None = None,
        edges: ArrayLike | Literal["line", "loop", "segments"] | str | None = None,
        instance: psb.CurveNetwork | None = None,
    ) -> None:
        super().__init__()

        if instance is not None:
            # Wrap an existing instance
            self.bound_instance = instance

        else:
            assert name is not None
            assert nodes is not None
            assert edges is not None

            nodes_arr = as_validated_array(nodes, (None, (2, 3)), name="nodes")

            if isinstance(edges, str):
                # Special case: edges as a string key

                if edges not in ["line", "loop", "segments"]:
                    raise ValueError(
                        "bad edges setting, must either be numpy array, or must be in ['line', 'loop', 'segments'], got "
                        + str(edges)
                    )

                if nodes_arr.shape[1] == 3:
                    if edges == "line":
                        self.bound_instance = psb.register_curve_network_line(name, nodes_arr)
                    elif edges == "loop":
                        self.bound_instance = psb.register_curve_network_loop(name, nodes_arr)
                    elif edges == "segments":
                        self.bound_instance = psb.register_curve_network_segments(name, nodes_arr)
                else:
                    if edges == "line":
                        self.bound_instance = psb.register_curve_network_line2D(name, nodes_arr)
                    elif edges == "loop":
                        self.bound_instance = psb.register_curve_network_loop2D(name, nodes_arr)
                    elif edges == "segments":
                        self.bound_instance = psb.register_curve_network_segments2D(name, nodes_arr)
            else:
                # Common case: process edges as numpy array
                edges_arr = as_validated_array(edges, (None, 2), name="edges")

                if nodes_arr.shape[1] == 3:
                    self.bound_instance = psb.register_curve_network(name, nodes_arr, edges_arr)
                else:
                    self.bound_instance = psb.register_curve_network2D(name, nodes_arr, edges_arr)

    def n_nodes(self) -> int:
        return self.bound_instance.n_nodes()

    def n_edges(self) -> int:
        return self.bound_instance.n_edges()

    # Update
    @property
    def node_positions(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.node_positions)

    @property
    def edge_inds(self) -> ManagedBuffer:
        return ManagedBuffer(self.bound_instance.edge_inds)

    def update_node_positions(self, nodes: ArrayLike) -> None:
        """
        Update node positions from a numpy-like or CUDA-resident array. Node count must stay the same
        (use `update_curve_network()` to change node or edge counts).
        """
        is_gpu = validate_input(
            nodes,
            (self.n_nodes(), (2, 3)),
            device_shape=(None, 3),
            name="nodes",
            hint="Use update_curve_network() to change node or edge counts.",
        )
        if is_gpu:
            self.node_positions.update_data_from_device(nodes, require_same_size=True)
        else:
            nodes_arr = as_numpy_array(nodes, dtype=np.float32)
            if nodes_arr.shape[1] == 3:
                self.bound_instance.update_node_positions(nodes_arr)
            else:
                self.bound_instance.update_node_positions2D(nodes_arr)

    def update_curve_network(
        self, nodes: ArrayLike, edges: ArrayLike | Literal["line", "loop", "segments"] | str
    ) -> None:
        """Update nodes and edges from numpy-like or CUDA-resident arrays (or 'line'/'loop'/'segments'); counts may change."""
        preset_funcs = {
            "line": self.bound_instance.set_edges_line,
            "loop": self.bound_instance.set_edges_loop,
            "segments": self.bound_instance.set_edges_segments,
        }

        if isinstance(edges, str) and edges not in preset_funcs:
            raise ValueError(
                "bad edges setting, must either be an array or one of ['line', 'loop', 'segments'], got " + str(edges)
            )

        nodes_gpu = validate_input(nodes, (None, (2, 3)), device_shape=(None, 3), name="nodes")
        if isinstance(edges, str) and edges == "segments":
            n_shape = (
                get_device_array_info(nodes)[1]
                if nodes_gpu
                else (tuple(nodes.shape) if hasattr(nodes, "shape") else as_numpy_array(nodes).shape)
            )
            if n_shape[0] % 2 != 0:
                raise ValueError("curve network 'segments' mode requires an even number of nodes")
        edges_gpu = False if isinstance(edges, str) else validate_input(edges, (None, 2), name="edges")

        # 1. Update node_positions (3D GPU fast path, else host 2D/3D)
        if nodes_gpu:
            self.node_positions.update_data_from_device(nodes)
        else:
            nodes_arr = as_numpy_array(nodes, dtype=np.float32)
            if nodes_arr.shape[1] == 2:
                nodes_arr = np.column_stack((nodes_arr, np.zeros(nodes_arr.shape[0], dtype=np.float32)))
            self.node_positions.update_data_from_host(nodes_arr)

        # 2. Update edge_inds (preset via transform feedback, GPU fast path, or host)
        if isinstance(edges, str):
            preset_funcs[edges]()
        elif edges_gpu:
            self.edge_inds.update_data_from_device(edges)
        else:
            edges_arr = as_numpy_array(edges, dtype=np.int32)
            if edges_arr.size > 0 and (edges_arr.min() < 0 or edges_arr.max() >= self.n_nodes()):
                raise ValueError(f"curve network edge index out of bounds for {self.n_nodes()} nodes")
            self.edge_inds.update_data_from_host(edges_arr.astype(np.uint32, copy=False))

    def reserve_curve_network_capacity(self, n_nodes: int, n_edges: int) -> None:
        """
        Reserve capacity so that future calls to update_curve_network() do not reallocate. This does not
        change the current node/edge counts, and is optional (otherwise amortized doubling will be used).
        """
        self.bound_instance.reserve_curve_network_capacity(n_nodes, n_edges)

    # Custom radius quantity
    def set_node_radius_quantity(self, quantity_name: str, autoscale=True) -> None:
        self.bound_instance.set_node_radius_quantity(quantity_name, autoscale)

    def clear_node_radius_quantity(self) -> None:
        self.bound_instance.clear_node_radius_quantity()

    def set_edge_radius_quantity(self, quantity_name: str, autoscale=True) -> None:
        self.bound_instance.set_edge_radius_quantity(quantity_name, autoscale)

    def clear_edge_radius_quantity(self) -> None:
        self.bound_instance.clear_edge_radius_quantity()

    ## Options

    # Radius
    def set_radius(self, rad: float, relative: bool = True) -> None:
        self.bound_instance.set_radius(rad, relative)

    def get_radius(self) -> float:
        return self.bound_instance.get_radius()

    # Color
    def set_color(self, val: ArrayLike) -> None:
        self.bound_instance.set_color(glm3(val))

    def get_color(self) -> tuple[float, float, float]:
        return self.bound_instance.get_color().as_tuple()

    # Material
    def set_material(self, mat: str) -> None:
        self.bound_instance.set_material(mat)

    def get_material(self) -> str:
        return self.bound_instance.get_material()

    # Picking
    def append_pick_data(self, pick_result):
        struct_result = self.bound_instance.interpret_pick_result(pick_result.raw_result)
        pick_result.structure_data["element_type"] = from_enum(struct_result.element_type)
        pick_result.structure_data["index"] = struct_result.index
        pick_result.structure_data["t_edge"] = struct_result.t_edge

    ## Index labels

    def add_node_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every node with its index, as an integer label quantity attached to this curve network."""
        q = IntegerLabelQuantity(self.bound_instance.add_node_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    def add_edge_index_labels(self, name: str | None = None, **option_args: Any) -> IntegerLabelQuantity:
        """Label every edge with its index, at the edge centers, as an integer label quantity attached to this curve network."""
        q = IntegerLabelQuantity(self.bound_instance.add_edge_index_labels(name), self)
        process_integer_label_args(self, q, option_args)
        return q

    ## Quantities

    # Scalar
    def add_scalar_quantity(
        self,
        name: str,
        values: ArrayLike,
        defined_on: Literal["nodes", "edges"] | str = "nodes",
        datatype: Literal["standard", "symmetric", "magnitude", "categorical"] | str = "standard",
        **scalar_args: Unpack[ScalarQuantityArgs],
    ) -> CurveNetworkScalarQuantity:
        if defined_on == "nodes":
            values_arr = as_validated_array(values, (self.n_nodes(),), name="values")
            raw_q = self.bound_instance.add_node_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
        elif defined_on == "edges":
            values_arr = as_validated_array(values, (self.n_edges(),), name="values")
            raw_q = self.bound_instance.add_edge_scalar_quantity(name, values_arr, to_enum(psb.DataType, datatype))
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['nodes', 'edges']".format(defined_on))

        q = CurveNetworkScalarQuantity(raw_q, self)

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
        defined_on: Literal["nodes", "edges"] | str = "nodes",
        **color_args: Unpack[ColorQuantityArgs],
    ) -> CurveNetworkColorQuantity:
        if defined_on == "nodes":
            values_arr = as_validated_array(values, (self.n_nodes(), 3), name="values")
            raw_q = self.bound_instance.add_node_color_quantity(name, values_arr)
        elif defined_on == "edges":
            values_arr = as_validated_array(values, (self.n_edges(), 3), name="values")
            raw_q = self.bound_instance.add_edge_color_quantity(name, values_arr)
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['nodes', 'edges']".format(defined_on))

        q = CurveNetworkColorQuantity(raw_q, self)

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
        defined_on: Literal["nodes", "edges"] | str = "nodes",
        vectortype: Literal["standard", "ambient"] | str = "standard",
        **vector_args: Unpack[VectorQuantityArgs],
    ) -> CurveNetworkVectorQuantity:
        vec_type = to_enum(psb.VectorType, vectortype)
        if defined_on == "nodes":
            values_arr = as_validated_array(values, (self.n_nodes(), (2, 3)), name="values")
            if values_arr.shape[1] == 2:
                raw_q = self.bound_instance.add_node_vector_quantity2D(name, values_arr, vec_type)
            else:
                raw_q = self.bound_instance.add_node_vector_quantity(name, values_arr, vec_type)
        elif defined_on == "edges":
            values_arr = as_validated_array(values, (self.n_edges(), (2, 3)), name="values")
            if values_arr.shape[1] == 2:
                raw_q = self.bound_instance.add_edge_vector_quantity2D(name, values_arr, vec_type)
            else:
                raw_q = self.bound_instance.add_edge_vector_quantity(name, values_arr, vec_type)
        else:
            raise ValueError("bad `defined_on` value {}, should be one of ['nodes', 'edges']".format(defined_on))

        q = CurveNetworkVectorQuantity(raw_q, self)

        # process and act on additional arguments
        # note: each step modifies the args dict and removes processed args
        process_quantity_args(self, q, cast(QuantityArgsBase, vector_args))
        process_vector_args(self, q, cast(VectorArgsBase, vector_args))
        check_all_args_processed(self, q, vector_args)
        return q


def register_curve_network(
    name: str,
    nodes: ArrayLike,
    edges: ArrayLike | Literal["line", "loop", "segments"] | str,
    enabled: bool | None = None,
    radius: float | None = None,
    color: ArrayLike | None = None,
    material: str | None = None,
    transparency: float | None = None,
):
    """Register a new curve network"""

    if not psb.is_initialized():
        raise RuntimeError("Polyscope has not been initialized")

    p = CurveNetwork(name, nodes, edges)

    # == Apply options
    if enabled is not None:
        p.set_enabled(enabled)
    if radius is not None:
        p.set_radius(radius)
    if color is not None:
        p.set_color(color)
    if material is not None:
        p.set_material(material)
    if transparency is not None:
        p.set_transparency(transparency)

    return p


def remove_curve_network(name: str, error_if_absent: bool = True) -> None:
    """Remove a curve network by name"""
    psb.remove_curve_network(name, error_if_absent)


def get_curve_network(name: str) -> CurveNetwork:
    """Get curve network by name"""
    if not has_curve_network(name):
        raise ValueError("no curve network with name " + str(name))

    raw = psb.get_curve_network(name)

    # Wrap the instance
    return CurveNetwork(instance=raw)


def has_curve_network(name: str) -> bool:
    """Check if a curve network exists by name"""
    return psb.has_curve_network(name)


_register_structure_type(psb.CurveNetwork, "Curve Network", lambda inst: CurveNetwork(instance=inst))
