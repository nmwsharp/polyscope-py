#pragma once

#include <nanobind/eigen/dense.h>
#include <nanobind/nanobind.h>
#include <nanobind/ndarray.h>
#include <nanobind/stl/function.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/pair.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>
#include <nanobind/stl/vector.h>

#include <glm/glm.hpp>

#include "Eigen/Dense"

#include "polyscope/image_quantity.h"

namespace nb = nanobind;
using namespace nb::literals;
namespace ps = polyscope;

// Some conversion helpers
template <typename T, int m, int n>
inline glm::mat<m, n, T> eigen2glm(const Eigen::Matrix<T, m, n>& mat_eigen) {
  glm::mat<m, n, T> mat_glm;
  for (int i = 0; i < m; ++i) {
    for (int j = 0; j < n; ++j) {
      mat_glm[j][i] = mat_eigen(i, j);
    }
  }
  return mat_glm;
}
template <typename T, int m>
inline glm::vec<m, T> eigen2glm(const Eigen::Matrix<T, m, 1>& vec_eigen) {
  glm::vec<m, T> vec_glm;
  for (int i = 0; i < m; ++i) {
    vec_glm[i] = vec_eigen(i);
  }
  return vec_glm;
}
template <typename T, int m, int n>
inline Eigen::Matrix<T, m, n> glm2eigen(const glm::mat<m, n, T>& mat_glm) {
  Eigen::Matrix<T, m, n> mat_eigen;
  for (int i = 0; i < m; ++i) {
    for (int j = 0; j < n; ++j) {
      mat_eigen(i, j) = mat_glm[j][i];
    }
  }
  return mat_eigen;
}
template <typename T, int m>
inline Eigen::Matrix<T, m, 1> glm2eigen(const glm::vec<m, T>& vec_glm) {
  Eigen::Matrix<T, m, 1> vec_eigen;
  for (int i = 0; i < m; ++i) {
    vec_eigen(i) = vec_glm[i];
  }
  return vec_eigen;
}

template <typename StructureT, typename T, typename C>
void def_get_managed_buffer(C& c, std::string postfix) {
  c.def(("get_buffer_" + postfix).c_str(),
        [](StructureT& s, std::string buffer_name) -> ps::render::ManagedBuffer<T>& {
          return s.template getManagedBuffer<T>(buffer_name);
        },
        "get managed buffer", nb::rv_policy::reference);
}

template <typename StructureT, typename T, typename C>
void def_get_quantity_managed_buffer(C& c, std::string postfix) {
  c.def(("get_quantity_buffer_" + postfix).c_str(),
        [](StructureT& s, std::string quantity_name, std::string buffer_name) -> ps::render::ManagedBuffer<T>& {
          ps::Quantity* qPtr = s.getQuantity(quantity_name);
          if (qPtr) {
            return qPtr->template getManagedBuffer<T>(buffer_name);
          }
          ps::FloatingQuantity* fqPtr = s.getFloatingQuantity(quantity_name);
          if (fqPtr) {
            return fqPtr->template getManagedBuffer<T>(buffer_name);
          }
          ps::exception("structure " + s.name + " has no quantity " + quantity_name);

          // this line should be unreachable, it is here to convince the compiler that we don't need a return value
          // here, to silence warnings
          throw std::logic_error("structure has no such quantity");
        },
        "get quantity managed buffer", nb::rv_policy::reference);
}


template <typename StructureT, typename T, typename C>
void def_all_managed_buffer_funcs(C& c, ps::ManagedBufferType t) {
  def_get_managed_buffer<StructureT, T>(c, ps::typeName(t));
  def_get_quantity_managed_buffer<StructureT, T>(c, ps::typeName(t));
}


