import atexit
from typing import Any

import polyscope_bindings as psb

import numpy as np
from numpy.typing import ArrayLike

from polyscope.common import as_numpy_array
from polyscope.device_interop import (
    CUDAOpenGLMappedAttributeBuffer,
    CUDAOpenGLMappedTextureBuffer,
    get_device_array_info,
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
}

# Cache of CUDA<->OpenGL mapped buffers:
# maps ManagedBuffer uniqueID -> (mapped_buffer, weak_ref, native_gl_id)
_mapped_buffer_cache_CUDAOpenGL: dict[
    int, tuple[CUDAOpenGLMappedAttributeBuffer | CUDAOpenGLMappedTextureBuffer, Any, int]
] = {}


def _prune_expired_mapped_buffers_CUDAOpenGL() -> None:
    """Release cached CUDA<->OpenGL mappings whose underlying C++ ManagedBuffer has been destroyed."""
    expired = [uid for uid, (_, weak_ref, _) in _mapped_buffer_cache_CUDAOpenGL.items() if not weak_ref.is_valid()]
    for uid in expired:
        mapped_buf, _, _ = _mapped_buffer_cache_CUDAOpenGL.pop(uid)
        try:
            mapped_buf.cleanup()
        except Exception:
            pass


def release_all_mapped_buffers_CUDAOpenGL() -> None:
    """Release all cached CUDA<->OpenGL mapped buffers (called before shutdown / remove_everything)."""
    items = list(_mapped_buffer_cache_CUDAOpenGL.values())
    _mapped_buffer_cache_CUDAOpenGL.clear()
    for mapped_buf, _, _ in items:
        try:
            mapped_buf.cleanup()
        except Exception:
            pass


atexit.register(release_all_mapped_buffers_CUDAOpenGL)


