from collections.abc import Mapping
from typing import Any, Callable

import numpy as np
import polyscope_bindings as psb

from polyscope import device_interop_cuda as _cuda_interop

#############################################################################
### Backend-agnostic GPU <-> OpenGL device interop interface
#############################################################################

# On-device interoperability directly copies data from GPU arrays into Polyscope's
# OpenGL buffers/textures without a CPU roundtrip.
#
# By default, Polyscope uses the zero-dependency CUDA Driver API + DLPack backend
# implemented in `polyscope.device_interop_cuda`. Advanced users, those with unusual
# linking/platform requirements, or those supporting non-CUDA backends like ROCm/HIP
# can override the callback table via `set_device_interop_funcs()`.


device_interop_funcs: Mapping[str, Callable] | None = None
_device_interop_available: bool | None = None


def reset_device_interop_cache() -> None:
    """Clear the cached GPU interop availability check (e.g. on shutdown or interop backend change)."""
    global _device_interop_available
    _device_interop_available = None


def is_device_array(arr: Any) -> bool:
    """Return True if arr is a GPU device array (delegates to custom backend if set, else CUDA/DLPack)."""
    if device_interop_funcs is not None and "is_device_array" in device_interop_funcs:
        return bool(device_interop_funcs["is_device_array"](arr))
    return _cuda_interop.default_is_device_array(arr)


def copy_device_array_to_host(arr: Any) -> np.ndarray:
    """Copy a GPU device array to a NumPy host array (delegates to custom backend if set, else CUDA)."""
    if device_interop_funcs is not None and "copy_to_host" in device_interop_funcs:
        return np.asarray(device_interop_funcs["copy_to_host"](arr))
    return _cuda_interop.default_copy_device_array_to_host(arr)


def _probe_device_interop() -> bool:
    """
    Verify that direct GPU-to-OpenGL interop works on the active backend by registering and
    immediately unregistering a tiny temporary OpenGL attribute buffer. On RuntimeError, emits
    a warning and returns False.
    """
    try:
        ensure_device_interop_funcs_resolve()
        assert device_interop_funcs is not None
        funcs = device_interop_funcs

        def _test_register(native_id: int) -> None:
            handle = funcs["register_gl_buffer"](native_id)
            funcs["unregister_resource"](handle)

        psb.with_temp_render_attribute_buffer_ID(_test_register)
        return True
    except RuntimeError as exc:
        psb.warning("Direct GPU interop failed; falling back to CPU copy.", str(exc))
        return False


def can_use_device_interop() -> bool:
    """Return True if direct GPU-to-OpenGL interop is available on the active backend (cached)."""
    global _device_interop_available
    if _device_interop_available is not None:
        return _device_interop_available

    if psb.get_render_engine_backend_name() not in ("openGL3_glfw", "openGL3_egl"):
        _device_interop_available = False
    else:
        _device_interop_available = _probe_device_interop()
    return _device_interop_available


def use_device_interop_for(arr: Any) -> bool:
    """Return True if arr should be uploaded directly via GPU-to-OpenGL interop."""
    return is_device_array(arr) and can_use_device_interop()


def _unpack_array_ptr_result(
    result: tuple[Any, ...],
) -> tuple[Any, tuple[int, ...], np.dtype, int, Any]:
    """Unpack get_array_ptr() result: accepts either (ptr, shape, dtype, nbytes) or (..., owner)."""
    if len(result) == 5:
        return result[0], result[1], result[2], result[3], result[4]
    return result[0], result[1], result[2], result[3], None


def get_device_array_info(arr: Any) -> tuple[Any, tuple[int, ...], np.dtype, int]:
    """Return (data_ptr, shape, dtype, n_bytes) for a device array using the active interop callbacks."""
    ensure_device_interop_funcs_resolve()
    assert device_interop_funcs is not None
    ptr, shape, dtype, nbytes, _owner = _unpack_array_ptr_result(device_interop_funcs["get_array_ptr"](arr))
    return ptr, shape, dtype, nbytes


def ensure_device_interop_funcs_resolve() -> None:
    if device_interop_funcs is not None:
        return
    check_device_module_availibility()
    resolve_default_device_interop_funcs()


def set_device_interop_funcs(func_dict: Mapping[str, Callable] | None) -> None:
    global device_interop_funcs
    device_interop_funcs = func_dict
    reset_device_interop_cache()