// Add common bindings for structures
template <typename StructureT>
nb::class_<StructureT, ps::Structure> bindStructure(nb::module_& m, std::string name) {

  nb::class_<StructureT, ps::Structure> s(m, name.c_str());
  s
      // quantites
      .def("remove_all_quantities", &StructureT::removeAllQuantities, "Remove all quantities")
      .def("remove_quantity", &StructureT::removeQuantity, nb::arg("name"), nb::arg("errorIfAbsent") = false,
           "Remove a quantity")


      // floating quantites
      .def("add_scalar_image_quantity", &StructureT::template addScalarImageQuantity<Eigen::VectorXf>, nb::arg("name"),
           nb::arg("dimX"), nb::arg("dimY"), nb::arg("values"), nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft,
           nb::arg("type") = ps::DataType::STANDARD, nb::rv_policy::reference)
      .def("add_color_image_quantity", &StructureT::template addColorImageQuantity<Eigen::MatrixXf>, nb::arg("name"),
           nb::arg("dimX"), nb::arg("dimY"), nb::arg("values_rgb"), nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft,
           nb::rv_policy::reference)
      .def("add_color_alpha_image_quantity", &StructureT::template addColorAlphaImageQuantity<Eigen::MatrixXf>,
           nb::arg("name"), nb::arg("dimX"), nb::arg("dimY"), nb::arg("values_rgba"),
           nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft, nb::rv_policy::reference)
      .def("add_integer_label_quantity",
           &StructureT::template addIntegerLabelQuantity<Eigen::MatrixXf, Eigen::VectorXi>, nb::arg("name"),
           nb::arg("positions"), nb::arg("values"), nb::rv_policy::reference)
      .def("add_depth_render_image_quantity",
           &StructureT::template addDepthRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf>, nb::arg("name"),
           nb::arg("dimX"), nb::arg("dimY"), nb::arg("depthData"), nb::arg("normalData"),
           nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft, nb::rv_policy::reference)
      .def("add_color_render_image_quantity",
           &StructureT::template addColorRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf, Eigen::MatrixXf>,
           nb::arg("name"), nb::arg("dimX"), nb::arg("dimY"), nb::arg("depthData"), nb::arg("normalData"),
           nb::arg("colorData"), nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft, nb::rv_policy::reference)
      .def("add_scalar_render_image_quantity",
           &StructureT::template addScalarRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf, Eigen::VectorXf>,
           nb::arg("name"), nb::arg("dimX"), nb::arg("dimY"), nb::arg("depthData"), nb::arg("normalData"),
           nb::arg("scalarData"), nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft,
           nb::arg("type") = ps::DataType::STANDARD, nb::rv_policy::reference)
      .def("add_raw_color_render_image_quantity",
           &StructureT::template addRawColorRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf>, nb::arg("name"),
           nb::arg("dimX"), nb::arg("dimY"), nb::arg("depthData"), nb::arg("colorData"),
           nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft, nb::rv_policy::reference)
      .def("add_raw_color_alpha_render_image_quantity",
           &StructureT::template addRawColorAlphaRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf>, nb::arg("name"),
           nb::arg("dimX"), nb::arg("dimY"), nb::arg("depthData"), nb::arg("colorData"),
           nb::arg("imageOrigin") = ps::ImageOrigin::UpperLeft, nb::rv_policy::reference)

      ;

  // managed buffer things
  def_all_managed_buffer_funcs<StructureT, float>(s, ps::ManagedBufferType::Float);
  def_all_managed_buffer_funcs<StructureT, double>(s, ps::ManagedBufferType::Double);

  def_all_managed_buffer_funcs<StructureT, glm::vec2>(s, ps::ManagedBufferType::Vec2);
  def_all_managed_buffer_funcs<StructureT, glm::vec3>(s, ps::ManagedBufferType::Vec3);
  def_all_managed_buffer_funcs<StructureT, glm::vec4>(s, ps::ManagedBufferType::Vec4);

  def_all_managed_buffer_funcs<StructureT, std::array<glm::vec3, 2>>(s, ps::ManagedBufferType::Arr2Vec3);
  def_all_managed_buffer_funcs<StructureT, std::array<glm::vec3, 3>>(s, ps::ManagedBufferType::Arr3Vec3);
  def_all_managed_buffer_funcs<StructureT, std::array<glm::vec3, 4>>(s, ps::ManagedBufferType::Arr4Vec3);

  def_all_managed_buffer_funcs<StructureT, uint32_t>(s, ps::ManagedBufferType::UInt32);
  def_all_managed_buffer_funcs<StructureT, int32_t>(s, ps::ManagedBufferType::Int32);

  def_all_managed_buffer_funcs<StructureT, glm::uvec2>(s, ps::ManagedBufferType::UVec2);
  def_all_managed_buffer_funcs<StructureT, glm::uvec3>(s, ps::ManagedBufferType::UVec3);
  def_all_managed_buffer_funcs<StructureT, glm::uvec4>(s, ps::ManagedBufferType::UVec4);
  def_all_managed_buffer_funcs<StructureT, glm::ivec2>(s, ps::ManagedBufferType::IVec2);
  def_all_managed_buffer_funcs<StructureT, glm::ivec3>(s, ps::ManagedBufferType::IVec3);
  def_all_managed_buffer_funcs<StructureT, glm::ivec4>(s, ps::ManagedBufferType::IVec4);

  s.def("has_buffer_type", &ps::Structure::hasManagedBufferType, "has managed buffer type");

  s.def(
      "has_quantity_buffer_type",
      [](StructureT& s, std::string quantity_name, std::string buffer_name) {
        ps::Quantity* qPtr = s.getQuantity(quantity_name);
        if (qPtr) {
          return qPtr->hasManagedBufferType(buffer_name);
        }
        ps::FloatingQuantity* fqPtr = s.getFloatingQuantity(quantity_name);
        if (fqPtr) {
          return fqPtr->hasManagedBufferType(buffer_name);
        }
        return std::make_tuple(false, ps::ManagedBufferType::Float);
      },
      "has quantity managed buffer type");


  // clang-format on
  return s;
}

