#include "Eigen/Dense"

#include "polyscope/polyscope.h"

#include "polyscope/floating_quantities.h"
#include "polyscope/image_quantity.h"

#include "utils.h"

#include <nanobind/stl/array.h>

template <typename T>
constexpr size_t attributeElementSizeInBytes() {
  // ManagedBuffer<double> stores float32 on the GPU (RenderDataType::Float).
  if constexpr (std::is_same_v<T, double>) {
    return sizeof(float);
  } else {
    return sizeof(T);
  }
}

template <typename T>
nb::class_<ps::render::ManagedBuffer<T>> bind_managed_buffer_T(nb::module_& m, ps::ManagedBufferType t) {

  return nb::class_<ps::render::ManagedBuffer<T>>(m, ("ManagedBuffer_" + ps::typeName(t)).c_str())
      .def("size", &ps::render::ManagedBuffer<T>::size)
      .def("capacity", &ps::render::ManagedBuffer<T>::capacity)
      .def("set_capacity", &ps::render::ManagedBuffer<T>::setCapacity, nb::arg("new_capacity"))
      .def("resize", &ps::render::ManagedBuffer<T>::resize, nb::arg("new_size"))
      .def("get_allow_resize", &ps::render::ManagedBuffer<T>::getAllowResize)
      .def("has_device_buffer", &ps::render::ManagedBuffer<T>::hasDeviceBuffer)
      .def("get_texture_size", &ps::render::ManagedBuffer<T>::getTextureSize)
      .def("has_data", [](const ps::render::ManagedBuffer<T>& b) { return b.size() > 0; })
      .def("summary_string", &ps::render::ManagedBuffer<T>::summaryString)
      .def("get_buffer_type", [t](const ps::render::ManagedBuffer<T>&) { return t; })
      .def("get_device_buffer_type", &ps::render::ManagedBuffer<T>::getDeviceBufferType)
      .def("get_unique_id", [](const ps::render::ManagedBuffer<T>& s) { return s.uniqueID; })
      .def("get_generic_weak_handle",
           [](ps::render::ManagedBuffer<T>& s) {
             return s.getGenericWeakHandle();
           } /* intentionally let Python manage ownership */)
      .def("get_value", nb::overload_cast<size_t>(&ps::render::ManagedBuffer<T>::getValue))
      .def("get_value", nb::overload_cast<size_t, size_t>(&ps::render::ManagedBuffer<T>::getValue))
      .def("get_value", nb::overload_cast<size_t, size_t, size_t>(&ps::render::ManagedBuffer<T>::getValue))
      .def("mark_host_buffer_updated", &ps::render::ManagedBuffer<T>::markHostBufferUpdated)
      .def("get_device_buffer_size_in_bytes",
           [](ps::render::ManagedBuffer<T>& s) -> size_t {
             // Logical data size in bytes (currentSize * elementBytes for attributes, full texture size for textures).
             if (s.getDeviceBufferType() == polyscope::DeviceBufferType::Attribute) {
               return s.size() * attributeElementSizeInBytes<T>();
             } else {
               return s.getRenderTextureBuffer()->getSizeInBytes();
             }
           })
      .def("get_device_buffer_capacity_in_bytes",
           [](ps::render::ManagedBuffer<T>& s) -> size_t {
             // Allocated GPU storage size in bytes (managedCapacity * elementBytes for attributes).
             if (s.getDeviceBufferType() == polyscope::DeviceBufferType::Attribute) {
               return s.capacity() * attributeElementSizeInBytes<T>();
             } else {
               return s.getRenderTextureBuffer()->getSizeInBytes();
             }
           })
      .def("get_device_buffer_element_size_in_bytes",
           [](ps::render::ManagedBuffer<T>& s) -> size_t {
             if (s.getDeviceBufferType() == polyscope::DeviceBufferType::Attribute) {
               return attributeElementSizeInBytes<T>();
             } else {
               std::shared_ptr<polyscope::render::TextureBuffer> buff = s.getRenderTextureBuffer();
               return static_cast<size_t>(polyscope::sizeInBytes(buff->getFormat()));
             }
           })
      .def("get_native_render_attribute_buffer_ID",
           [](ps::render::ManagedBuffer<T>& s) { return s.getRenderAttributeBuffer()->getNativeBufferID(); })
      .def(
          "get_native_render_attribute_buffer_ID_for_overwrite",
          [](ps::render::ManagedBuffer<T>& s, size_t newSize) {
            return s.getRenderAttributeBufferForOverwrite(newSize)->getNativeBufferID();
          },
          nb::arg("new_size"))
      .def("get_native_render_texture_buffer_ID",
           [](ps::render::ManagedBuffer<T>& s) { return s.getRenderTextureBuffer()->getNativeBufferID(); })
      .def("mark_device_buffer_updated", &ps::render::ManagedBuffer<T>::markDeviceBufferUpdated)


      ;
}

template <typename T>
void ensure_update_size(ps::render::ManagedBuffer<T>& s, size_t n, const std::string& dimSuffix = "") {
  if (n != s.size()) {
    if (s.getAllowResize()) {
      s.resize(n);
    } else {
      ps::exception("bad update size, should be " + std::to_string(s.size()) + dimSuffix);
    }
  }
}

