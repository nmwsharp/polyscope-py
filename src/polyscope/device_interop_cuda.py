import ctypes
import sys
from types import SimpleNamespace
from typing import Any, Callable

import numpy as np
import polyscope_bindings as psb

#############################################################################
### Default CUDA Driver API + DLPack implementation of interop functions
#############################################################################

# To avoid any build-time or pip-install CUDA dependency (and CUDA toolkit version
# mismatches), Polyscope loads the NVIDIA CUDA Driver library (`libcuda.so.1` on Linux,
# `nvcuda.dll` on Windows) dynamically via `ctypes` and unpacks `__cuda_array_interface__`
# and `__dlpack__` directly. This works out-of-the-box with PyTorch, JAX, CuPy, Warp,
# Numba, etc. with no extra packages installed.


# =============================================================================
# == Low-level C ABI structs for CUDA Driver API & DLPack
# =============================================================================

# CUDA Driver API constants (stable ABI since CUDA 4.0)
_CUDA_SUCCESS = 0
_CUDA_ERROR_NOT_INITIALIZED = 3
_CU_GRAPHICS_REGISTER_FLAGS_WRITE_DISCARD = 0x02
_CU_MEMORYTYPE_DEVICE = 0x02
_CU_MEMORYTYPE_ARRAY = 0x03
_GL_TEXTURE_2D = 0x0DE1
_GL_TEXTURE_3D = 0x806F

_CU_ARRAY_FORMAT_BYTES: dict[int, int] = {
    0x01: 1,  # CU_AD_FORMAT_UNSIGNED_INT8
    0x02: 2,  # CU_AD_FORMAT_UNSIGNED_INT16
    0x03: 4,  # CU_AD_FORMAT_UNSIGNED_INT32
    0x08: 1,  # CU_AD_FORMAT_SIGNED_INT8
    0x09: 2,  # CU_AD_FORMAT_SIGNED_INT16
    0x0A: 4,  # CU_AD_FORMAT_SIGNED_INT32
    0x10: 2,  # CU_AD_FORMAT_HALF
    0x20: 4,  # CU_AD_FORMAT_FLOAT
}


class _CUDA_MEMCPY2D(ctypes.Structure):
    _fields_ = [
        ("srcXInBytes", ctypes.c_size_t),
        ("srcY", ctypes.c_size_t),
        ("srcMemoryType", ctypes.c_int),
        ("srcHost", ctypes.c_void_p),
        ("srcDevice", ctypes.c_size_t),
        ("srcArray", ctypes.c_void_p),
        ("srcPitch", ctypes.c_size_t),
        ("dstXInBytes", ctypes.c_size_t),
        ("dstY", ctypes.c_size_t),
        ("dstMemoryType", ctypes.c_int),
        ("dstHost", ctypes.c_void_p),
        ("dstDevice", ctypes.c_size_t),
        ("dstArray", ctypes.c_void_p),
        ("dstPitch", ctypes.c_size_t),
        ("WidthInBytes", ctypes.c_size_t),
        ("Height", ctypes.c_size_t),
    ]


class _CUDA_ARRAY_DESCRIPTOR(ctypes.Structure):
    _fields_ = [
        ("Width", ctypes.c_size_t),
        ("Height", ctypes.c_size_t),
        ("Format", ctypes.c_int),
        ("NumChannels", ctypes.c_uint),
    ]


class _CUDA_ARRAY3D_DESCRIPTOR(ctypes.Structure):
    _fields_ = [
        ("Width", ctypes.c_size_t),
        ("Height", ctypes.c_size_t),
        ("Depth", ctypes.c_size_t),
        ("Format", ctypes.c_int),
        ("NumChannels", ctypes.c_uint),
        ("Flags", ctypes.c_uint),
    ]