// Common bindings for quantities that do not fall in to a more specific quantity below
template <typename Q, typename BaseT = ps::Quantity>
nb::class_<Q, BaseT> bindQuantity(nb::module_& m, std::string name) {
  return nb::class_<Q, BaseT>(m, name.c_str()).def("set_enabled", &Q::setEnabled, nb::arg("val") = true, "Set enabled");
}


// Add common bindings for all scalar quantities
template <typename ScalarQ, typename BaseT = ps::Quantity>
nb::class_<ScalarQ, BaseT> bindScalarQuantity(nb::module_& m, std::string name) {
  return bindQuantity<ScalarQ, BaseT>(m, name.c_str())
      .def("set_color_map", &ScalarQ::setColorMap, "Set color map")
      .def("get_color_map", &ScalarQ::getColorMap, "Get color map")
      .def(
          "set_map_range",
          [](ScalarQ& self, std::tuple<float, float> vals) {
            self.setMapRange({std::get<0>(vals), std::get<1>(vals)});
          },
          "Set map range")
      .def("get_map_range", &ScalarQ::getMapRange, "Get map range")
      .def("reset_map_range", &ScalarQ::resetMapRange, "Reset map range to data range")
      .def("get_data_range", &ScalarQ::getDataRange, "Get data range")
      .def("set_onscreen_colorbar_enabled", &ScalarQ::setOnscreenColorbarEnabled, "Set onscreen color bar enabled")
      .def("get_onscreen_colorbar_enabled", &ScalarQ::getOnscreenColorbarEnabled, "Get onscreen color bar enabled")
      .def("set_onscreen_colorbar_location", &ScalarQ::setOnscreenColorbarLocation, "Set onscreen color bar location")
      .def("get_onscreen_colorbar_location", &ScalarQ::getOnscreenColorbarLocation, "Get onscreen color bar location")
      .def("export_colorbar_to_svg", &ScalarQ::exportColorbarToSVG, "Export colorbar to SVG")
      .def("set_isolines_enabled", &ScalarQ::setIsolinesEnabled, "Set isolines enabled")
      .def("get_isolines_enabled", &ScalarQ::getIsolinesEnabled, "Get isolines enabled")
      .def("set_isoline_style", &ScalarQ::setIsolineStyle, "Set isoline style")
      .def("get_isoline_style", &ScalarQ::getIsolineStyle, "Get isoline style")
      .def("set_isoline_period", &ScalarQ::setIsolinePeriod, nb::arg("size"), nb::arg("is_relative") = false,
           "Set isoline period")
      .def("get_isoline_period", &ScalarQ::getIsolinePeriod, "Get isoline period")
      .def("set_isoline_width", &ScalarQ::setIsolineWidth, nb::arg("size"), nb::arg("is_relative") = false,
           "Set isoline width")                                                 // deprecated
      .def("get_isoline_width", &ScalarQ::getIsolineWidth, "Get isoline width") // deprecated
      .def("set_isoline_darkness", &ScalarQ::setIsolineDarkness, "Set isoline darkness")
      .def("get_isoline_darkness", &ScalarQ::getIsolineDarkness, "Get isoline darkness")
      .def("set_isoline_contour_thickness", &ScalarQ::setIsolineContourThickness, "Set isoline contour thickness")
      .def("get_isoline_contour_thickness", &ScalarQ::getIsolineContourThickness, "Get isoline contour thickness")
      .def_ro("values", &ScalarQ::values, nb::rv_policy::reference)
      .def("update_data", [](ScalarQ& q, const Eigen::VectorXf& vals) { q.updateData(vals); }, nb::arg("values"))
      .def("reserve_capacity", &ScalarQ::reserveCapacity, nb::arg("new_capacity"));
}

