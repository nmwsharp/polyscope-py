import atexit
from typing import Any

import polyscope_bindings as psb

import numpy as np

from polyscope.common import as_numpy_array
from polyscope.device_interop import (
    CUDAOpenGLMappedAttributeBuffer,
    CUDAOpenGLMappedTextureBuffer,
    get_device_array_info,
    use_device_interop_for,
)

# Per-type GPU attribute layout: ManagedBufferType -> (allowed_dtypes, trailing_shape, elem_nbytes)
# Note: ManagedBuffer<double> stores float32 on the GPU; unsigned index buffers also accept int32
# (identical 4-byte layout for non-negative indices, matching PyTorch's int32 index tensors).
_ATTRIBUTE_BUFFER_SPECS: dict[Any, tuple[tuple[np.dtype, ...], tuple[int, ...], int]] = {
    psb.ManagedBufferType.Float: ((np.dtype(np.float32),), (), 4),
    psb.ManagedBufferType.Double: ((np.dtype(np.float32),), (), 4),
    psb.ManagedBufferType.Vec2: ((np.dtype(np.float32),), (2,), 8),
    psb.ManagedBufferType.Vec3: ((np.dtype(np.float32),), (3,), 12),
    psb.ManagedBufferType.Vec4: ((np.dtype(np.float32),), (4,), 16),
    psb.ManagedBufferType.Arr2Vec3: ((np.dtype(np.float32),), (2, 3), 24),
    psb.ManagedBufferType.Arr3Vec3: ((np.dtype(np.float32),), (3, 3), 36),
    psb.ManagedBufferType.Arr4Vec3: ((np.dtype(np.float32),), (4, 3), 48),
    psb.ManagedBufferType.UInt32: ((np.dtype(np.uint32), np.dtype(np.int32)), (), 4),
    psb.ManagedBufferType.Int32: ((np.dtype(np.int32),), (), 4),
    psb.ManagedBufferType.UVec2: ((np.dtype(np.uint32), np.dtype(np.int32)), (2,), 8),
    psb.ManagedBufferType.UVec3: ((np.dtype(np.uint32), np.dtype(np.int32)), (3,), 12),
    psb.ManagedBufferType.UVec4: ((np.dtype(np.uint32), np.dtype(np.int32)), (4,), 16),
    psb.ManagedBufferType.IVec2: ((np.dtype(np.int32),), (2,), 8),
    psb.ManagedBufferType.IVec3: ((np.dtype(np.int32),), (3,), 12),
    psb.ManagedBufferType.IVec4: ((np.dtype(np.int32),), (4,), 16),
}

# Cache of CUDA<->OpenGL mapped buffers:
# maps ManagedBufferBase::uniqueID -> (mapped_buffer, native_gl_id)
# Entries are automatically unregistered via ManagedBufferBase's invalidation callback
# right before C++ reallocates, releases, or destroys the underlying GPU buffer.
_mapped_buffer_cache_CUDAOpenGL: dict[
    int, tuple[CUDAOpenGLMappedAttributeBuffer | CUDAOpenGLMappedTextureBuffer, int]
] = {}
_invalidation_callback_id: int | None = None


def _on_device_buffer_invalidated(unique_id: int) -> None:
    entry = _mapped_buffer_cache_CUDAOpenGL.pop(unique_id, None)
    if entry is not None:
        mapped_buf, _ = entry
        try:
            mapped_buf.cleanup()
        except Exception:
            pass


def _ensure_invalidation_callback_registered() -> None:
    global _invalidation_callback_id
    if _invalidation_callback_id is None:
        _invalidation_callback_id = psb.add_device_buffer_invalidation_callback(_on_device_buffer_invalidated)


def _cleanup_on_exit() -> None:
    global _invalidation_callback_id
    if _invalidation_callback_id is not None:
        psb.remove_device_buffer_invalidation_callback(_invalidation_callback_id)
        _invalidation_callback_id = None
    items = list(_mapped_buffer_cache_CUDAOpenGL.values())
    _mapped_buffer_cache_CUDAOpenGL.clear()
    for mapped_buf, _ in items:
        try:
            mapped_buf.cleanup()
        except Exception:
            pass


atexit.register(_cleanup_on_exit)