class _CUDA_MEMCPY3D(ctypes.Structure):
    _fields_ = [
        ("srcXInBytes", ctypes.c_size_t),
        ("srcY", ctypes.c_size_t),
        ("srcZ", ctypes.c_size_t),
        ("srcLOD", ctypes.c_size_t),
        ("srcMemoryType", ctypes.c_int),
        ("srcHost", ctypes.c_void_p),
        ("srcDevice", ctypes.c_size_t),
        ("srcArray", ctypes.c_void_p),
        ("reserved0", ctypes.c_void_p),
        ("srcPitch", ctypes.c_size_t),
        ("srcHeight", ctypes.c_size_t),
        ("dstXInBytes", ctypes.c_size_t),
        ("dstY", ctypes.c_size_t),
        ("dstZ", ctypes.c_size_t),
        ("dstLOD", ctypes.c_size_t),
        ("dstMemoryType", ctypes.c_int),
        ("dstHost", ctypes.c_void_p),
        ("dstDevice", ctypes.c_size_t),
        ("dstArray", ctypes.c_void_p),
        ("reserved1", ctypes.c_void_p),
        ("dstPitch", ctypes.c_size_t),
        ("dstHeight", ctypes.c_size_t),
        ("WidthInBytes", ctypes.c_size_t),
        ("Height", ctypes.c_size_t),
        ("Depth", ctypes.c_size_t),
    ]


# DLPack ABI structs (dlpack/dlpack.h)
_DL_DEVICE_CUDA = 2

_DLPACK_DTYPE_MAP: dict[tuple[int, int], np.dtype] = {
    (0, 8): np.dtype(np.int8),
    (0, 16): np.dtype(np.int16),
    (0, 32): np.dtype(np.int32),
    (0, 64): np.dtype(np.int64),
    (1, 8): np.dtype(np.uint8),
    (1, 16): np.dtype(np.uint16),
    (1, 32): np.dtype(np.uint32),
    (1, 64): np.dtype(np.uint64),
    (2, 16): np.dtype(np.float16),
    (2, 32): np.dtype(np.float32),
    (2, 64): np.dtype(np.float64),
    (6, 8): np.dtype(np.bool_),
}


class _DLDevice(ctypes.Structure):
    _fields_ = [("device_type", ctypes.c_int32), ("device_id", ctypes.c_int32)]


class _DLDataType(ctypes.Structure):
    _fields_ = [("code", ctypes.c_uint8), ("bits", ctypes.c_uint8), ("lanes", ctypes.c_uint16)]


class _DLTensor(ctypes.Structure):
    _fields_ = [
        ("data", ctypes.c_void_p),
        ("device", _DLDevice),
        ("ndim", ctypes.c_int32),
        ("dtype", _DLDataType),
        ("shape", ctypes.POINTER(ctypes.c_int64)),
        ("strides", ctypes.POINTER(ctypes.c_int64)),
        ("byte_offset", ctypes.c_uint64),
    ]


class _DLManagedTensor(ctypes.Structure):
    _fields_ = [
        ("dl_tensor", _DLTensor),
        ("manager_ctx", ctypes.c_void_p),
        ("deleter", ctypes.c_void_p),
    ]


_PyCapsule_GetPointer = ctypes.pythonapi.PyCapsule_GetPointer
_PyCapsule_GetPointer.restype = ctypes.c_void_p
_PyCapsule_GetPointer.argtypes = [ctypes.py_object, ctypes.c_char_p]


def _is_c_contiguous_strides(shape: tuple[int, ...], strides: tuple[int, ...] | None, itemsize: int) -> bool:
    if strides is None or 0 in shape:
        return True
    if len(strides) != len(shape):
        return False
    expected = itemsize
    for dim, stride in zip(reversed(shape), reversed(strides)):
        if dim > 1 and stride != expected:
            return False
        expected *= dim
    return True


_cuda_driver_lib: Any = None