template <typename VolumeMeshVertexScalarQuantity>
nb::class_<VolumeMeshVertexScalarQuantity, ps::Quantity> bindVMVScalarQuantity(nb::module_& m, std::string name) {
  return bindScalarQuantity<VolumeMeshVertexScalarQuantity>(m, name.c_str())
      .def("set_level_set_enabled", &VolumeMeshVertexScalarQuantity::setEnabledLevelSet,
           "Set level set rendering enabled")
      .def(
          "get_level_set_enabled", [](const VolumeMeshVertexScalarQuantity& q) { return q.isDrawingLevelSet; },
          "Get level set rendering enabled")
      .def("set_level_set_value", &VolumeMeshVertexScalarQuantity::setLevelSetValue, "Set level set value")
      .def(
          "get_level_set_value", [](const VolumeMeshVertexScalarQuantity& q) { return q.levelSetValue; },
          "Get level set value")
      .def("set_level_set_visible_quantity", &VolumeMeshVertexScalarQuantity::setLevelSetVisibleQuantity,
           "Set quantity to show on level set");
}

// Add common bindings for all color quantities
template <typename ColorQ, typename BaseT = ps::Quantity>
nb::class_<ColorQ, BaseT> bindColorQuantity(nb::module_& m, std::string name) {
  return bindQuantity<ColorQ, BaseT>(m, name.c_str())
      .def_ro("colors", &ColorQ::colors, nb::rv_policy::reference)
      .def("update_data", [](ColorQ& q, const Eigen::MatrixXf& vals) { q.updateData(vals); }, nb::arg("values"))
      .def("reserve_capacity", &ColorQ::reserveCapacity, nb::arg("new_capacity"));
}