class ManagedBuffer:
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope

    bound_buffer: Any
    buffer_type: Any
    device_buffer_type: Any
    buffer_weak_ref: Any
    uniqueID: int

    # End users should not call this constructor, use structure.get_buffer("name") or another like it
    def __init__(self, instance: Any, buffer_type: Any = None) -> None:
        self.bound_buffer = instance
        self.buffer_type = buffer_type if buffer_type is not None else self.bound_buffer.get_buffer_type()
        self.device_buffer_type = self.bound_buffer.get_device_buffer_type()

        self.buffer_weak_ref = self.bound_buffer.get_generic_weak_handle()
        self.uniqueID = self.bound_buffer.get_unique_id()

    def check_ref_still_valid(self) -> None:
        if not self.buffer_weak_ref.is_valid():
            raise ValueError("[polyscope] lifetime of underlying buffer has expired")

    def size(self) -> int:
        self.check_ref_still_valid()
        return self.bound_buffer.size()

    def capacity(self) -> int:
        self.check_ref_still_valid()
        return self.bound_buffer.capacity()

    def set_capacity(self, new_capacity: int) -> None:
        self.check_ref_still_valid()
        self.bound_buffer.set_capacity(new_capacity)

    def resize(self, new_size: int) -> bool:
        self.check_ref_still_valid()
        return self.bound_buffer.resize(new_size)

    def get_allow_resize(self) -> bool:
        self.check_ref_still_valid()
        return self.bound_buffer.get_allow_resize()

    def has_device_buffer(self) -> bool:
        self.check_ref_still_valid()
        return self.bound_buffer.has_device_buffer()

    def shape(self) -> tuple[int, ...]:
        self.check_ref_still_valid()
        return tuple(self.bound_buffer.data_shape())

    def get_texture_size(self) -> tuple[int, ...]:
        self.check_ref_still_valid()
        return self.bound_buffer.get_texture_size()

    def has_data(self) -> bool:
        self.check_ref_still_valid()
        return self.bound_buffer.has_data()

    def summary_string(self) -> str:
        self.check_ref_still_valid()
        return self.bound_buffer.summary_string()

    def get_value(self, ind: int, indY: int | None = None, indZ: int | None = None) -> Any:
        self.check_ref_still_valid()

        # warning: expensive, don't call it in a loop
        if indZ is not None:
            return self.bound_buffer.get_value(ind, indY, indZ)
        if indY is not None:
            return self.bound_buffer.get_value(ind, indY)
        return self.bound_buffer.get_value(ind)

    def update_data(self, new_vals: Any, *, require_same_size: bool = False) -> None:
        """Update buffer data from a host (NumPy/array-like) or GPU device array."""
        self.check_ref_still_valid()
        if use_device_interop_for(new_vals):
            self.update_data_from_device(new_vals, require_same_size=require_same_size)
        else:
            self.update_data_from_host(new_vals, require_same_size=require_same_size)

    def update_data_from_host(self, new_vals: Any, *, require_same_size: bool = False) -> None:
        self.check_ref_still_valid()

        # NOTE: this method calls mark_host_buffer_updated() internally, so there is no need to call it again
        new_vals_arr = as_numpy_array(new_vals)
        if self.device_buffer_type in (psb.DeviceBufferType.texture2d, psb.DeviceBufferType.texture3d):
            spec = _ATTRIBUTE_BUFFER_SPECS.get(self.buffer_type)
            trailing = spec[1] if spec is not None else ()
            if new_vals_arr.ndim > 1 + len(trailing):
                dimX, dimY, dimZ = self.bound_buffer.get_texture_size()
                spatial = (
                    (dimY, dimX) if self.device_buffer_type == psb.DeviceBufferType.texture2d else (dimZ, dimY, dimX)
                )
                expected_shape = spatial + trailing
                if new_vals_arr.shape != expected_shape:
                    raise ValueError(
                        f"Texture buffer update has wrong shape: expected {expected_shape}, got {new_vals_arr.shape}."
                    )
                new_vals_arr = new_vals_arr.reshape((-1,) + trailing)
        if require_same_size and (new_vals_arr.ndim == 0 or new_vals_arr.shape[0] != self.bound_buffer.size()):
            got = new_vals_arr.shape[0] if new_vals_arr.ndim > 0 else "scalar"
            raise ValueError(
                f"Buffer update has wrong size: expected {self.bound_buffer.size()} elements, got {got} "
                "(size must stay the same)."
            )
        self.bound_buffer.update_data(new_vals_arr)

    def _validate_device_attribute_array(
        self, arr_shape: tuple[int, ...], arr_dtype: np.dtype, arr_nbytes: int
    ) -> tuple[int, int]:
        """Validate device array shape/dtype for this attribute buffer and return (new_size, elem_nbytes)."""
        spec = _ATTRIBUTE_BUFFER_SPECS.get(self.buffer_type)
        if spec is None:
            elem_nbytes = self.bound_buffer.get_device_buffer_element_size_in_bytes()
            if arr_nbytes % elem_nbytes != 0:
                raise ValueError(f"GPU array byte size ({arr_nbytes}) is not divisible by element size ({elem_nbytes})")
            return arr_nbytes // elem_nbytes, elem_nbytes

        allowed_dtypes, trailing_shape, elem_nbytes = spec

        if arr_dtype not in allowed_dtypes:
            expected_str = "/".join(str(dt) for dt in allowed_dtypes)
            raise ValueError(
                f"GPU array has incompatible dtype '{arr_dtype}'; expected '{expected_str}' for {self.buffer_type}"
            )

        trailing_count = 1
        for d in trailing_shape:
            trailing_count *= d

        if len(arr_shape) == 1 + len(trailing_shape) and arr_shape[1:] == trailing_shape:
            new_size = arr_shape[0]
        elif len(trailing_shape) > 0 and len(arr_shape) == 1 and arr_shape[0] % trailing_count == 0:
            # Also allow flat 1D buffer of length N * prod(trailing_shape)
            new_size = arr_shape[0] // trailing_count
        else:
            expected_shape = ("N",) + trailing_shape
            raise ValueError(f"GPU array has shape {arr_shape}; expected shape {expected_shape}")

        return new_size, elem_nbytes

    def update_data_from_device(self, new_vals_device: Any, *, require_same_size: bool = False) -> None:
        self.check_ref_still_valid()

        if self.device_buffer_type == psb.DeviceBufferType.attribute:
            _, arr_shape, arr_dtype, arr_nbytes = get_device_array_info(new_vals_device)
            new_size, elem_nbytes = self._validate_device_attribute_array(arr_shape, arr_dtype, arr_nbytes)

            if new_size != self.bound_buffer.size() and (require_same_size or not self.bound_buffer.get_allow_resize()):
                raise ValueError(
                    f"GPU buffer update has wrong size: expected {self.bound_buffer.size()} elements, got {new_size} "
                    "(resizing this buffer is not allowed here)."
                )

            native_id = self.bound_buffer.get_native_render_attribute_buffer_ID_for_overwrite(new_size)

            if new_size > 0:
                mapped_buffer = self._get_or_register_mapped_buffer_CUDAOpenGL(native_id)
                assert isinstance(mapped_buffer, CUDAOpenGLMappedAttributeBuffer)
                mapped_buffer.set_data_from_array(new_vals_device, new_size * elem_nbytes)

            self.bound_buffer.mark_device_buffer_updated()

        else:  # texture
            _, _, arr_dtype, _ = get_device_array_info(new_vals_device)
            spec = _ATTRIBUTE_BUFFER_SPECS.get(self.buffer_type)
            if spec is not None and arr_dtype not in spec[0]:
                expected_str = "/".join(str(dt) for dt in spec[0])
                raise ValueError(
                    f"GPU texture array has incompatible dtype '{arr_dtype}'; expected '{expected_str}' for {self.buffer_type}"
                )

            mapped_buffer = self.get_mapped_buffer_CUDAOpenGL()
            assert isinstance(mapped_buffer, CUDAOpenGLMappedTextureBuffer)

            mapped_buffer.set_data_from_array(
                new_vals_device,
                self.bound_buffer.get_texture_size(),
                self.bound_buffer.get_device_buffer_element_size_in_bytes(),
            )

            self.bound_buffer.mark_device_buffer_updated()

    def _get_or_register_mapped_buffer_CUDAOpenGL(
        self, native_id: int
    ) -> CUDAOpenGLMappedAttributeBuffer | CUDAOpenGLMappedTextureBuffer:
        cached = _mapped_buffer_cache_CUDAOpenGL.get(self.uniqueID)
        if cached is not None:
            mapped_buf, cached_native_id = cached
            if cached_native_id == native_id:
                return mapped_buf
            self.release_mapped_buffer_CUDAOpenGL()

        _ensure_invalidation_callback_registered()
        if self.device_buffer_type == psb.DeviceBufferType.attribute:
            mapped_buf: CUDAOpenGLMappedAttributeBuffer | CUDAOpenGLMappedTextureBuffer = (
                CUDAOpenGLMappedAttributeBuffer(native_id, self.device_buffer_type)
            )
        else:
            mapped_buf = CUDAOpenGLMappedTextureBuffer(native_id, self.device_buffer_type)
        _mapped_buffer_cache_CUDAOpenGL[self.uniqueID] = (mapped_buf, native_id)
        return mapped_buf

    def get_mapped_buffer_CUDAOpenGL(self) -> CUDAOpenGLMappedAttributeBuffer | CUDAOpenGLMappedTextureBuffer:
        self.check_ref_still_valid()

        if self.device_buffer_type == psb.DeviceBufferType.attribute:
            native_id = self.bound_buffer.get_native_render_attribute_buffer_ID()
        else:
            native_id = self.bound_buffer.get_native_render_texture_buffer_ID()
        return self._get_or_register_mapped_buffer_CUDAOpenGL(native_id)

    def release_mapped_buffer_CUDAOpenGL(self) -> None:
        _on_device_buffer_invalidated(self.uniqueID)

    def get_texture_native_id(self) -> int:
        self.check_ref_still_valid()
        if self.device_buffer_type == psb.DeviceBufferType.attribute:
            raise ValueError("buffer is not a texture (perhaps try the 'attribute' variant?)")

        return self.bound_buffer.get_native_render_texture_buffer_ID()

    def get_attribute_native_id(self) -> int:
        self.check_ref_still_valid()
        if self.device_buffer_type != psb.DeviceBufferType.attribute:
            raise ValueError("buffer is not an attribute (perhaps try the 'texture' variant?)")

        return self.bound_buffer.get_native_render_attribute_buffer_ID()

    def mark_device_buffer_updated(self) -> None:
        self.check_ref_still_valid()
        self.bound_buffer.mark_device_buffer_updated()