def resolve_default_device_interop_funcs() -> None:
    global device_interop_funcs
    device_interop_funcs = _cuda_interop.build_cuda_device_interop_funcs()


#############################################################################
### Mapped buffer interop interface
#############################################################################


def check_device_module_availibility() -> None:
    supported_backends = ["openGL3_glfw", "openGL3_egl"]
    backend = psb.get_render_engine_backend_name()
    if backend not in supported_backends:
        raise ValueError(
            f"This Polyscope functionality is not supported by the current rendering backend ({backend}). "
            f"Supported backends: {','.join(supported_backends)}."
        )


class CUDAOpenGLMappedAttributeBuffer:
    gl_attribute_native_id: int
    buffer_type: Any
    resource_handle: Any
    cuda_buffer_ptr: Any
    cuda_buffer_size: int
    finished_init: bool

    def __init__(self, gl_attribute_native_id: int, buffer_type: Any) -> None:
        self.gl_attribute_native_id = gl_attribute_native_id
        self.buffer_type = buffer_type
        self.resource_handle = None
        self.cuda_buffer_ptr = None
        self.cuda_buffer_size = -1
        self.finished_init = False

        ensure_device_interop_funcs_resolve()
        assert device_interop_funcs is not None

        if self.buffer_type != psb.DeviceBufferType.attribute:
            raise ValueError("device buffer type should be attribute")

        self.resource_handle = device_interop_funcs["register_gl_buffer"](self.gl_attribute_native_id)
        self.finished_init = True

    def cleanup(self) -> None:
        if self.finished_init and psb.is_initialized():
            # Don't bother trying to unregister if Polyscope is not initialized.
            # This usually happens during shutdown, if Polyscope gets shutdown first the OpenGL context
            # is invalidated, and this would throw an error. Better to silently skip it.
            self.unregister()

    def unregister(self) -> None:
        assert device_interop_funcs is not None
        self.unmap()
        device_interop_funcs["unregister_resource"](self.resource_handle)

    def map(self) -> None:
        """Fetch a memory pointer to the buffer and store it in member variables."""
        assert device_interop_funcs is not None

        if self.cuda_buffer_ptr is not None:
            return

        self.cuda_buffer_ptr, self.cuda_buffer_size = device_interop_funcs["map_resource_and_get_pointer"](
            self.resource_handle
        )

    def unmap(self) -> None:
        if not hasattr(self, "cuda_buffer_ptr") or self.cuda_buffer_ptr is None:
            return
        assert device_interop_funcs is not None

        device_interop_funcs["unmap_resource"](self.resource_handle)

        self.cuda_buffer_ptr = None
        self.cuda_buffer_size = -1

    def set_data_from_array(
        self, arr: Any, buffer_size_in_bytes: int | None = None, expected_shape: Any = None, expected_dtype: Any = None
    ) -> None:
        assert device_interop_funcs is not None
        self.map()
        try:
            arr_ptr, arr_shape, arr_dtype, arr_nbytes, _owner = _unpack_array_ptr_result(
                device_interop_funcs["get_array_ptr"](arr)
            )

            copy_nbytes = buffer_size_in_bytes if buffer_size_in_bytes is not None else self.cuda_buffer_size

            if arr_nbytes != copy_nbytes:
                raise ValueError(
                    f"Mapped buffer write has wrong size, expected {copy_nbytes} bytes but got {arr_nbytes} bytes. "
                    "Could it be the wrong size/shape or wrong dtype?"
                )
            if copy_nbytes > self.cuda_buffer_size:
                raise ValueError(
                    f"Mapped buffer write ({copy_nbytes} bytes) exceeds allocated GPU buffer capacity "
                    f"({self.cuda_buffer_size} bytes)."
                )

            if copy_nbytes > 0:
                device_interop_funcs["memcpy"](self.cuda_buffer_ptr, arr_ptr, copy_nbytes)
        finally:
            self.unmap()


