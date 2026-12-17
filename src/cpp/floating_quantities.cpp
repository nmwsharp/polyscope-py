#include "Eigen/Dense"

#include "polyscope/polyscope.h"

#include "polyscope/floating_quantities.h"
#include "polyscope/image_quantity.h"

#include "utils.h"

// clang-format off
void bind_floating_quantities(nb::module_& m) {

  // == Global floating quantity management

  // global floating quantity structure
  bindStructure<ps::FloatingQuantityStructure >(m, "FloatingQuantityStructure");
  m.def("get_global_floating_quantity_structure", &ps::getGlobalFloatingQuantityStructure, nb::rv_policy::reference);

  m.def("remove_floating_quantity", &ps::removeFloatingQuantity);
  m.def("remove_all_floating_quantities", &ps::removeAllFloatingQuantities);

  // == Image floating quantities

  bindQuantity<ps::ImageQuantity>(m, "ImageQuantity")
      .def("set_show_fullscreen", &ps::ImageQuantity::setShowFullscreen)
      .def("get_show_fullscreen", &ps::ImageQuantity::getShowFullscreen)
      .def("set_show_in_imgui_window", &ps::ImageQuantity::setShowInImGuiWindow)
      .def("get_show_in_imgui_window", &ps::ImageQuantity::getShowInImGuiWindow)
      .def("set_show_in_camera_billboard", &ps::ImageQuantity::setShowInCameraBillboard)
      .def("get_show_in_camera_billboard", &ps::ImageQuantity::getShowInCameraBillboard)
      .def("set_transparency", &ps::ImageQuantity::setTransparency)
      .def("get_transparency", &ps::ImageQuantity::getTransparency);

  bindScalarQuantity<ps::ScalarImageQuantity, ps::ImageQuantity>(m, "ScalarImageQuantity");

  // this should really be bindColorQuantity, but currently ColorImageQuantity does not inherit from it
  // (same below as well)
  bindQuantity<ps::ColorImageQuantityBase, ps::ImageQuantity>(m, "ColorImageQuantityBase");

  bindQuantity<ps::ColorImageQuantity, ps::ColorImageQuantityBase>(m, "ColorImageQuantity")
      .def_ro("colors", &ps::ColorImageQuantity::colors, nb::rv_policy::reference)
      .def("update_data", &ps::ColorImageQuantity::updateData<Eigen::MatrixXf>, nb::arg("values"));

  bindQuantity<ps::ColorAlphaImageQuantity, ps::ColorImageQuantityBase>(m, "ColorAlphaImageQuantity")
      .def_ro("colors", &ps::ColorAlphaImageQuantity::colors, nb::rv_policy::reference)
      .def("update_data", &ps::ColorAlphaImageQuantity::updateData<Eigen::MatrixXf>, nb::arg("values"))
      .def("set_is_premultiplied", &ps::ColorAlphaImageQuantity::setIsPremultiplied)
      .def("get_is_premultiplied", &ps::ColorAlphaImageQuantity::getIsPremultiplied);

  // global / free-floating adders
  m.def("add_scalar_image_quantity", &ps::addScalarImageQuantity<Eigen::VectorXf>, 
        nb::rv_policy::reference);
  m.def("add_color_image_quantity", &ps::addColorImageQuantity<Eigen::MatrixXf>, 
        nb::rv_policy::reference);
  m.def("add_color_alpha_image_quantity", &ps::addColorAlphaImageQuantity<Eigen::MatrixXf>,
        nb::rv_policy::reference);

  // == Integer labels

  // (the appearance options are all on the common base class)
  bindQuantity<ps::IntegerLabelQuantityBase>(m, "IntegerLabelQuantityBase")
    .def("set_color", &ps::IntegerLabelQuantityBase::setColor, "Set color")
    .def("get_color", [](ps::IntegerLabelQuantityBase& q) { return glm2eigen(q.getColor()); })
    .def("set_background_color", &ps::IntegerLabelQuantityBase::setBackgroundColor, "Set background color")
    .def("get_background_color", [](ps::IntegerLabelQuantityBase& q) { return glm2eigen(q.getBackgroundColor()); })
    .def("set_size", &ps::IntegerLabelQuantityBase::setSize, "Set size")
    .def("get_size", &ps::IntegerLabelQuantityBase::getSize)
    .def("set_depth_offset", [](ps::IntegerLabelQuantityBase& q, float val, bool isRelative) {
           q.setDepthOffset(isRelative ? ps::relativeValue(val) : ps::absoluteValue(val));
         }, "val"_a, "is_relative"_a = true)
    .def("set_label_depth_offset", &ps::IntegerLabelQuantityBase::setLabelDepthOffset)
    .def("n_labels", &ps::IntegerLabelQuantityBase::nLabels)
    .def_prop_ro("positions",
                 [](ps::IntegerLabelQuantityBase& q) -> ps::render::ManagedBuffer<glm::vec3>& { return q.positions; },
                 nb::rv_policy::reference)
    ;
  nb::class_<ps::IntegerLabelQuantity, ps::IntegerLabelQuantityBase>(m, "IntegerLabelQuantity")
    .def_ro("values", &ps::IntegerLabelQuantity::values, nb::rv_policy::reference)
    .def("update_data", &ps::IntegerLabelQuantity::updateData<Eigen::MatrixXf, Eigen::VectorXi>,
         nb::arg("positions"), nb::arg("values"))
    .def("update_positions", &ps::IntegerLabelQuantity::updatePositions<Eigen::MatrixXf>, nb::arg("positions"))
    .def("update_values", &ps::IntegerLabelQuantity::updateValues<Eigen::VectorXi>, nb::arg("values"))
    .def("reserve_capacity", &ps::IntegerLabelQuantity::reserveCapacity, nb::arg("new_capacity"));
  nb::class_<ps::IndexLabelQuantity, ps::IntegerLabelQuantityBase>(m, "IndexLabelQuantity");

  // == Render image floating quantities

  bindQuantity<ps::RenderImageQuantityBase>(m, "RenderImageQuantityBase")
      .def_ro("depths", &ps::RenderImageQuantityBase::depths, nb::rv_policy::reference)
      .def_ro("normals", &ps::RenderImageQuantityBase::normals, nb::rv_policy::reference)
      .def("set_transparency", &ps::RenderImageQuantityBase::setTransparency, "Set transparency", nb::rv_policy::reference)
      .def("get_transparency", &ps::RenderImageQuantityBase::getTransparency, "Get transparency")
      .def("set_allow_fullscreen_compositing", &ps::RenderImageQuantityBase::setAllowFullscreenCompositing, nb::rv_policy::reference)
      .def("get_allow_fullscreen_compositing", &ps::RenderImageQuantityBase::getAllowFullscreenCompositing);

  bindQuantity<ps::DepthRenderImageQuantity, ps::RenderImageQuantityBase>(m, "DepthRenderImageQuantity")
      .def("update_buffers", &ps::DepthRenderImageQuantity::updateBuffers<Eigen::VectorXf, Eigen::MatrixXf>,
           nb::arg("depth_values"), nb::arg("normal_values"))
      .def("set_material", &ps::DepthRenderImageQuantity::setMaterial, "Set material", nb::rv_policy::reference)
      .def("get_material", &ps::DepthRenderImageQuantity::getMaterial, "Get material")
      .def("set_color", &ps::DepthRenderImageQuantity::setColor, "Set color", nb::rv_policy::reference)
      .def("get_color", &ps::DepthRenderImageQuantity::getColor, "Get color");

  bindQuantity<ps::ColorRenderImageQuantity, ps::RenderImageQuantityBase>(m, "ColorRenderImageQuantity")
      .def_ro("colors", &ps::ColorRenderImageQuantity::colors, nb::rv_policy::reference)
      .def("update_buffers", &ps::ColorRenderImageQuantity::updateBuffers<Eigen::VectorXf, Eigen::MatrixXf, Eigen::MatrixXf>,
           nb::arg("depth_values"), nb::arg("normal_values"), nb::arg("color_values"))
      .def("set_material", &ps::ColorRenderImageQuantity::setMaterial, "Set material", nb::rv_policy::reference)
      .def("get_material", &ps::ColorRenderImageQuantity::getMaterial, "Get material");

  bindScalarQuantity<ps::ScalarRenderImageQuantity, ps::RenderImageQuantityBase>(m, "ScalarRenderImageQuantity")
      .def("update_buffers", &ps::ScalarRenderImageQuantity::updateBuffers<Eigen::VectorXf, Eigen::MatrixXf, Eigen::VectorXf>,
           nb::arg("depth_values"), nb::arg("normal_values"), nb::arg("scalar_values"))
      .def("set_material", &ps::ScalarRenderImageQuantity::setMaterial, "Set material", nb::rv_policy::reference)
      .def("get_material", &ps::ScalarRenderImageQuantity::getMaterial, "Get material");

  bindQuantity<ps::RawColorRenderImageQuantity, ps::RenderImageQuantityBase>(m, "RawColorRenderImageQuantity")
      .def_ro("colors", &ps::RawColorRenderImageQuantity::colors, nb::rv_policy::reference)
      .def("update_buffers", &ps::RawColorRenderImageQuantity::updateBuffers<Eigen::VectorXf, Eigen::MatrixXf>,
           nb::arg("depth_values"), nb::arg("color_values"));

  bindQuantity<ps::RawColorAlphaRenderImageQuantity, ps::RenderImageQuantityBase>(m, "RawColorAlphaRenderImageQuantity")
      .def_ro("colors", &ps::RawColorAlphaRenderImageQuantity::colors, nb::rv_policy::reference)
      .def("update_buffers", &ps::RawColorAlphaRenderImageQuantity::updateBuffers<Eigen::VectorXf, Eigen::MatrixXf>,
           nb::arg("depth_values"), nb::arg("color_values"))
      .def("set_is_premultiplied", &ps::RawColorAlphaRenderImageQuantity::setIsPremultiplied)
      .def("get_is_premultiplied", &ps::RawColorAlphaRenderImageQuantity::getIsPremultiplied);
  
  // global / free-floating adders
  m.def("add_depth_render_image_quantity", &ps::addDepthRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf>, 
      nb::rv_policy::reference);
  m.def("add_color_render_image_quantity", &ps::addColorRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf, Eigen::MatrixXf>, 
      nb::rv_policy::reference);
  m.def("add_scalar_render_image_quantity", &ps::addScalarRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf, Eigen::VectorXf>, 
      nb::rv_policy::reference);
  m.def("add_raw_color_render_image_quantity", &ps::addRawColorRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf>, 
      nb::rv_policy::reference);
  m.def("add_raw_color_alpha_render_image_quantity", &ps::addRawColorAlphaRenderImageQuantity<Eigen::VectorXf, Eigen::MatrixXf>,
      nb::rv_policy::reference);

  // global / free-floating removers
  m.def("remove_floating_quantity", &ps::removeFloatingQuantity, nb::arg("name"), nb::arg("error_if_absent") = false);

}

// clang-format on