template <typename T>
void bind_scalar_buffer(nb::module_& m, ps::ManagedBufferType t) {
  bind_managed_buffer_T<T>(m, t).def(
      "update_data",
      [](ps::render::ManagedBuffer<T>& s, Eigen::Matrix<T, Eigen::Dynamic, 1>& d) {
        size_t n = static_cast<size_t>(d.rows());
        ensure_update_size(s, n);
        s.setDataHost(d.data(), n);
      },
      nb::arg("values"));
}

template <typename GLMT, typename ScalarT, int Dim>
void bind_vec_buffer(nb::module_& m, ps::ManagedBufferType t) {
  bind_managed_buffer_T<GLMT>(m, t).def(
      "update_data",
      [](ps::render::ManagedBuffer<GLMT>& s, Eigen::Matrix<ScalarT, Eigen::Dynamic, Dim>& d) {
        size_t n = static_cast<size_t>(d.rows());
        ensure_update_size(s, n, " x " + std::to_string(Dim));
        std::vector<GLMT> vals(n);
        for (size_t i = 0; i < n; i++) {
          GLMT v;
          for (int c = 0; c < Dim; c++) v[c] = d(static_cast<Eigen::Index>(i), c);
          vals[i] = v;
        }
        s.setDataHost(vals);
      },
      nb::arg("values"));
}

template <size_t K>
void bind_arr_vec3_buffer(nb::module_& m, ps::ManagedBufferType t) {
  using ArrT = std::array<glm::vec3, K>;
  bind_managed_buffer_T<ArrT>(m, t).def(
      "update_data",
      [](ps::render::ManagedBuffer<ArrT>& s, std::array<Eigen::Matrix<float, Eigen::Dynamic, 3>, K>& d) {
        size_t n = static_cast<size_t>(d[0].rows());
        for (size_t k = 1; k < K; k++) {
          if (static_cast<size_t>(d[k].rows()) != n) ps::exception("mismatched array sizes");
        }
        ensure_update_size(s, n, " x 3");
        std::vector<ArrT> vals(n);
        for (size_t i = 0; i < n; i++) {
          for (size_t k = 0; k < K; k++) {
            vals[i][k] = {d[k](static_cast<Eigen::Index>(i), 0), d[k](static_cast<Eigen::Index>(i), 1),
                          d[k](static_cast<Eigen::Index>(i), 2)};
          }
        }
        s.setDataHost(vals);
      },
      nb::arg("values"));
}

void bind_managed_buffer(nb::module_& m) {
  m.def("add_device_buffer_invalidation_callback", &ps::render::ManagedBufferBase::addDeviceBufferInvalidationCallback,
        nb::arg("cb"));
  m.def("remove_device_buffer_invalidation_callback",
        &ps::render::ManagedBufferBase::removeDeviceBufferInvalidationCallback, nb::arg("callback_id"));
  m.def(
      "with_temp_render_attribute_buffer_ID",
      [](const std::function<void(uint32_t)>& fn) {
        if (!ps::render::engine) ps::exception("Polyscope has not been initialized");
        std::shared_ptr<ps::render::AttributeBuffer> buf =
            ps::render::engine->generateAttributeBuffer(ps::RenderDataType::Float);
        buf->setData(std::vector<float>{0.0f});
        fn(buf->getNativeBufferID());
      },
      nb::arg("fn"));

  bind_scalar_buffer<float>(m, ps::ManagedBufferType::Float);
  bind_scalar_buffer<double>(m, ps::ManagedBufferType::Double);
  bind_vec_buffer<glm::vec2, float, 2>(m, ps::ManagedBufferType::Vec2);
  bind_vec_buffer<glm::vec3, float, 3>(m, ps::ManagedBufferType::Vec3);
  bind_vec_buffer<glm::vec4, float, 4>(m, ps::ManagedBufferType::Vec4);
  bind_arr_vec3_buffer<2>(m, ps::ManagedBufferType::Arr2Vec3);
  bind_arr_vec3_buffer<3>(m, ps::ManagedBufferType::Arr3Vec3);
  bind_arr_vec3_buffer<4>(m, ps::ManagedBufferType::Arr4Vec3);
  bind_scalar_buffer<uint32_t>(m, ps::ManagedBufferType::UInt32);
  bind_scalar_buffer<int32_t>(m, ps::ManagedBufferType::Int32);
  bind_vec_buffer<glm::uvec2, uint32_t, 2>(m, ps::ManagedBufferType::UVec2);
  bind_vec_buffer<glm::uvec3, uint32_t, 3>(m, ps::ManagedBufferType::UVec3);
  bind_vec_buffer<glm::uvec4, uint32_t, 4>(m, ps::ManagedBufferType::UVec4);
  bind_vec_buffer<glm::ivec2, int32_t, 2>(m, ps::ManagedBufferType::IVec2);
  bind_vec_buffer<glm::ivec3, int32_t, 3>(m, ps::ManagedBufferType::IVec3);
  bind_vec_buffer<glm::ivec4, int32_t, 4>(m, ps::ManagedBufferType::IVec4);
}