class CUDAOpenGLMappedTextureBuffer:
    gl_attribute_native_id: int
    buffer_type: Any
    resource_handle: Any
    cuda_buffer_array: Any
    finished_init: bool

    def __init__(self, gl_attribute_native_id: int, buffer_type: Any) -> None:
        self.gl_attribute_native_id = gl_attribute_native_id
        self.buffer_type = buffer_type
        self.resource_handle = None
        self.cuda_buffer_array = None  # NOTE: 'array' has a special CUDA meaning here relating to texture memory
        self.finished_init = False

        ensure_device_interop_funcs_resolve()
        assert device_interop_funcs is not None

        if self.buffer_type == psb.DeviceBufferType.attribute:
            raise ValueError("type should be texture*")
        elif self.buffer_type == psb.DeviceBufferType.texture1d:
            raise ValueError("1d texture writes are not supported")
        elif self.buffer_type == psb.DeviceBufferType.texture2d:
            self.resource_handle = device_interop_funcs["register_gl_image_2d"](self.gl_attribute_native_id)
        elif self.buffer_type == psb.DeviceBufferType.texture3d:
            self.resource_handle = device_interop_funcs["register_gl_image_3d"](self.gl_attribute_native_id)

        self.finished_init = True

    def cleanup(self) -> None:
        if self.finished_init and psb.is_initialized():
            self.unregister()

    def unregister(self) -> None:
        assert device_interop_funcs is not None
        self.unmap()
        device_interop_funcs["unregister_resource"](self.resource_handle)

    def map(self) -> None:
        if self.cuda_buffer_array is not None:
            return
        assert device_interop_funcs is not None

        self.cuda_buffer_array = device_interop_funcs["map_resource_and_get_array"](self.resource_handle)

    def unmap(self) -> None:
        if not hasattr(self, "cuda_buffer_array") or self.cuda_buffer_array is None:
            return
        assert device_interop_funcs is not None

        device_interop_funcs["unmap_resource"](self.resource_handle)

        self.cuda_buffer_array = None

    def set_data_from_array(self, arr: Any, texture_dims: tuple[int, ...], entry_size_in_bytes: int) -> None:
        assert device_interop_funcs is not None
        self.map()
        try:
            extent_tup = None
            if self.buffer_type == psb.DeviceBufferType.texture3d and "get_array_info_3d" in device_interop_funcs:
                extent_tup = device_interop_funcs["get_array_info_3d"](self.cuda_buffer_array)
            elif self.buffer_type == psb.DeviceBufferType.texture2d and "get_array_info" in device_interop_funcs:
                extent_tup = device_interop_funcs["get_array_info"](self.cuda_buffer_array)

            arr_ptr, arr_shape, arr_dtype, arr_nbytes, _owner = _unpack_array_ptr_result(
                device_interop_funcs["get_array_ptr"](arr)
            )

            if self.buffer_type in (psb.DeviceBufferType.texture2d, psb.DeviceBufferType.texture3d):
                is_3d = self.buffer_type == psb.DeviceBufferType.texture3d

                if extent_tup is not None:
                    desc, extent, _flags = extent_tup
                    dst_buff_bytes_per = (desc.x + desc.y + desc.z + desc.w) // 8

                    if extent.width != texture_dims[0]:
                        raise ValueError(f"Mapped buffer width mismatch, {extent.width} vs. {texture_dims[0]}.")
                    if extent.height != texture_dims[1]:
                        raise ValueError(f"Mapped buffer height mismatch, {extent.height} vs. {texture_dims[1]}.")
                    if extent.depth != texture_dims[2]:
                        raise ValueError(f"Mapped buffer depth mismatch, {extent.depth} vs. {texture_dims[2]}.")
                    if dst_buff_bytes_per != entry_size_in_bytes:
                        raise ValueError(
                            f"Mapped buffer entry byte size mismatch, {dst_buff_bytes_per} vs. {entry_size_in_bytes}."
                        )

                    expected_texels = extent.width * extent.height * (extent.depth if is_3d else 1)
                    expected_bytes = expected_texels * dst_buff_bytes_per
                    if arr_nbytes != expected_bytes:
                        raise ValueError(
                            f"Mapped buffer write has wrong size, expected {expected_bytes} bytes but got "
                            f"{arr_nbytes} bytes. Could it be the wrong size/shape or wrong dtype?"
                        )

                if is_3d:
                    device_interop_funcs["memcpy_3d"](
                        self.cuda_buffer_array,
                        arr_ptr,
                        texture_dims[0] * entry_size_in_bytes,
                        texture_dims[1],
                        texture_dims[2],
                    )
                else:
                    device_interop_funcs["memcpy_2d"](
                        self.cuda_buffer_array,
                        arr_ptr,
                        texture_dims[0] * entry_size_in_bytes,
                        texture_dims[1],
                    )
            else:
                raise ValueError("not implemented")
        finally:
            self.unmap()