// Add common bindings for all vector quantities
template <typename VectorQ>
nb::class_<VectorQ, ps::Quantity> bindVectorQuantityBase(nb::module_& m, std::string name) {
  return bindQuantity<VectorQ>(m, name.c_str())
      .def("set_length", &VectorQ::setVectorLengthScale, nb::arg("new_length"), nb::arg("is_relative") = true,
           "Set length")
      .def("get_length", &VectorQ::getVectorLengthScale, "Get length")
      .def("set_length_range", &VectorQ::setVectorLengthRange, "Set length range")
      .def("get_length_range", &VectorQ::getVectorLengthRange, "Get length range")
      .def("set_radius", &VectorQ::setVectorRadius, nb::arg("val"), nb::arg("is_relative") = true, "Set radius")
      .def("get_radius", &VectorQ::getVectorRadius, "Get radius")
      .def("set_color", &VectorQ::setVectorColor, "Set color")
      .def("get_color", &VectorQ::getVectorColor, "Get color")
      .def("set_material", &VectorQ::setMaterial, "Set material")
      .def("get_material", &VectorQ::getMaterial, "Get material");
}

// Add common bindings for 3D vector quantities
template <typename VectorQ>
nb::class_<VectorQ, ps::Quantity> bindVectorQuantity(nb::module_& m, std::string name) {
  return bindVectorQuantityBase<VectorQ>(m, name.c_str())
      .def_ro("values", &VectorQ::vectors, nb::rv_policy::reference)
      .def("update_data", &VectorQ::template updateData<Eigen::MatrixXf>, nb::arg("values"))
      .def("update_data_2d", &VectorQ::template updateData2D<Eigen::MatrixXf>, nb::arg("values"))
      .def("reserve_capacity", &VectorQ::reserveCapacity, nb::arg("new_capacity"));
}

// Add common bindings for 2D/tangent vector quantities
template <typename VectorQ>
nb::class_<VectorQ, ps::Quantity> bindTangentVectorQuantity(nb::module_& m, std::string name) {
  return bindVectorQuantityBase<VectorQ>(m, name.c_str())
      .def_ro("values", &VectorQ::tangentVectors, nb::rv_policy::reference)
      .def_ro("tangent_basis_x", &VectorQ::tangentBasisX, nb::rv_policy::reference)
      .def_ro("tangent_basis_y", &VectorQ::tangentBasisY, nb::rv_policy::reference)
      .def("update_data", &VectorQ::template updateData<Eigen::MatrixXf>, nb::arg("values"))
      .def("update_tangent_basis", &VectorQ::template updateTangentBasis<Eigen::MatrixXf, Eigen::MatrixXf>,
           nb::arg("basis_x"), nb::arg("basis_y"));
}

// Add common bindings for all parameterization quantities
template <typename ParamQ>
nb::class_<ParamQ, ps::Quantity> bindParameterizationQuantity(nb::module_& m, std::string name) {
  return bindQuantity<ParamQ>(m, name.c_str())
      .def("set_style", &ParamQ::setStyle, "Set style")
      .def("get_style", &ParamQ::getStyle, "Get style")
      .def("set_grid_colors", &ParamQ::setGridColors, "Set grid colors")
      .def("get_grid_colors", &ParamQ::getGridColors, "Get grid colors")
      .def("set_checker_colors", &ParamQ::setCheckerColors, "Set checker colors")
      .def("get_checker_colors", &ParamQ::getCheckerColors, "Get checker colors")
      .def("set_checker_size", &ParamQ::setCheckerSize, "Set checker size")
      .def("get_checker_size", &ParamQ::getCheckerSize, "Get checker size")
      .def("set_color_map", &ParamQ::setColorMap, "Set color map")
      .def("get_color_map", &ParamQ::getColorMap, "Get color map")
      .def_ro("coords", &ParamQ::coords, nb::rv_policy::reference)
      .def("update_coords", &ParamQ::template updateCoords<Eigen::MatrixXf>, nb::arg("coords"))
      .def("reserve_capacity", &ParamQ::reserveCapacity, nb::arg("new_capacity"));
}

// Add common bindings for all texture map quantities
// (this one is 'additive', )
template <typename TextureQ, typename ClassT>
void addTextureMapQuantityBindings(ClassT& boundTextureQ) {
  boundTextureQ.def("set_filter_mode", &TextureQ::setFilterMode, "Set filter mode")
      .def("get_filter_mode", &TextureQ::getFilterMode, "Get filter mode");
}