class ManagedBuffer:
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope

    bound_buffer: Any
    buffer_type: Any
    device_buffer_type: Any
    buffer_weak_ref: Any
    uniqueID: int

    # End users should not call this constructor, use structure.get_buffer("name") or another like it
    def __init__(self, instance: Any, buffer_type: Any) -> None:
        self.bound_buffer = instance
        self.buffer_type = buffer_type
        self.device_buffer_type = self.bound_buffer.get_device_buffer_type()

        self.buffer_weak_ref = self.bound_buffer.get_generic_weak_handle()
        self.uniqueID = self.buffer_weak_ref.get_unique_ID()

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
        if new_capacity != self.bound_buffer.capacity():
            # Unregister CUDA<->GL mapping before glBufferData reallocates the VBO
            self.release_mapped_buffer_CUDAOpenGL()
        self.bound_buffer.set_capacity(new_capacity)

    def resize(self, new_size: int) -> bool:
        self.check_ref_still_valid()
        if new_size > self.bound_buffer.capacity():
            # Unregister CUDA<->GL mapping before glBufferData reallocates the VBO
            self.release_mapped_buffer_CUDAOpenGL()
        return self.bound_buffer.resize(new_size)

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

    def update_data(self, new_vals: ArrayLike, allow_resize: bool = False) -> None:
        self.check_ref_still_valid()
        self.update_data_from_host(new_vals, allow_resize=allow_resize)

    def update_data_from_host(self, new_vals: ArrayLike, allow_resize: bool = False) -> None:
        self.check_ref_still_valid()

        # NOTE: this method calls mark_host_buffer_updated() internally, so there is no need to call it again
        new_vals_arr = as_numpy_array(new_vals)
        if allow_resize and new_vals_arr.shape[0] > self.bound_buffer.capacity():
            self.release_mapped_buffer_CUDAOpenGL()
        self.bound_buffer.update_data(new_vals_arr, allow_resize)

    def _validate_device_attribute_array(
        self, arr_shape: tuple[int, ...] | None, arr_dtype: np.dtype | None, arr_nbytes: int | None
    ) -> tuple[int, int]:
        """Validate device array shape/dtype for this attribute buffer and return (new_size, elem_nbytes)."""
        spec = _ATTRIBUTE_BUFFER_SPECS.get(self.buffer_type)
        if spec is None:
            elem_nbytes = self.bound_buffer.get_device_buffer_element_size_in_bytes()
            if arr_nbytes is not None:
                if arr_nbytes % elem_nbytes != 0:
                    raise ValueError(
                        f"GPU array byte size ({arr_nbytes}) is not divisible by element size ({elem_nbytes})"
                    )
                return arr_nbytes // elem_nbytes, elem_nbytes
            return self.bound_buffer.size(), elem_nbytes

        allowed_dtypes, trailing_shape, elem_nbytes = spec

        if arr_dtype is not None and arr_dtype not in allowed_dtypes:
            expected_str = "/".join(str(dt) for dt in allowed_dtypes)
            raise ValueError(
                f"GPU array has incompatible dtype '{arr_dtype}'; expected '{expected_str}' for {self.buffer_type}"
            )

        if arr_shape is not None:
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
        elif arr_nbytes is not None:
            if arr_nbytes % elem_nbytes != 0:
                raise ValueError(
                    f"GPU array byte size ({arr_nbytes}) is not divisible by element size ({elem_nbytes})"
                )
            new_size = arr_nbytes // elem_nbytes
        else:
            new_size = self.bound_buffer.size()

        return new_size, elem_nbytes

    def update_data_from_device(self, new_vals_device: Any, allow_resize: bool = False) -> None:
        self.check_ref_still_valid()

        if self.device_buffer_type == psb.DeviceBufferType.attribute:
            _, arr_shape, arr_dtype, arr_nbytes = get_device_array_info(new_vals_device)
            new_size, elem_nbytes = self._validate_device_attribute_array(arr_shape, arr_dtype, arr_nbytes)

            if not allow_resize and new_size != self.bound_buffer.size():
                raise ValueError(
                    f"GPU buffer update has wrong size: expected {self.bound_buffer.size()} elements, got {new_size}. "
                    "Pass allow_resize=True or resize the buffer first."
                )

            # Unregister any existing CUDA<->GL mapping BEFORE glBufferData reallocates the VBO
            will_reallocate = (not self.bound_buffer.has_device_buffer()) or (new_size > self.bound_buffer.capacity())
            if will_reallocate:
                self.release_mapped_buffer_CUDAOpenGL()

            native_id = self.bound_buffer.get_native_render_attribute_buffer_ID_for_overwrite(new_size)

            if new_size > 0:
                mapped_buffer = self._get_or_register_mapped_buffer_CUDAOpenGL(native_id)
                assert isinstance(mapped_buffer, CUDAOpenGLMappedAttributeBuffer)
                mapped_buffer.set_data_from_array(new_vals_device, new_size * elem_nbytes)

            self.bound_buffer.mark_device_buffer_updated()

        else:  # texture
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
            mapped_buf, _, cached_native_id = cached
            if cached_native_id == native_id:
                return mapped_buf
            # Native GL buffer ID changed (e.g., buffer was released and re-created); re-register
            self.release_mapped_buffer_CUDAOpenGL()

        _prune_expired_mapped_buffers_CUDAOpenGL()
        if self.device_buffer_type == psb.DeviceBufferType.attribute:
            mapped_buf: CUDAOpenGLMappedAttributeBuffer | CUDAOpenGLMappedTextureBuffer = (
                CUDAOpenGLMappedAttributeBuffer(native_id, self.device_buffer_type)
            )
        else:
            mapped_buf = CUDAOpenGLMappedTextureBuffer(native_id, self.device_buffer_type)
        _mapped_buffer_cache_CUDAOpenGL[self.uniqueID] = (mapped_buf, self.buffer_weak_ref, native_id)
        return mapped_buf

    def get_mapped_buffer_CUDAOpenGL(self) -> CUDAOpenGLMappedAttributeBuffer | CUDAOpenGLMappedTextureBuffer:
        self.check_ref_still_valid()

        if self.device_buffer_type == psb.DeviceBufferType.attribute:
            native_id = self.bound_buffer.get_native_render_attribute_buffer_ID()
        else:
            native_id = self.bound_buffer.get_native_render_texture_buffer_ID()
        return self._get_or_register_mapped_buffer_CUDAOpenGL(native_id)

    def release_mapped_buffer_CUDAOpenGL(self) -> None:
        cached = _mapped_buffer_cache_CUDAOpenGL.pop(self.uniqueID, None)
        if cached is not None:
            mapped_buf, _, _ = cached
            mapped_buf.cleanup()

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