def _load_cuda_driver() -> Any:
    global _cuda_driver_lib
    if _cuda_driver_lib is not None:
        return _cuda_driver_lib

    if sys.platform == "win32":
        candidates = ["nvcuda.dll"]
        loader = getattr(ctypes, "WinDLL", ctypes.CDLL)
    elif sys.platform.startswith("linux"):
        candidates = ["libcuda.so.1", "libcuda.so"]
        loader = ctypes.CDLL
    else:
        raise RuntimeError(
            f"CUDA-OpenGL device interop is not supported on platform '{sys.platform}' "
            "(NVIDIA CUDA driver is only available on Linux and Windows)."
        )

    last_err: Exception | None = None
    for name in candidates:
        try:
            lib = loader(name)
            break
        except OSError as e:
            last_err = e
    else:
        raise RuntimeError(
            f"Could not load the NVIDIA CUDA driver library ({', '.join(candidates)}). "
            f"An NVIDIA GPU with CUDA drivers installed is required for on-device OpenGL interop. ({last_err})"
        )

    # Configure ctypes argument/return types for every Driver API function we call
    c_void_p = ctypes.c_void_p
    c_int = ctypes.c_int
    c_uint = ctypes.c_uint
    c_size_t = ctypes.c_size_t
    c_char_p = ctypes.c_char_p
    P = ctypes.POINTER

    sigs: list[tuple[str, list[Any]]] = [
        ("cuInit", [c_uint]),
        ("cuCtxGetCurrent", [P(c_void_p)]),
        ("cuDeviceGet", [P(c_int), c_int]),
        ("cuDevicePrimaryCtxRetain", [P(c_void_p), c_int]),
        ("cuCtxSetCurrent", [c_void_p]),
        ("cuGetErrorName", [c_int, P(c_char_p)]),
        ("cuGetErrorString", [c_int, P(c_char_p)]),
        ("cuGraphicsGLRegisterBuffer", [P(c_void_p), c_uint, c_uint]),
        ("cuGraphicsGLRegisterImage", [P(c_void_p), c_uint, c_uint, c_uint]),
        ("cuGraphicsUnregisterResource", [c_void_p]),
        ("cuGraphicsMapResources", [c_uint, P(c_void_p), c_void_p]),
        ("cuGraphicsUnmapResources", [c_uint, P(c_void_p), c_void_p]),
        ("cuGraphicsResourceGetMappedPointer_v2", [P(c_size_t), P(c_size_t), c_void_p]),
        ("cuGraphicsSubResourceGetMappedArray", [P(c_void_p), c_void_p, c_uint, c_uint]),
        ("cuMemcpyDtoD_v2", [c_size_t, c_size_t, c_size_t]),
        ("cuMemcpyDtoH_v2", [c_void_p, c_size_t, c_size_t]),
        ("cuMemcpy2D_v2", [P(_CUDA_MEMCPY2D)]),
        ("cuMemcpy3D_v2", [P(_CUDA_MEMCPY3D)]),
        ("cuArrayGetDescriptor_v2", [P(_CUDA_ARRAY_DESCRIPTOR), c_void_p]),
        ("cuArray3DGetDescriptor_v2", [P(_CUDA_ARRAY3D_DESCRIPTOR), c_void_p]),
        ("cuStreamSynchronize", [c_void_p]),
    ]
    for fn_name, argtypes in sigs:
        fn = getattr(lib, fn_name)
        fn.restype = c_int
        fn.argtypes = argtypes

    _cuda_driver_lib = lib
    return lib


def _check_cu_err(lib: Any, err: int) -> None:
    if err == _CUDA_SUCCESS:
        return
    name_p = ctypes.c_char_p()
    desc_p = ctypes.c_char_p()
    name = f"CUresult({err})"
    desc = ""
    if lib.cuGetErrorName(err, ctypes.byref(name_p)) == _CUDA_SUCCESS and name_p.value:
        name = name_p.value.decode("utf-8", errors="replace")
    if lib.cuGetErrorString(err, ctypes.byref(desc_p)) == _CUDA_SUCCESS and desc_p.value:
        desc = desc_p.value.decode("utf-8", errors="replace")
    raise RuntimeError(f"CUDA Driver error {name} ({err}): {desc}")


