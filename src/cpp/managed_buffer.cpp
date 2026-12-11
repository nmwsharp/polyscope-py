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
      .def("has_device_buffer", &ps::render::ManagedBuffer<T>::hasDeviceBuffer)
      .def("get_texture_size", &ps::render::ManagedBuffer<T>::getTextureSize)
      .def("has_data", [](const ps::render::ManagedBuffer<T>& b) { return b.size() > 0; })
      .def("summary_string", &ps::render::ManagedBuffer<T>::summaryString)
      .def("get_device_buffer_type", &ps::render::ManagedBuffer<T>::getDeviceBufferType)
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

// clang-format off
void bind_managed_buffer(nb::module_& m) {

  // explicit template instantiations
  
  bind_managed_buffer_T<float>(m, ps::ManagedBufferType::Float)
    .def("update_data", [](ps::render::ManagedBuffer<float>& s, Eigen::VectorXf& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()));
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, d(static_cast<Eigen::Index>(i)));
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

  bind_managed_buffer_T<double>(m, ps::ManagedBufferType::Double)
    .def("update_data", [](ps::render::ManagedBuffer<double>& s, Eigen::VectorXd& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()));
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, d(static_cast<Eigen::Index>(i)));
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

  bind_managed_buffer_T<glm::vec2>(m, ps::ManagedBufferType::Vec2)
    .def("update_data", [](ps::render::ManagedBuffer<glm::vec2>& s, Eigen::Matrix<float, Eigen::Dynamic, 2>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 2");
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, {d(static_cast<Eigen::Index>(i),0), d(static_cast<Eigen::Index>(i),1)});
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

  bind_managed_buffer_T<glm::vec3>(m, ps::ManagedBufferType::Vec3)
    .def("update_data", [](ps::render::ManagedBuffer<glm::vec3>& s, Eigen::Matrix<float, Eigen::Dynamic, 3>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 3");
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, {d(static_cast<Eigen::Index>(i),0), d(static_cast<Eigen::Index>(i),1), d(static_cast<Eigen::Index>(i),2)});
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

  bind_managed_buffer_T<glm::vec4>(m, ps::ManagedBufferType::Vec4)
    .def("update_data", [](ps::render::ManagedBuffer<glm::vec4>& s, Eigen::Matrix<float, Eigen::Dynamic, 4>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size() || d.cols() != 4) {
        ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 4");
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, {d(static_cast<Eigen::Index>(i),0), d(static_cast<Eigen::Index>(i),1), d(static_cast<Eigen::Index>(i),2), d(static_cast<Eigen::Index>(i),3)});
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;
  
  bind_managed_buffer_T<std::array<glm::vec3,2>>(m, ps::ManagedBufferType::Arr2Vec3)
    .def("update_data", [](ps::render::ManagedBuffer<std::array<glm::vec3,2>>& s, std::array<Eigen::Matrix<float, Eigen::Dynamic, 3>,2>& d, bool allowResize) {
      size_t newSize = static_cast<size_t>(d[0].rows());
      for(uint32_t k = 0; k < 2; k++) {
        if (allowResize) {
          if (static_cast<size_t>(d[k].rows()) != newSize) ps::exception("mismatched array sizes");
        } else if (static_cast<size_t>(d[k].rows()) != s.size()) {
          ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 3");
        }
      }
      if (allowResize) s.resize(newSize);
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) {
        std::array<glm::vec3, 2> val;
        for(uint32_t k = 0; k < 2; k++) val[k] = {d[k](static_cast<Eigen::Index>(i),0), d[k](static_cast<Eigen::Index>(i),1), d[k](static_cast<Eigen::Index>(i),2)};
        s.setHostValue(i, val);
      }
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;


  bind_managed_buffer_T<std::array<glm::vec3,3>>(m, ps::ManagedBufferType::Arr3Vec3)
    .def("update_data", [](ps::render::ManagedBuffer<std::array<glm::vec3,3>>& s, std::array<Eigen::Matrix<float, Eigen::Dynamic, 3>,3>& d, bool allowResize) {
      size_t newSize = static_cast<size_t>(d[0].rows());
      for(uint32_t k = 0; k < 3; k++) {
        if (allowResize) {
          if (static_cast<size_t>(d[k].rows()) != newSize) ps::exception("mismatched array sizes");
        } else if (static_cast<size_t>(d[k].rows()) != s.size()) {
          ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 3");
        }
      }
      if (allowResize) s.resize(newSize);
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) {
        std::array<glm::vec3, 3> val;
        for(uint32_t k = 0; k < 3; k++) val[k] = {d[k](static_cast<Eigen::Index>(i),0), d[k](static_cast<Eigen::Index>(i),1), d[k](static_cast<Eigen::Index>(i),2)};
        s.setHostValue(i, val);
      }
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

  bind_managed_buffer_T<std::array<glm::vec3,4>>(m, ps::ManagedBufferType::Arr4Vec3)
    .def("update_data", [](ps::render::ManagedBuffer<std::array<glm::vec3,4>>& s, std::array<Eigen::Matrix<float, Eigen::Dynamic, 3>,4>& d, bool allowResize) {
      size_t newSize = static_cast<size_t>(d[0].rows());
      for(uint32_t k = 0; k < 4; k++) {
        if (allowResize) {
          if (static_cast<size_t>(d[k].rows()) != newSize) ps::exception("mismatched array sizes");
        } else if (static_cast<size_t>(d[k].rows()) != s.size()) {
          ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 3");
        }
      }
      if (allowResize) s.resize(newSize);
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) {
        std::array<glm::vec3, 4> val;
        for(uint32_t k = 0; k < 4; k++) val[k] = {d[k](static_cast<Eigen::Index>(i),0), d[k](static_cast<Eigen::Index>(i),1), d[k](static_cast<Eigen::Index>(i),2)};
        s.setHostValue(i, val);
      }
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;
  
  bind_managed_buffer_T<uint32_t>(m, ps::ManagedBufferType::UInt32)
    .def("update_data", [](ps::render::ManagedBuffer<uint32_t>& s, Eigen::Matrix<uint32_t, Eigen::Dynamic, 1>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()));
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, d(static_cast<Eigen::Index>(i)));
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

  bind_managed_buffer_T<int32_t>(m, ps::ManagedBufferType::Int32)
    .def("update_data", [](ps::render::ManagedBuffer<int32_t>& s, Eigen::Matrix<int32_t, Eigen::Dynamic, 1>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()));
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, d(static_cast<Eigen::Index>(i)));
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;
  
  bind_managed_buffer_T<glm::uvec2>(m, ps::ManagedBufferType::UVec2)
    .def("update_data", [](ps::render::ManagedBuffer<glm::uvec2>& s, Eigen::Matrix<uint32_t, Eigen::Dynamic, 2>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 2");
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, {d(static_cast<Eigen::Index>(i),0), d(static_cast<Eigen::Index>(i),1)});
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;


  bind_managed_buffer_T<glm::uvec3>(m, ps::ManagedBufferType::UVec3)
    .def("update_data", [](ps::render::ManagedBuffer<glm::uvec3>& s, Eigen::Matrix<uint32_t, Eigen::Dynamic, 3>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 3");
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, {d(static_cast<Eigen::Index>(i),0), d(static_cast<Eigen::Index>(i),1), d(static_cast<Eigen::Index>(i),2)});
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

  bind_managed_buffer_T<glm::uvec4>(m, ps::ManagedBufferType::UVec4)
    .def("update_data", [](ps::render::ManagedBuffer<glm::uvec4>& s, Eigen::Matrix<uint32_t, Eigen::Dynamic, 4>& d, bool allowResize) {
      if (allowResize) {
        s.resize(static_cast<size_t>(d.rows()));
      } else if (static_cast<size_t>(d.rows()) != s.size()) {
        ps::exception("bad update size, should be " + std::to_string(s.size()) + " x 4");
      }
      s.ensureHostBufferPopulated();
      for(size_t i = 0; i < s.size(); i++) s.setHostValue(i, {d(static_cast<Eigen::Index>(i),0), d(static_cast<Eigen::Index>(i),1), d(static_cast<Eigen::Index>(i),2), d(static_cast<Eigen::Index>(i),3)});
      s.markHostBufferUpdated();
    }, nb::arg("values"), nb::arg("allow_resize") = false)
  ;

}