def _ensure_cuda_context(lib: Any) -> None:
    ctx = ctypes.c_void_p()
    err = lib.cuCtxGetCurrent(ctypes.byref(ctx))
    if err == _CUDA_ERROR_NOT_INITIALIZED:
        _check_cu_err(lib, lib.cuInit(0))
        err = lib.cuCtxGetCurrent(ctypes.byref(ctx))
    _check_cu_err(lib, err)
    if not ctx.value:
        dev = ctypes.c_int()
        _check_cu_err(lib, lib.cuDeviceGet(ctypes.byref(dev), 0))
        _check_cu_err(lib, lib.cuDevicePrimaryCtxRetain(ctypes.byref(ctx), dev.value))
        _check_cu_err(lib, lib.cuCtxSetCurrent(ctx))


def _resolve_cuda_array_interface(lib: Any, arr: Any) -> tuple[int, tuple[int, ...], np.dtype, int, Any]:
    owner = None
    interface = arr.__cuda_array_interface__
    shape = tuple(int(s) for s in interface["shape"])
    dtype = np.dtype(interface["typestr"])
    strides_raw = interface.get("strides", None)
    strides = tuple(int(s) for s in strides_raw) if strides_raw is not None else None

    if not _is_c_contiguous_strides(shape, strides, dtype.itemsize):
        if hasattr(arr, "contiguous"):
            arr = (arr.detach() if hasattr(arr, "detach") else arr).contiguous()
            owner = arr
            interface = arr.__cuda_array_interface__
            shape = tuple(int(s) for s in interface["shape"])
            dtype = np.dtype(interface["typestr"])
            strides_raw = interface.get("strides", None)
            strides = tuple(int(s) for s in strides_raw) if strides_raw is not None else None
        if not _is_c_contiguous_strides(shape, strides, dtype.itemsize):
            raise ValueError("GPU array must be C-contiguous (try .contiguous() before passing to Polyscope)")

    data_ptr = int(interface["data"][0])

    # If the producer specified an explicit non-default CUDA stream, synchronize it before our copy
    stream = interface.get("stream", None)
    if isinstance(stream, int) and stream > 2:
        _ensure_cuda_context(lib)
        _check_cu_err(lib, lib.cuStreamSynchronize(ctypes.c_void_p(stream)))

    n_entries = 1
    for s in shape:
        n_entries *= s
    n_bytes = n_entries * dtype.itemsize
    return data_ptr, shape, dtype, n_bytes, owner


def _is_dlpack_cuda(arr: Any) -> bool:
    if not (hasattr(arr, "__dlpack__") and hasattr(arr, "__dlpack_device__")):
        return False
    try:
        return arr.__dlpack_device__()[0] == _DL_DEVICE_CUDA
    except Exception:
        return False


def _resolve_dlpack(arr: Any) -> tuple[int, tuple[int, ...], np.dtype, int, Any]:
    capsule = arr.__dlpack__()
    raw_ptr = _PyCapsule_GetPointer(capsule, b"dltensor")
    if not raw_ptr:
        raise ValueError("Failed to unpack DLPack capsule ('dltensor')")

    managed = ctypes.cast(raw_ptr, ctypes.POINTER(_DLManagedTensor)).contents
    tensor = managed.dl_tensor

    if tensor.device.device_type != _DL_DEVICE_CUDA:
        raise ValueError(
            f"DLPack array is not on CUDA (device_type={tensor.device.device_type}, expected {_DL_DEVICE_CUDA})"
        )

    if tensor.dtype.lanes != 1:
        raise ValueError(f"Unsupported vectorized DLPack dtype (lanes={tensor.dtype.lanes})")
    dtype_key = (int(tensor.dtype.code), int(tensor.dtype.bits))
    dtype = _DLPACK_DTYPE_MAP.get(dtype_key)
    if dtype is None:
        raise ValueError(f"Unsupported DLPack dtype (code={dtype_key[0]}, bits={dtype_key[1]})")

    ndim = int(tensor.ndim)
    shape = tuple(int(tensor.shape[i]) for i in range(ndim))
    strides = tuple(int(tensor.strides[i]) for i in range(ndim)) if bool(tensor.strides) else None
    # DLPack strides are in elements (not bytes)
    if not _is_c_contiguous_strides(shape, strides, 1):
        if hasattr(arr, "contiguous"):
            contig = (arr.detach() if hasattr(arr, "detach") else arr).contiguous()
            data_ptr, shape, dtype, n_bytes, cap2 = _resolve_dlpack(contig)
            return data_ptr, shape, dtype, n_bytes, (contig, cap2)
        raise ValueError("GPU DLPack array must be C-contiguous")

    data_ptr = int(tensor.data or 0) + int(tensor.byte_offset)
    n_entries = 1
    for s in shape:
        n_entries *= s
    n_bytes = n_entries * dtype.itemsize
    # Return capsule as owner so the caller keeps it alive until after memcpy finishes
    return data_ptr, shape, dtype, n_bytes, capsule


def _resolve_device_array(lib: Any, arr: Any) -> tuple[int, tuple[int, ...], np.dtype, int, Any]:
    if hasattr(arr, "detach"):
        arr = arr.detach()
    if hasattr(arr, "__cuda_array_interface__"):
        return _resolve_cuda_array_interface(lib, arr)
    if _is_dlpack_cuda(arr):
        return _resolve_dlpack(arr)
    raise ValueError(
        "Cannot read from GPU data object. The object must implement __cuda_array_interface__ "
        "or the CUDA __dlpack__ protocol. Are you sure you are passing a GPU array?"
    )


def default_is_device_array(arr: Any) -> bool:
    """Default check: True if arr implements __cuda_array_interface__ or CUDA __dlpack__."""
    if isinstance(arr, (np.ndarray, list, tuple)):
        return False
    if hasattr(arr, "detach"):
        arr = arr.detach()
    if hasattr(arr, "__cuda_array_interface__"):
        return True
    return _is_dlpack_cuda(arr)


def default_copy_device_array_to_host(arr: Any) -> np.ndarray:
    """Default host copy using the CUDA Driver API."""
    lib = _load_cuda_driver()
    data_ptr, shape, dtype, n_bytes, _owner = _resolve_device_array(lib, arr)
    host = np.empty(shape, dtype=dtype)
    if n_bytes > 0:
        _ensure_cuda_context(lib)
        _check_cu_err(lib, lib.cuMemcpyDtoH_v2(host.ctypes.data, ctypes.c_size_t(data_ptr), ctypes.c_size_t(n_bytes)))
    return host


def build_cuda_device_interop_funcs() -> dict[str, Callable]:
    """Build the default CUDA Driver API device interop callback table."""
    lib = _load_cuda_driver()

    def check_cu_err(err: int) -> None:
        _check_cu_err(lib, err)

    def check_cu_gl_register_err(err: int) -> None:
        if err == 0:
            return
        try:
            _check_cu_err(lib, err)
        except RuntimeError as exc:
            vendor = psb.get_render_engine_vendor_name()
            renderer = psb.get_render_engine_renderer_name()
            if vendor and "nvidia" not in vendor.lower():
                gl_desc = f"{vendor} / {renderer}" if renderer else vendor
                hint = (
                    f"{exc}\n"
                    f"Active OpenGL context is '{gl_desc}', not an NVIDIA OpenGL context. "
                    "CUDA-OpenGL interop requires OpenGL to be running on the NVIDIA driver."
                )
                if "d3d12" in renderer.lower():
                    hint += (
                        " CUDA-OpenGL interop is not supported under WSL2 (where OpenGL runs via Mesa D3D12 rather "
                        "than the NVIDIA driver); use native Windows or native Linux instead."
                    )
                elif psb.get_render_engine_backend_name() == "openGL3_egl":
                    hint += (
                        " A common cause on headless Linux servers is EGL falling back to Mesa when NVIDIA's "
                        "OpenGL/EGL userspace libraries (e.g. libnvidia-gl-<driver_version> providing "
                        "/usr/share/glvnd/egl_vendor.d/10_nvidia.json) are not installed."
                    )
                raise RuntimeError(hint) from None
            raise

    def ensure_cuda_context() -> None:
        _ensure_cuda_context(lib)

    def get_array_from_unknown_data(arr: Any) -> tuple[Any, ...]:
        return _resolve_device_array(lib, arr)

    def register_gl_buffer(native_id: int) -> ctypes.c_void_p:
        ensure_cuda_context()
        handle = ctypes.c_void_p()
        check_cu_gl_register_err(
            lib.cuGraphicsGLRegisterBuffer(
                ctypes.byref(handle),
                ctypes.c_uint(native_id),
                ctypes.c_uint(_CU_GRAPHICS_REGISTER_FLAGS_WRITE_DISCARD),
            )
        )
        return handle

    def register_gl_image_2d(native_id: int) -> ctypes.c_void_p:
        ensure_cuda_context()
        handle = ctypes.c_void_p()
        check_cu_gl_register_err(
            lib.cuGraphicsGLRegisterImage(
                ctypes.byref(handle),
                ctypes.c_uint(native_id),
                ctypes.c_uint(_GL_TEXTURE_2D),
                ctypes.c_uint(_CU_GRAPHICS_REGISTER_FLAGS_WRITE_DISCARD),
            )
        )
        return handle

    def register_gl_image_3d(native_id: int) -> ctypes.c_void_p:
        ensure_cuda_context()
        handle = ctypes.c_void_p()
        check_cu_gl_register_err(
            lib.cuGraphicsGLRegisterImage(
                ctypes.byref(handle),
                ctypes.c_uint(native_id),
                ctypes.c_uint(_GL_TEXTURE_3D),
                ctypes.c_uint(_CU_GRAPHICS_REGISTER_FLAGS_WRITE_DISCARD),
            )
        )
        return handle

    def unregister_resource(handle: ctypes.c_void_p) -> None:
        check_cu_err(lib.cuGraphicsUnregisterResource(handle))

    def map_resource_and_get_pointer(handle: ctypes.c_void_p) -> tuple[int, int]:
        res = ctypes.c_void_p(handle.value if isinstance(handle, ctypes.c_void_p) else handle)
        check_cu_err(lib.cuGraphicsMapResources(1, ctypes.byref(res), None))
        dev_ptr = ctypes.c_size_t()
        size = ctypes.c_size_t()
        check_cu_err(lib.cuGraphicsResourceGetMappedPointer_v2(ctypes.byref(dev_ptr), ctypes.byref(size), res))
        return int(dev_ptr.value), int(size.value)

    def map_resource_and_get_array(handle: ctypes.c_void_p) -> ctypes.c_void_p:
        res = ctypes.c_void_p(handle.value if isinstance(handle, ctypes.c_void_p) else handle)
        check_cu_err(lib.cuGraphicsMapResources(1, ctypes.byref(res), None))
        cu_arr = ctypes.c_void_p()
        check_cu_err(lib.cuGraphicsSubResourceGetMappedArray(ctypes.byref(cu_arr), res, 0, 0))
        return cu_arr

    def unmap_resource(handle: ctypes.c_void_p) -> None:
        res = ctypes.c_void_p(handle.value if isinstance(handle, ctypes.c_void_p) else handle)
        check_cu_err(lib.cuGraphicsUnmapResources(1, ctypes.byref(res), None))

    def get_array_info(cu_arr: ctypes.c_void_p) -> tuple[Any, Any, int]:
        arr_desc = _CUDA_ARRAY_DESCRIPTOR()
        check_cu_err(lib.cuArrayGetDescriptor_v2(ctypes.byref(arr_desc), cu_arr))
        ch_bytes = _CU_ARRAY_FORMAT_BYTES.get(int(arr_desc.Format), 0)
        ch_bits = ch_bytes * 8
        n_ch = int(arr_desc.NumChannels)
        desc = SimpleNamespace(
            x=ch_bits if n_ch >= 1 else 0,
            y=ch_bits if n_ch >= 2 else 0,
            z=ch_bits if n_ch >= 3 else 0,
            w=ch_bits if n_ch >= 4 else 0,
        )
        extent = SimpleNamespace(width=int(arr_desc.Width), height=int(arr_desc.Height), depth=0)
        return desc, extent, 0

    def get_array_info_3d(cu_arr: ctypes.c_void_p) -> tuple[Any, Any, int]:
        arr_desc = _CUDA_ARRAY3D_DESCRIPTOR()
        check_cu_err(lib.cuArray3DGetDescriptor_v2(ctypes.byref(arr_desc), cu_arr))
        ch_bytes = _CU_ARRAY_FORMAT_BYTES.get(int(arr_desc.Format), 0)
        ch_bits = ch_bytes * 8
        n_ch = int(arr_desc.NumChannels)
        desc = SimpleNamespace(
            x=ch_bits if n_ch >= 1 else 0,
            y=ch_bits if n_ch >= 2 else 0,
            z=ch_bits if n_ch >= 3 else 0,
            w=ch_bits if n_ch >= 4 else 0,
        )
        extent = SimpleNamespace(width=int(arr_desc.Width), height=int(arr_desc.Height), depth=int(arr_desc.Depth))
        return desc, extent, int(arr_desc.Flags)

    def memcpy(dst_ptr: int, src_ptr: int, size: int) -> None:
        check_cu_err(lib.cuMemcpyDtoD_v2(ctypes.c_size_t(dst_ptr), ctypes.c_size_t(src_ptr), ctypes.c_size_t(size)))

    def memcpy_2d(dst_array: ctypes.c_void_p, src_ptr: int, width_in_bytes: int, height: int) -> None:
        copy = _CUDA_MEMCPY2D()
        copy.srcMemoryType = _CU_MEMORYTYPE_DEVICE
        copy.srcDevice = ctypes.c_size_t(src_ptr)
        copy.srcPitch = ctypes.c_size_t(width_in_bytes)
        copy.dstMemoryType = _CU_MEMORYTYPE_ARRAY
        copy.dstArray = dst_array
        copy.WidthInBytes = ctypes.c_size_t(width_in_bytes)
        copy.Height = ctypes.c_size_t(height)
        check_cu_err(lib.cuMemcpy2D_v2(ctypes.byref(copy)))

    def memcpy_3d(dst_array: ctypes.c_void_p, src_ptr: int, width_in_bytes: int, height: int, depth: int) -> None:
        copy = _CUDA_MEMCPY3D()
        copy.srcMemoryType = _CU_MEMORYTYPE_DEVICE
        copy.srcDevice = ctypes.c_size_t(src_ptr)
        copy.srcPitch = ctypes.c_size_t(width_in_bytes)
        copy.srcHeight = ctypes.c_size_t(height)
        copy.dstMemoryType = _CU_MEMORYTYPE_ARRAY
        copy.dstArray = dst_array
        copy.WidthInBytes = ctypes.c_size_t(width_in_bytes)
        copy.Height = ctypes.c_size_t(height)
        copy.Depth = ctypes.c_size_t(depth)
        check_cu_err(lib.cuMemcpy3D_v2(ctypes.byref(copy)))

    return {
        "is_device_array": default_is_device_array,
        "copy_to_host": default_copy_device_array_to_host,
        "get_array_info": get_array_info,
        "get_array_info_3d": get_array_info_3d,
        "unmap_resource": unmap_resource,
        "register_gl_buffer": register_gl_buffer,
        "register_gl_image_2d": register_gl_image_2d,
        "register_gl_image_3d": register_gl_image_3d,
        "unregister_resource": unregister_resource,
        "map_resource_and_get_array": map_resource_and_get_array,
        "map_resource_and_get_pointer": map_resource_and_get_pointer,
        "get_array_ptr": get_array_from_unknown_data,
        "memcpy": memcpy,
        "memcpy_2d": memcpy_2d,
        "memcpy_3d": memcpy_3d,
    }
