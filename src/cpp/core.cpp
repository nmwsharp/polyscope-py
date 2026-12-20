#include <nanobind/eigen/dense.h>
#include <nanobind/nanobind.h>
#include <nanobind/ndarray.h>
#include <nanobind/stl/string.h>

#include "Eigen/Dense"

#include "polyscope/affine_remapper.h"
#include "polyscope/annotation.h"
#include "polyscope/camera_parameters.h"
#include "polyscope/curve_network.h"
#include "polyscope/imgui_config.h"
#include "polyscope/messages.h"
#include "polyscope/pick.h"
#include "polyscope/point_cloud.h"
#include "polyscope/polyscope.h"
#include "polyscope/surface_mesh.h"
#include "polyscope/text_label.h"
#include "polyscope/types.h"
#include "polyscope/view.h"
#include "polyscope/volume_mesh.h"

#include "utils.h"

namespace nb = nanobind;
using namespace nb::literals;
namespace ps = polyscope;

// Forward-declare bindings from other files
void bind_surface_mesh(nb::module_& m);
void bind_simple_triangle_mesh(nb::module_& m);
void bind_point_cloud(nb::module_& m);
void bind_curve_network(nb::module_& m);
void bind_volume_mesh(nb::module_& m);
void bind_volume_grid(nb::module_& m);
void bind_sparse_volume_grid(nb::module_& m);
void bind_camera_view(nb::module_& m);
void bind_gaussian_particles(nb::module_& m);
void bind_floating_quantities(nb::module_& m);
void bind_implicit_helpers(nb::module_& m);
void bind_managed_buffer(nb::module_& m);
void bind_imgui(nb::module_& m);
void bind_implot(nb::module_& m);

// Signal handler (makes ctrl-c work, etc)
void checkSignals() {
  if (PyErr_CheckSignals() != 0) throw nb::python_error();
}
void defaultCallback() { checkSignals(); }

// Actual binding code
// clang-format off
NB_MODULE(polyscope_bindings, m) {
  m.doc() = "Polyscope low-level bindings";

  // Register a cleanup function which will run when the module is exiting.
  // Suggested at: https://pybind11.readthedocs.io/en/stable/advanced/misc.html#module-destructors
  // We use it to ensure any Python data held on the C++ side gets properly deleted and cleaned up. This
  // is particularly difficult to do any other way, because Polyscope extensively uses static variables 
  // to hold this state, so we can't just fall back on some other object's lifetime.
  auto atexit = nb::module_::import_("atexit");
  atexit.attr("register")(nb::cpp_function([]() {
        ps::state::userCallback = nullptr;
        if (ps::render::engine != nullptr) {
          ps::shutdown(true);
        } else {
          ps::removeEverything();
        }
  }));
  
  // === Basic flow 
  m.def("init", &ps::init, nb::arg("backend")="auto", "Initialize Polyscope");
  m.def("check_initialized", &ps::checkInitialized);
  m.def("is_initialized", &ps::isInitialized);
  m.def("show", [](size_t forFrames) {
        if (ps::state::userCallback == nullptr) {
          bool oldVal = ps::options::openImGuiWindowForUserCallback;
          ps::options::openImGuiWindowForUserCallback = false;
          ps::state::userCallback = defaultCallback; // use the default callback to ensure signals get checked
          ps::show(forFrames);
          ps::state::userCallback = nullptr;
          ps::options::openImGuiWindowForUserCallback = oldVal;
        } else {
          // otherwise, we can just directly call show()
          // (the set_user_callback()) function ensures that the signal check is performed in
          // this case
          ps::show(forFrames);
        }
      },
      nb::arg("forFrames")=std::numeric_limits<size_t>::max()
  );
  m.def("unshow", &ps::unshow);
  m.def("window_requests_close", &ps::windowRequestsClose);
  m.def("frame_tick", &ps::frameTick);
  m.def("shutdown", &ps::shutdown);
  m.def("remove_everything", &ps::removeEverything);

  // === Render engine related things
  m.def("get_render_engine_backend_name", &ps::render::getRenderEngineBackendName);
  m.def("get_render_engine_vendor_name", &ps::render::getRenderEngineVendorName);
  m.def("get_render_engine_renderer_name", &ps::render::getRenderEngineRendererName);
  m.def("is_headless", &ps::isHeadless);
  m.def("set_allow_headless_backends", [](bool x) { ps::options::allowHeadlessBackends = x; });

  // === Screenshots
  nb::class_<ps::ScreenshotOptions>(m, "ScreenshotOptions")
   .def(nb::init<>())
   .def_rw("include_UI", &ps::ScreenshotOptions::includeUI)
   .def_rw("transparent_background", &ps::ScreenshotOptions::transparentBackground)
  ;
  m.def("screenshot", nb::overload_cast<const ps::ScreenshotOptions&>(&ps::screenshot), "Take a screenshot");
  m.def("screenshot_to_buffer", [](const ps::ScreenshotOptions& opts) { 
      std::vector<unsigned char> buff = ps::screenshotToBuffer(opts);
      // copy to an eigen array
      Eigen::Vector<unsigned char, Eigen::Dynamic> vec = 
        Eigen::Map<Eigen::Vector<unsigned char, Eigen::Dynamic>>(buff.data(), buff.size());
      return vec;
    }, "Take a screenshot to buffer");
  m.def("named_screenshot", nb::overload_cast<std::string, const ps::ScreenshotOptions&>(&ps::screenshot), "Take a screenshot");
  m.def("screenshot_after_frame_finishes", nb::overload_cast<const ps::ScreenshotOptions&>(&ps::screenshotAfterFrameFinishes), "Take a screenshot after the frame finishes");
  m.def("named_screenshot_after_frame_finishes", nb::overload_cast<std::string, const ps::ScreenshotOptions&>(&ps::screenshotAfterFrameFinishes), "Take a screenshot after the frame finishes");
  m.def("is_ui_frame_in_progress", &ps::isUIFrameInProgress);
  m.def("set_screenshot_extension", [](std::string x) { ps::options::screenshotExtension = x; });

  // === Small options
  m.def("set_program_name", [](std::string x) { ps::options::programName = x; });
  m.def("set_verbosity", [](int x) { ps::options::verbosity = x; });
  m.def("get_verbosity", []() { return ps::options::verbosity; });
  m.def("set_print_prefix", [](std::string x) { ps::options::printPrefix = x; });
  m.def("set_errors_throw_exceptions", [](bool x) { ps::options::errorsThrowExceptions = x; });
  m.def("set_max_fps", [](int x) { ps::options::maxFPS = x; });
  m.def("set_enable_vsync", [](bool x) { ps::options::enableVSync = x; });
  m.def("set_use_prefs_file", [](bool x) { ps::options::usePrefsFile = x; });
  m.def("set_do_default_mouse_interaction", [](bool x) { ps::state::doDefaultMouseInteraction = x; });
  m.def("request_redraw", []() { ps::requestRedraw(); });
  m.def("get_redraw_requested", []() { return ps::redrawRequested(); });
  m.def("set_always_redraw", [](bool x) { ps::options::alwaysRedraw = x; });
  m.def("set_frame_tick_limit_fps_mode", [](ps::LimitFPSMode x) { ps::options::frameTickLimitFPSMode = x; });
  m.def("set_enable_render_error_checks", [](bool x) { ps::options::enableRenderErrorChecks = x; });
  m.def("set_egl_device_index", [](int x) { ps::options::eglDeviceIndex = x; });
  m.def("set_autocenter_structures", [](bool x) { ps::options::autocenterStructures = x; });
  m.def("set_autoscale_structures", [](bool x) { ps::options::autoscaleStructures = x; });
  m.def("set_ui_scale", [](float x) { ps::options::uiScale = x; });
  m.def("get_ui_scale", []() { return ps::options::uiScale; });
  m.def("set_build_gui", [](bool x) { ps::options::buildGui = x; });
  m.def("set_user_gui_is_on_right_side", [](bool x) { ps::options::userGuiIsOnRightSide = x; });
  m.def("set_build_default_gui_panels", [](bool x) { ps::options::buildDefaultGuiPanels = x; });
  m.def("set_right_gui_pane_width", [](int x) { ps::options::rightGuiPaneWidth = x; });
  m.def("get_right_gui_pane_width", []() { return ps::options::rightGuiPaneWidth; });
  m.def("set_render_scene", [](bool x) { ps::options::renderScene = x; });
  m.def("set_open_imgui_window_for_user_callback", [](bool x) { ps::options::openImGuiWindowForUserCallback= x; });
  m.def("set_invoke_user_callback_for_nested_show", [](bool x) { ps::options::invokeUserCallbackForNestedShow = x; });
  m.def("set_give_focus_on_show", [](bool x) { ps::options::giveFocusOnShow = x; });
  m.def("set_hide_window_after_show", [](bool x) { ps::options::hideWindowAfterShow = x; });
  m.def("set_warn_for_invalid_values", [](bool x) { ps::options::warnForInvalidValues = x; });
  m.def("set_display_message_popups", [](bool x) { ps::options::displayMessagePopups = x; });
  m.def("set_configure_imgui_style_callback", [](std::function<void()> x) { ps::options::configureImGuiStyleCallback = x; });
  m.def("clear_configure_imgui_style_callback", []() {ps::options::configureImGuiStyleCallback = polyscope::configureImGuiStyle;});
  m.def("set_files_dropped_callback", [](std::function<void(const std::vector<std::string>&)> x) { ps::state::filesDroppedCallback = x; });
  m.def("clear_files_dropped_callback", []() {ps::state::filesDroppedCallback = nullptr;});
  m.def("set_prepare_imgui_fonts_callback", [](std::function<std::tuple<ImFont*, ImFont*>(ImFontAtlas*)> x) { ps::options::prepareImGuiFontsCallback = x; });
  m.def("clear_prepare_imgui_fonts_callback", []() {ps::options::prepareImGuiFontsCallback = polyscope::loadBaseFonts;});


  // === Scene extents
  m.def("set_automatically_compute_scene_extents", [](bool x) { ps::options::automaticallyComputeSceneExtents = x; });
  m.def("set_length_scale", [](float x) { ps::state::lengthScale = x; });
  m.def("get_length_scale", []() { return ps::state::lengthScale; });
  m.def("set_bounding_box", [](glm::vec3 low, glm::vec3 high) { ps::state::boundingBox = std::tuple<glm::vec3, glm::vec3>(low, high); });
  m.def("get_bounding_box", []() { return ps::state::boundingBox; });
  m.def("update_scene_extents", &ps::updateStructureExtents);

  // === Camera controls & View
  m.def("set_navigation_style", [](ps::view::NavigateStyle x) { ps::view::style = x; });
  m.def("get_navigation_style", ps::view::getNavigateStyle);
  m.def("set_up_dir", [](ps::UpDir x) { ps::view::setUpDir(x); });
  m.def("get_up_dir", ps::view::getUpDir);
  m.def("set_front_dir", [](ps::FrontDir x) { ps::view::setFrontDir(x); });
  m.def("get_front_dir", ps::view::getFrontDir);
  m.def("set_vertical_fov_degrees", ps::view::setVerticalFieldOfViewDegrees);
  m.def("get_vertical_fov_degrees", ps::view::getVerticalFieldOfViewDegrees);
  m.def("get_aspect_ratio_width_over_height", ps::view::getAspectRatioWidthOverHeight);
  m.def("reset_camera_to_home_view", ps::view::resetCameraToHomeView);
  m.def("look_at", [](glm::vec3 location, glm::vec3 target, bool flyTo) { 
      ps::view::lookAt(location, target, flyTo); 
  });
  m.def("look_at_dir", [](glm::vec3 location, glm::vec3 target, glm::vec3 upDir, bool flyTo) { 
      ps::view::lookAt(location, target, upDir, flyTo); 
  });
  m.def("set_view_projection_mode", [](ps::ProjectionMode x) { ps::view::projectionMode = x; });
  m.def("get_view_projection_mode", []() { return ps::view::projectionMode; });
  m.def("get_view_camera_parameters", &ps::view::getCameraParametersForCurrentView);
  m.def("set_view_camera_parameters", &ps::view::setViewToCamera);
  m.def("set_camera_view_matrix", [](Eigen::Matrix4f mat) { ps::view::setCameraViewMatrix(eigen2glm(mat)); });
  m.def("get_camera_view_matrix", []() { return glm2eigen(ps::view::getCameraViewMatrix()); });
  m.def("set_view_center_and_look_at", [](glm::vec3 pos, bool flyTo) { ps::view::setViewCenterAndLookAt(pos, flyTo); });
  m.def("set_view_center_and_project", [](glm::vec3 pos) { ps::view::setViewCenterAndProject(pos); });
  m.def("set_view_center_raw", [](glm::vec3 pos) { ps::view::setViewCenterRaw(pos); });
  m.def("get_view_center", &ps::view::getViewCenter);
  m.def("set_window_size", &ps::view::setWindowSize);
  m.def("get_window_size", &ps::view::getWindowSize);
  m.def("get_buffer_size", &ps::view::getBufferSize);
  m.def("set_window_resizable", &ps::view::setWindowResizable);
  m.def("get_window_resizable", &ps::view::getWindowResizable);
  m.def("set_view_from_json", &ps::view::setViewFromJson);
  m.def("get_view_as_json", &ps::view::getViewAsJson);
  m.def("screen_coords_to_world_ray", &ps::view::screenCoordsToWorldRay, "screen_coords"_a);
  m.def("screen_coords_to_world_ray_viewport", &ps::view::screenCoordsToWorldRayViewport, "screen_coords"_a, "viewport_ind"_a = -1);
  m.def("set_background_color", [](glm::vec4 c) { for(int i = 0; i < 4; i++) ps::view::bgColor[i] = c[i]; });
  m.def("get_background_color", []() { return glm2eigen(glm::vec4{
        ps::view::bgColor[0], ps::view::bgColor[1], ps::view::bgColor[2], ps::view::bgColor[3] 
      }); 
  });

  // === Viewport / multi-viewport
  m.def("set_num_viewports", &ps::view::setNumViewports, "count"_a);
  m.def("get_num_viewports", &ps::view::getNumViewports);
  m.def("create_viewport_grid", &ps::view::createViewportGrid, "grid_width"_a, "grid_height"_a);
  m.def("activate_viewport", &ps::view::activateViewport, "viewport_ind"_a);
  m.def("get_active_viewport_index", &ps::view::getActiveViewportIndex);
  m.def("set_active_viewport_relative_location", &ps::view::setActiveViewportRelativeLocation, "pos_x"_a, "pos_y"_a);
  m.def("set_active_viewport_relative_size", &ps::view::setActiveViewportRelativeSize, "width"_a, "height"_a);
  m.def("get_active_viewport_buffer_width", &ps::view::getActiveViewportBufferWidth);
  m.def("get_active_viewport_buffer_height", &ps::view::getActiveViewportBufferHeight);
  m.def("get_viewports_share_navigation", &ps::view::getViewportsShareNavigation);
  m.def("set_viewports_share_navigation", &ps::view::setViewportsShareNavigation, "share_navigation"_a);
  m.def("buffer_inds_to_screen_coords", [](int x, int y) {
      return ps::view::bufferIndsToScreenCoords(x, y);
  }, "x_pos"_a, "y_pos"_a);
  m.def("screen_coords_to_buffer_inds", [](glm::vec2 screen_coords) {
      return ps::view::screenCoordsToBufferInds(screen_coords);
  }, "screen_coords"_a);
  m.def("buffer_inds_to_screen_coords_viewport", [](int x, int y, int32_t viewport_ind) {
      return ps::view::bufferIndsToScreenCoordsViewport(x, y, viewport_ind);
  }, "x_pos"_a, "y_pos"_a, "viewport_ind"_a = -1);
  m.def("screen_coords_to_buffer_inds_viewport", [](glm::vec2 screen_coords, int32_t viewport_ind) {
      return ps::view::screenCoordsToBufferIndsViewport(screen_coords, viewport_ind);
  }, "screen_coords"_a, "viewport_ind"_a = -1);
  m.def("screen_coords_to_viewport_ind", [](glm::vec2 screen_coords) {
      return ps::view::screenCoordsToViewportInd(screen_coords);
  }, "screen_coords"_a);
  m.def("buffer_inds_to_viewport_ind", [](glm::ivec2 buffer_inds) {
      return ps::view::bufferIndsToViewportInd(buffer_inds);
  }, "buffer_inds"_a);
  m.def("screen_coords_global_to_viewport", [](glm::vec2 screen_coords) {
      return ps::view::screenCoordsGlobalToViewport(screen_coords);
  }, "screen_coords"_a);
  m.def("buffer_inds_global_to_viewport", [](glm::ivec2 buffer_inds) {
      return ps::view::bufferIndsGlobalToViewport(buffer_inds);
  }, "buffer_inds"_a);
  m.def("screen_coords_viewport_to_global", [](glm::vec2 screen_coords, int32_t viewport_ind) {
      return ps::view::screenCoordsViewportToGlobal(screen_coords, viewport_ind);
  }, "screen_coords"_a, "viewport_ind"_a = -1);
  m.def("buffer_inds_viewport_to_global", [](glm::ivec2 buffer_inds, int32_t viewport_ind) {
      return ps::view::bufferIndsViewportToGlobal(buffer_inds, viewport_ind);
  }, "buffer_inds"_a, "viewport_ind"_a = -1);
  m.def("get_viewport_imgui_rect", &ps::view::getViewportImGuiRect, "viewport_ind"_a = -1);
  m.def("buffer_inds_to_world_ray", [](glm::ivec2 buffer_inds) {
      return ps::view::bufferIndsToWorldRay(buffer_inds);
  }, "buffer_inds"_a);
  m.def("buffer_inds_to_world_ray_viewport", [](glm::ivec2 buffer_inds, int32_t viewport_ind) {
      return ps::view::bufferIndsToWorldRayViewport(buffer_inds, viewport_ind);
  }, "buffer_inds"_a, "viewport_ind"_a = -1);
  m.def("screen_coords_and_depth_to_world_position", [](glm::vec2 screen_coords, float clip_depth) {
      return ps::view::screenCoordsAndDepthToWorldPosition(screen_coords, clip_depth);
  }, "screen_coords"_a, "clip_depth"_a);
  m.def("screen_coords_and_depth_to_world_position_viewport", [](glm::vec2 screen_coords, float clip_depth, int32_t viewport_ind) {
      return ps::view::screenCoordsAndDepthToWorldPositionViewport(screen_coords, clip_depth, viewport_ind);
  }, "screen_coords"_a, "clip_depth"_a, "viewport_ind"_a = -1);

  // === "Advanced" UI management
  m.def("build_polyscope_gui", &ps::buildPolyscopeGui);
  m.def("build_structure_gui", &ps::buildStructureGui);
  m.def("build_pick_gui", &ps::buildPickGui);
  m.def("build_user_gui_and_invoke_callback", &ps::buildUserGuiAndInvokeCallback);
  
  // === Messages
  m.def("info", nb::overload_cast<int, std::string>(&ps::info), "Send an info message");
  m.def("warning", &ps::warning, "Send a warning message");
  m.def("error", &ps::error, "Send an error message");
  m.def("terminating_error", &ps::terminatingError, "Send a terminating error message");

  // === Callback
  m.def("set_user_callback", [](const std::function<void(void)>& func) { 
      // Create a wrapper which checks signals before calling the passed fuction
      // Captures by value, because otherwise func seems to become invalid. This is probably happening
      // on the Python side, and could be fixed with some nanobind keep_alive-s or something, but in
      // lieu of figuring that out capture by value seems fine.
      // See also the atexit() cleanup registered above, which is used to ensure any bound functions get deleted and we can exit cleanly.
      auto wrapperFunc = [=]()  { 
        checkSignals(); 
        func();
      };
      ps::state::userCallback = wrapperFunc;
  });
  m.def("clear_user_callback", []() {ps::state::userCallback = nullptr;});

  // === Pick

  nb::class_<ps::PickResult>(m, "PickResult")
   .def(nb::init<>())
   .def_ro("is_hit", &ps::PickResult::isHit)
   .def("get_structure", [](const ps::PickResult& r) -> ps::Structure* { return r.structure; }, nb::rv_policy::reference)
   .def_ro("structure_handle", &ps::PickResult::structureHandle)
   .def_ro("structure_type", &ps::PickResult::structureType)
   .def_ro("structure_name", &ps::PickResult::structureName)
   .def_ro("quantity_name", &ps::PickResult::quantityName)
   .def_ro("screen_coords", &ps::PickResult::screenCoords)   // global, in the whole window
   .def_ro("buffer_inds", &ps::PickResult::bufferInds)       // global, in the whole window
   .def_ro("viewport_ind", &ps::PickResult::viewportInd)
   .def_ro("viewport_screen_coords", &ps::PickResult::viewportScreenCoords) // local to viewport_ind
   .def_ro("viewport_buffer_inds", &ps::PickResult::viewportBufferInds)     // local to viewport_ind
   .def_ro("position", &ps::PickResult::position)
   .def_ro("depth", &ps::PickResult::depth)
   .def_ro("local_index", &ps::PickResult::localIndex)
  ;

  // stateful selection
  m.def("have_selection", &ps::haveSelection);
  m.def("get_selection", &ps::getSelection);
  m.def("reset_selection", &ps::resetSelection);
  // inentionally no binding to set_selection(), it is low-level and not obvious how to bind

  // query what is under a pixel
  m.def("pick_at_screen_coords", &ps::pickAtScreenCoords);
  m.def("pick_at_buffer_inds", &ps::pickAtBufferInds);
  m.def("pick_at_screen_coords_viewport", &ps::pickAtScreenCoordsViewport, "screen_coords"_a, "viewport_ind"_a = -1);
  m.def("pick_at_buffer_inds_viewport", &ps::pickAtBufferIndsViewport, "buffer_inds"_a, "viewport_ind"_a = -1);

  // === Ground plane and shadows
  m.def("set_ground_plane_mode", [](ps::GroundPlaneMode x) { ps::options::groundPlaneMode = x; });
  m.def("set_ground_plane_height_mode", [](ps::GroundPlaneHeightMode x) { ps::options::groundPlaneHeightMode = x; });
  m.def("set_ground_plane_height_factor", [](float x, bool isRelative) { ps::options::groundPlaneHeightFactor.set(x, isRelative); });
  m.def("set_ground_plane_height", [](float x) { ps::options::groundPlaneHeight = x; });
  m.def("set_shadow_blur_iters", [](int x) { ps::options::shadowBlurIters = x; });
  m.def("set_shadow_darkness", [](float x) { ps::options::shadowDarkness = x; });
  
  // === Transparency
  m.def("set_transparency_mode", [](ps::TransparencyMode x) { ps::options::transparencyMode = x; });
  m.def("set_transparency_render_passes", [](int n) { ps::options::transparencyRenderPasses = n; });
  
  // === Materials
  m.def("load_static_material", ps::loadStaticMaterial, "Load a static material");
  m.def("load_blendable_material_explicit", 
          [](std::string mat_name, std::tuple<std::string,std::string,std::string,std::string> filenames) {
            ps::loadBlendableMaterial(mat_name, {std::get<0>(filenames), std::get<1>(filenames), std::get<2>(filenames), std::get<3>(filenames)});
          },
        "Load a blendable material from explicit names");
  m.def("load_blendable_material_baseext", nb::overload_cast<std::string, std::string, std::string>(&ps::loadBlendableMaterial), 
        "Load a blendable material from base and ext names");
  
  // === Colormaps
  m.def("load_color_map", ps::loadColorMap, "Load a color map from file");
  
  // === Rendering
  m.def("set_SSAA_factor", [](int n) { ps::options::ssaaFactor = n; });
  

  // === Quantity base class (subtypes get bound in their respective files via bindQuantity)
  {
    nb::class_<ps::Quantity>(m, "Quantity")
        .def_ro("name", &ps::Quantity::name)
        .def("get_name", [](const ps::Quantity& q) { return q.name; }, "Get the name")
        .def("set_enabled", &ps::Quantity::setEnabled, nb::arg("val") = true, "Set enabled")
        .def("is_enabled", &ps::Quantity::isEnabled, "Check if enabled");
  }

  // === Structure

  // Structure management
  m.def("remove_all_structures", &ps::removeAllStructures, "Remove all structures from polyscope");
  m.def("has_structure", &ps::hasStructure, nb::arg("type"), nb::arg("name"),
        "Check if a structure with the given type and name exists");
  m.def("get_structure", &ps::getStructure, nb::arg("type"), nb::arg("name"),
        "Get a structure by type name and name (downcast to its concrete bound subtype via RTTI)",
        nb::rv_policy::reference);
 
  // Main structure class
  { // (this is the generic structure class, subtypes get bound in their respective files)
    nb::class_<ps::Structure> s = nb::class_<ps::Structure>(m, "Structure");
    s.def_ro("name", &ps::Structure::name);

    // Basics
    s.def("remove", &ps::Structure::remove, "Remove the structure");
    s.def("get_name", [](ps::Structure& s) { return s.name; }, "Ge the name");
    s.def("get_unique_prefix", &ps::Structure::uniquePrefix, "Get unique prefix");
    s.def("set_enabled", &ps::Structure::setEnabled, "Enable the structure");
    s.def("enable_isolate", &ps::Structure::enableIsolate, "Enable the structure, disable all of same type");
    s.def("is_enabled", &ps::Structure::isEnabled, "Check if the structure is enabled");
    s.def("set_transparency", &ps::Structure::setTransparency, "Set transparency alpha");
    s.def("get_transparency", &ps::Structure::getTransparency, "Get transparency alpha");

    // Quantity lookup (nanobind downcasts ps::Quantity* to the concrete bound subtype via RTTI)
    s.def("has_quantity",
          [](ps::Structure& st, std::string name) {
            return st.getQuantity(name) != nullptr || st.getFloatingQuantity(name) != nullptr;
          },
          nb::arg("name"), "Check if the structure has a quantity with the given name");
    s.def(
        "get_quantity",
        [](ps::Structure& st, std::string name) -> ps::Quantity* {
          if (ps::Quantity* q = st.getQuantity(name)) return q;
          if (ps::FloatingQuantity* fq = st.getFloatingQuantity(name)) return fq;
          ps::exception("structure " + st.name + " has no quantity named " + name);
          return nullptr;
        },
        nb::arg("name"), "Get a quantity by name", nb::rv_policy::reference);

    // group things
    s.def("add_to_group", nb::overload_cast<std::string>(&ps::Structure::addToGroup), "Add to group");

    // slice plane things
    s.def("set_ignore_slice_plane", &ps::Structure::setIgnoreSlicePlane, "Set ignore slice plane");
    s.def("get_ignore_slice_plane", &ps::Structure::getIgnoreSlicePlane, "Get ignore slice plane");
    s.def("set_cull_whole_elements", &ps::Structure::setCullWholeElements, "Set cull whole elements");
    s.def("get_cull_whole_elements", &ps::Structure::getCullWholeElements, "Get cull whole elememts");

    // transform management
    // clang-format off
    s.def("center_bounding_box", &ps::Structure::centerBoundingBox, "center bounding box");
    s.def("rescale_to_unit", &ps::Structure::rescaleToUnit, "set the transform so the object has length scale 1");
    s.def("reset_transform", &ps::Structure::resetTransform, "reset the transform to the identity");
    s.def("set_transform", [](ps::Structure& s, Eigen::Matrix4f T) { s.setTransform(eigen2glm(T)); }, "set the transform to the given 4x4 homogenous transform matrix");
    s.def("set_position", [](ps::Structure& s, Eigen::Vector3f T) { s.setPosition(eigen2glm(T)); }, "set the translation component of the transform to the given position");
    s.def("translate", [](ps::Structure& s, Eigen::Vector3f T) { s.translate(eigen2glm(T)); }, "apply the given translation to the shape, updating its position");
    s.def("get_transform", [](ps::Structure& s) { return glm2eigen(s.getTransform()); }, "get the current 4x4 transform matrix");
    s.def("get_position", [](ps::Structure& s) { return glm2eigen(s.getPosition()); }, "get the position of the shape origin after transform");
    s.def("set_transform_gizmo_enabled", &ps::Structure::setTransformGizmoEnabled);
    s.def("get_transform_gizmo_enabled", &ps::Structure::getTransformGizmoEnabled);
    s.def("get_transformation_gizmo", &ps::Structure::getTransformGizmo, nb::rv_policy::reference, "Get the TransformationGizmo associated with this structure");

    // viewport visibility
    s.def("set_viewport_visibility", &ps::Structure::setViewportVisibility, "viewport_ind"_a, "val"_a);
    s.def("set_viewport_visibility_all", &ps::Structure::setViewportVisibilityAll, "val"_a);
    s.def("set_viewport_visibility_exclusive", &ps::Structure::setViewportVisibilityExclusive, "viewport_ind"_a);
    s.def("get_viewport_visibility", &ps::Structure::getViewportVisibility, "viewport_ind"_a = -1);
    ;

  }
  
  // === Annotations

  nb::class_<ps::TextLabel>(m, "TextLabel")
   .def_prop_ro("name", [](ps::TextLabel& l) { return l.name; })
   .def("set_text", &ps::TextLabel::setText, nb::rv_policy::reference)
   .def("get_text", &ps::TextLabel::getText)
   .def("set_position", &ps::TextLabel::setPosition, "position"_a, "space"_a, nb::rv_policy::reference)
   .def("get_position", [](ps::TextLabel& l) { return glm2eigen(l.getPosition()); })
   .def("set_viewport_index", &ps::TextLabel::setViewportIndex, nb::rv_policy::reference)
   .def("get_viewport_index", &ps::TextLabel::getViewportIndex)
   .def("set_anchor", &ps::TextLabel::setAnchor, nb::rv_policy::reference)
   .def("get_anchor", [](ps::TextLabel& l) { return glm2eigen(l.getAnchor()); })
   .def("set_color", &ps::TextLabel::setColor, nb::rv_policy::reference)
   .def("get_color", [](ps::TextLabel& l) { return glm2eigen(l.getColor()); })
   .def("set_size", &ps::TextLabel::setSize, nb::rv_policy::reference)
   .def("get_size", &ps::TextLabel::getSize)
   .def("set_background_color", &ps::TextLabel::setBackgroundColor, nb::rv_policy::reference)
   .def("get_background_color", [](ps::TextLabel& l) { return glm2eigen(l.getBackgroundColor()); })
   .def("set_enabled", &ps::TextLabel::setEnabled)
   .def("is_enabled", &ps::TextLabel::isEnabled)
   .def("remove", &ps::TextLabel::remove)
   ;

  m.def("add_text_label", [](std::string text, glm::vec2 position, ps::AnnotationSpace space) { return ps::addTextLabel(text, position, space); }, "text"_a, "position"_a, "space"_a, nb::rv_policy::reference);
  m.def("add_text_label", [](std::string name, std::string text, glm::vec2 position, ps::AnnotationSpace space) { return ps::addTextLabel(name, text, position, space); }, "name"_a, "text"_a, "position"_a, "space"_a, nb::rv_policy::reference);
  m.def("add_viewport_labels", [](std::vector<std::string> texts, ps::ScreenLocation location, float size, glm::vec4 color, glm::vec4 background_color) {
    std::vector<ps::TextLabel*> labels = ps::addViewportLabels(texts, location, size, color, background_color);
    return labels;
  }, "texts"_a, "location"_a, "size"_a, "color"_a, "background_color"_a, nb::rv_policy::reference);
  m.def("get_text_label", &ps::getTextLabel, nb::rv_policy::reference);
  m.def("has_text_label", &ps::hasTextLabel);
  m.def("remove_text_label", &ps::removeTextLabel, "name"_a, "error_if_absent"_a = false);
  m.def("remove_all_annotations", &ps::removeAllAnnotations);

  // === Groups
 
  nb::class_<ps::Group>(m, "Group")
   .def(nb::init<std::string>())
   .def_ro("name", &ps::Group::name) 
   .def("add_child_group", &ps::Group::addChildGroup)
   .def("add_child_structure", &ps::Group::addChildStructure)
   .def("remove_child_group", &ps::Group::removeChildGroup)
   .def("remove_child_structure", &ps::Group::removeChildStructure)
   .def("set_enabled", &ps::Group::setEnabled, nb::rv_policy::reference)
   .def("set_show_child_details", &ps::Group::setShowChildDetails)
   .def("set_hide_descendants_from_structure_lists", &ps::Group::setHideDescendantsFromStructureLists)
   .def("get_child_structure_names", [](ps::Group& g) { 
        std::vector<std::string> names;
        for(ps::WeakHandle<ps::Structure>& wh : g.childrenStructures) {
            if(wh.isValid()) {
              names.push_back(wh.get().getName());
            }
        }
        return names;
    })
   .def("get_child_structures", [](ps::Group& g) {
        std::vector<ps::Structure*> structs;
        for(ps::WeakHandle<ps::Structure>& wh : g.childrenStructures) {
            if(wh.isValid()) {
              structs.push_back(&wh.get());
            }
        }
        return structs;
    }, nb::rv_policy::reference)
   .def("get_child_structure_types_and_names", [](ps::Group& g) { 
        std::vector<std::pair<std::string, std::string>> typesAndNames;
        for(ps::WeakHandle<ps::Structure>& wh : g.childrenStructures) {
            if(wh.isValid()) {
              typesAndNames.emplace_back(wh.get().typeName(), wh.get().getName());
            }
        }
        return typesAndNames;
    })
   .def("get_child_group_names", [](ps::Group& g) { 
        std::vector<std::string> names;
        for(ps::WeakHandle<ps::Group>& wh : g.childrenGroups) {
            if(wh.isValid()) {
              names.push_back(wh.get().name);
            }
        }
        return names;
    })
  ;

  // create/get/delete
  m.def("create_group", &ps::createGroup, nb::rv_policy::reference);
  m.def("get_group", &ps::getGroup, nb::rv_policy::reference);
  m.def("remove_group", nb::overload_cast<std::string, bool>(&ps::removeGroup));
  m.def("remove_all_groups", &ps::removeAllGroups);


  // === Low-level internals access
  // (warning, 'advanced' users only, may change)
  m.def("get_final_scene_color_texture_native_handle", []() { ps::render::engine->getFinalSceneColorTexture().getNativeBufferID(); });

  // === Slice planes
  nb::class_<ps::SlicePlane>(m, "SlicePlane")
   .def(nb::init<std::string>())
   .def_ro("name", &ps::SlicePlane::name) 
   .def("remove", &ps::SlicePlane::remove, "remove")
   .def("set_enabled", &ps::SlicePlane::setEnabled, "set enabled")
   .def("get_enabled", &ps::SlicePlane::getEnabled, "get enabled")
   .def("set_active", &ps::SlicePlane::setActive, "set active") // should have been called 'enabled'
   .def("get_active", &ps::SlicePlane::getActive, "get active")
   .def("set_pose", &ps::SlicePlane::setPose, "set pose")
   .def("get_center", [](ps::SlicePlane& s) { return glm2eigen(s.getCenter()); })
   .def("get_normal", [](ps::SlicePlane& s) { return glm2eigen(s.getNormal()); })
   .def("set_color", &ps::SlicePlane::setColor, "set color")
   .def("get_color", [](ps::SlicePlane& s) { return glm2eigen(s.getColor()); })
   .def("set_grid_line_color", &ps::SlicePlane::setGridLineColor, "set grid line color")
   .def("get_grid_line_color", [](ps::SlicePlane& s) { return glm2eigen(s.getGridLineColor()); })
   .def("set_transparency", &ps::SlicePlane::setTransparency, "set transparency")
   .def("get_transparency", &ps::SlicePlane::getTransparency, "get transparency")
   .def("set_draw_plane", &ps::SlicePlane::setDrawPlane, "set draw plane")
   .def("get_draw_plane", &ps::SlicePlane::getDrawPlane, "get draw plane")
   .def("set_draw_widget", &ps::SlicePlane::setDrawWidget, "set draw widget")
   .def("get_draw_widget", &ps::SlicePlane::getDrawWidget, "get draw widget")
   .def("set_volume_mesh_to_inspect", &ps::SlicePlane::setVolumeMeshToInspect, "set name of inspected volume mesh")
   .def("get_volume_mesh_to_inspect", &ps::SlicePlane::getVolumeMeshToInspect, "get name of inspected volume mesh");
  
  
  m.def("add_slice_plane", nb::overload_cast<>(&ps::addSlicePlane), "add a slice plane", nb::rv_policy::reference);
  m.def("add_slice_plane", nb::overload_cast<std::string>(&ps::addSlicePlane), "add a slice plane", nb::rv_policy::reference);
  m.def("get_slice_plane", &ps::getSlicePlane, "get a slice plane by name", nb::rv_policy::reference);
  m.def("remove_slice_plane", nb::overload_cast<std::string>(&ps::removeSlicePlane), "remove a slice plane by name");
  m.def("remove_all_slice_planes", &ps::removeAllSlicePlanes, "remove all slice planes");


  // deprecated, but still supprorted for now
  m.def("add_scene_slice_plane", ps::addSceneSlicePlane, "add a slice plane", nb::rv_policy::reference); 
  m.def("remove_last_scene_slice_plane", ps::removeLastSceneSlicePlane, "remove last scene plane");
  
  // === Transformation Gizmos

  nb::class_<ps::TransformationGizmo>(m, "TransformationGizmo")
   .def(nb::init<std::string>())
   .def_ro("name", &ps::TransformationGizmo::name) 
   .def("remove", &ps::TransformationGizmo::remove, "remove")
   .def("set_enabled", &ps::TransformationGizmo::setEnabled, "set enabled")
   .def("get_enabled", &ps::TransformationGizmo::getEnabled, "get enabled")
   .def("set_transform", [] (ps::TransformationGizmo& g, const Eigen::Matrix4d& T) { g.setTransform(eigen2glm(T)); }, "set transform")
   .def("get_transform", [](ps::TransformationGizmo& g) { return glm2eigen(g.getTransform()); }, "get transform")
   .def("set_position", &ps::TransformationGizmo::setPosition, "set position")
   .def("get_position", [](ps::TransformationGizmo& g) { return glm2eigen(g.getPosition()); }, "get position")
   .def("set_allow_translation", &ps::TransformationGizmo::setAllowTranslation, "set allow translation")
   .def("get_allow_translation", &ps::TransformationGizmo::getAllowTranslation, "get allow translation")
   .def("set_allow_rotation", &ps::TransformationGizmo::setAllowRotation, "set allow rotation")
   .def("get_allow_rotation", &ps::TransformationGizmo::getAllowRotation, "get allow rotation")
   .def("set_allow_scaling", &ps::TransformationGizmo::setAllowScaling, "set allow scaling")
   .def("get_allow_scaling", &ps::TransformationGizmo::getAllowScaling, "get allow scaling")
   .def("set_allow_nonuniform_scaling", &ps::TransformationGizmo::setAllowNonUniformScaling, "set allow non-uniform scaling")
   .def("get_allow_nonuniform_scaling", &ps::TransformationGizmo::getAllowNonUniformScaling, "get allow non-uniform scaling")
   .def("get_interact_in_local_space", &ps::TransformationGizmo::getInteractInLocalSpace, "get interact in local space")
   .def("set_interact_in_local_space", &ps::TransformationGizmo::setInteractInLocalSpace, "set interact in local space")
   .def("get_gizmo_size", &ps::TransformationGizmo::getGizmoSize, "get gizmo size")
   .def("set_gizmo_size", &ps::TransformationGizmo::setGizmoSize, "set gizmo size")
   .def("build_inline_transform_ui", &ps::TransformationGizmo::buildInlineTransformUI, "build inline transform UI")
  ;
  
  m.def("add_transformation_gizmo", [](std::string name) {return ps::addTransformationGizmo(name); }, "add a transformation gizmo", nb::rv_policy::reference);
  m.def("get_transformation_gizmo", &ps::getTransformationGizmo, "get a transformation gizmo", nb::rv_policy::reference);
  m.def("remove_transformation_gizmo", nb::overload_cast<std::string>(&ps::removeTransformationGizmo), "remove a transformation gizmo by name");
  m.def("remove_transformation_gizmo", nb::overload_cast<ps::TransformationGizmo*>(&ps::removeTransformationGizmo), "remove a transformation gizmo by ptr");
  m.def("remove_all_transformation_gizmos", &ps::removeAllTransformationGizmos, "remove all transformation gizmos");
  
  // === Camera Parameters
  nb::class_<ps::CameraIntrinsics>(m, "CameraIntrinsics")
   .def(nb::init<>())
   .def_static("from_FoV_deg_vertical_and_aspect", &ps::CameraIntrinsics::fromFoVDegVerticalAndAspect)
   .def_static("from_FoV_deg_horizontal_and_aspect", &ps::CameraIntrinsics::fromFoVDegHorizontalAndAspect)
   .def_static("from_FoV_deg_horizontal_and_vertical", &ps::CameraIntrinsics::fromFoVDegHorizontalAndVertical)
  ;
  nb::class_<ps::CameraExtrinsics>(m, "CameraExtrinsics")
   .def(nb::init<>())
   .def_static("from_vectors", &ps::CameraExtrinsics::fromVectors<Eigen::Vector3f,Eigen::Vector3f,Eigen::Vector3f>)
   .def_static("from_matrix", [](Eigen::Matrix4f mat) { return ps::CameraExtrinsics::fromMatrix(eigen2glm(mat)); })
  ;
  nb::class_<ps::CameraParameters>(m, "CameraParameters")
   .def(nb::init<ps::CameraIntrinsics, ps::CameraExtrinsics>())
   .def("get_intrinsics", [](ps::CameraParameters& c) { return c.intrinsics; })
   .def("get_extrinsics", [](ps::CameraParameters& c) { return c.extrinsics; })
   .def("get_T", [](ps::CameraParameters& c) { return glm2eigen(c.getT()); })
   .def("get_R", [](ps::CameraParameters& c) { return glm2eigen(c.getR()); })
   .def("get_view_mat", [](ps::CameraParameters& c) { return glm2eigen(c.getViewMat()); })
   .def("get_E", [](ps::CameraParameters& c) { return glm2eigen(c.getE()); })
   .def("get_position", [](ps::CameraParameters& c) { return glm2eigen(c.getPosition()); })
   .def("get_look_dir", [](ps::CameraParameters& c) { return glm2eigen(c.getLookDir()); })
   .def("get_up_dir", [](ps::CameraParameters& c) { return glm2eigen(c.getUpDir()); })
   .def("get_right_dir", [](ps::CameraParameters& c) { return glm2eigen(c.getRightDir()); })
   .def("get_camera_frame", [](ps::CameraParameters& c) { 
       return std::make_tuple(glm2eigen(c.getLookDir()), glm2eigen(c.getUpDir()), glm2eigen(c.getRightDir()));
    })
   .def("get_fov_vertical_deg", &ps::CameraParameters::getFoVVerticalDegrees)
   .def("get_aspect", &ps::CameraParameters::getAspectRatioWidthOverHeight)
   .def("generate_camera_rays", [](ps::CameraParameters& c, size_t dimX, size_t dimY, ps::ImageOrigin origin) { 
        std::vector<glm::vec3> rays = c.generateCameraRays(dimX, dimY, origin);
        Eigen::MatrixXf raysOut(rays.size(), 3);
        for(size_t i = 0; i < rays.size(); i++) {
          raysOut(i,0) = rays[i].x;
          raysOut(i,1) = rays[i].y;
          raysOut(i,2) = rays[i].z;
        }
       return raysOut;
     })
   .def("generate_camera_ray_corners", [](ps::CameraParameters& c) { 
        std::array<glm::vec3,4> rays = c.generateCameraRayCorners();
        Eigen::MatrixXf raysOut(4, 3);
        for(size_t i = 0; i < rays.size(); i++) {
          raysOut(i,0) = rays[i].x;
          raysOut(i,1) = rays[i].y;
          raysOut(i,2) = rays[i].z;
        }
       return raysOut;
     })
  ;
  
  // === Weak Handles
  // (used for lifetime tracking tricks)
  nb::class_<ps::GenericWeakHandle>(m, "GenericWeakHandle")
   .def(nb::init<>())
   .def("is_valid", &ps::GenericWeakHandle::isValid)
   .def("get_unique_ID", &ps::GenericWeakHandle::getUniqueID)
  ;

  // === Enums
  nb::enum_<ps::view::NavigateStyle>(m, "NavigateStyle")
    .value("turntable", ps::view::NavigateStyle::Turntable)
    .value("free", ps::view::NavigateStyle::Free)
    .value("planar", ps::view::NavigateStyle::Planar)
    .value("arcball", ps::view::NavigateStyle::Arcball)
    .value("none", ps::view::NavigateStyle::None)
    .value("first_person", ps::view::NavigateStyle::FirstPerson)
    ; 
  
  nb::enum_<ps::ProjectionMode>(m, "ProjectionMode")
    .value("perspective", ps::ProjectionMode::Perspective)
    .value("orthographic", ps::ProjectionMode::Orthographic)
    ; 
  
  nb::enum_<ps::UpDir>(m, "UpDir")
    .value("x_up", ps::UpDir::XUp)
    .value("y_up", ps::UpDir::YUp)
    .value("z_up", ps::UpDir::ZUp)
    .value("neg_x_up", ps::UpDir::NegXUp)
    .value("neg_y_up", ps::UpDir::NegYUp)
    .value("neg_z_up", ps::UpDir::NegZUp)
    ; 
  
  nb::enum_<ps::FrontDir>(m, "FrontDir")
    .value("x_front", ps::FrontDir::XFront)
    .value("y_front", ps::FrontDir::YFront)
    .value("z_front", ps::FrontDir::ZFront)
    .value("neg_x_front", ps::FrontDir::NegXFront)
    .value("neg_y_front", ps::FrontDir::NegYFront)
    .value("neg_z_front", ps::FrontDir::NegZFront)
    ; 

  nb::enum_<ps::DataType>(m, "DataType")
    .value("standard", ps::DataType::STANDARD)
    .value("symmetric", ps::DataType::SYMMETRIC)
    .value("magnitude", ps::DataType::MAGNITUDE)
    .value("categorical", ps::DataType::CATEGORICAL)
    ; 

  nb::enum_<ps::VectorType>(m, "VectorType")
    .value("standard", ps::VectorType::STANDARD)
    .value("ambient", ps::VectorType::AMBIENT)
    ; 
  
  nb::enum_<ps::ParamCoordsType>(m, "ParamCoordsType")
    .value("unit", ps::ParamCoordsType::UNIT)
    .value("world", ps::ParamCoordsType::WORLD)
    ; 
  
  nb::enum_<ps::ParamVizStyle>(m, "ParamVizStyle")
    .value("checker", ps::ParamVizStyle::CHECKER)
    .value("checker_islands", ps::ParamVizStyle::CHECKER_ISLANDS)
    .value("grid", ps::ParamVizStyle::GRID)
    .value("local_check", ps::ParamVizStyle::LOCAL_CHECK)
    .value("local_rad", ps::ParamVizStyle::LOCAL_RAD)
    ; 

  nb::enum_<ps::BackFacePolicy>(m, "BackFacePolicy")
    .value("identical", ps::BackFacePolicy::Identical)
    .value("different", ps::BackFacePolicy::Different)
    .value("custom", ps::BackFacePolicy::Custom)
    .value("cull", ps::BackFacePolicy::Cull)
    ; 
  
  nb::enum_<ps::LimitFPSMode>(m, "LimitFPSMode")
    .value("ignore_limits", ps::LimitFPSMode::IgnoreLimits)
    .value("block_to_hit_target", ps::LimitFPSMode::BlockToHitTarget)
    .value("skip_frames_to_hit_target", ps::LimitFPSMode::SkipFramesToHitTarget)
    ; 
  
  nb::enum_<ps::GroundPlaneMode>(m, "GroundPlaneMode")
    .value("none", ps::GroundPlaneMode::None)
    .value("tile", ps::GroundPlaneMode::Tile)
    .value("tile_reflection", ps::GroundPlaneMode::TileReflection)
    .value("shadow_only", ps::GroundPlaneMode::ShadowOnly)
    ; 
  
  nb::enum_<ps::GroundPlaneHeightMode>(m, "GroundPlaneHeightMode")
    .value("automatic", ps::GroundPlaneHeightMode::Automatic)
    .value("manual", ps::GroundPlaneHeightMode::Manual)
    ; 
  
  nb::enum_<ps::TransparencyMode>(m, "TransparencyMode")
    .value("none", ps::TransparencyMode::None)
    .value("simple", ps::TransparencyMode::Simple)
    .value("pretty", ps::TransparencyMode::Pretty)
    ; 
    
  nb::enum_<ps::CurveNetworkElement>(m, "CurveNetworkElement")
    .value("node", ps::CurveNetworkElement::NODE)
    .value("edge", ps::CurveNetworkElement::EDGE)
    ;

  nb::enum_<ps::MeshElement>(m, "MeshElement")
    .value("vertex", ps::MeshElement::VERTEX)
    .value("face", ps::MeshElement::FACE)
    .value("edge", ps::MeshElement::EDGE)
    .value("halfedge", ps::MeshElement::HALFEDGE)
    .value("corner", ps::MeshElement::CORNER)
    ; 

  nb::enum_<ps::MeshSelectionMode>(m, "MeshSelectionMode")
    .value("auto", ps::MeshSelectionMode::Auto)
    .value("vertices_only", ps::MeshSelectionMode::VerticesOnly)
    .value("faces_only", ps::MeshSelectionMode::FacesOnly)
    ; 

  nb::enum_<ps::VolumeMeshElement>(m, "VolumeMeshElement")
    .value("vertex", ps::VolumeMeshElement::VERTEX)
    .value("edge", ps::VolumeMeshElement::EDGE)
    .value("face", ps::VolumeMeshElement::FACE)
    .value("cell", ps::VolumeMeshElement::CELL)
    ; 
    
  nb::enum_<ps::VolumeGridElement>(m, "VolumeGridElement")
    .value("node", ps::VolumeGridElement::NODE)
    .value("cell", ps::VolumeGridElement::CELL)
    ;

  nb::enum_<ps::SparseVolumeGridElement>(m, "SparseVolumeGridElement")
    .value("cell", ps::SparseVolumeGridElement::CELL)
    .value("node", ps::SparseVolumeGridElement::NODE)
    ;

  nb::enum_<ps::SparseVolumeGridRenderMode>(m, "SparseVolumeGridRenderMode")
    .value("gridcube", ps::SparseVolumeGridRenderMode::Gridcube)
    .value("wireframe", ps::SparseVolumeGridRenderMode::Wireframe)
    ;

  nb::enum_<ps::PointRenderMode>(m, "PointRenderMode")
    .value("sphere", ps::PointRenderMode::Sphere)
    .value("quad", ps::PointRenderMode::Quad)
    ; 
  
  nb::enum_<ps::FilterMode>(m, "FilterMode")
    .value("linear", ps::FilterMode::Linear)
    .value("nearest", ps::FilterMode::Nearest)
    ; 
  
  nb::enum_<ps::ImageOrigin>(m, "ImageOrigin")
    .value("lower_left", ps::ImageOrigin::LowerLeft)
    .value("upper_left", ps::ImageOrigin::UpperLeft)
    ; 
  
  nb::enum_<ps::MeshShadeStyle>(m, "MeshShadeStyle")
    .value("smooth", ps::MeshShadeStyle::Smooth)
    .value("flat", ps::MeshShadeStyle::Flat)
    .value("tri_flat", ps::MeshShadeStyle::TriFlat)
    ; 
  
  nb::enum_<ps::IsolineStyle>(m, "IsolineStyle")
    .value("stripe", ps::IsolineStyle::Stripe)
    .value("contour", ps::IsolineStyle::Contour)
    ; 
  
  nb::enum_<ps::ImplicitRenderMode>(m, "ImplicitRenderMode")
    .value("sphere_march", ps::ImplicitRenderMode::SphereMarch)
    .value("fixed_step", ps::ImplicitRenderMode::FixedStep)
    ; 
  
  nb::enum_<ps::ManagedBufferType>(m, "ManagedBufferType")
    .value(ps::typeName(ps::ManagedBufferType::Float   ).c_str(),   ps::ManagedBufferType::Float   )
    .value(ps::typeName(ps::ManagedBufferType::Double  ).c_str(),   ps::ManagedBufferType::Double  )
    .value(ps::typeName(ps::ManagedBufferType::Vec2    ).c_str(),   ps::ManagedBufferType::Vec2    )
    .value(ps::typeName(ps::ManagedBufferType::Vec3    ).c_str(),   ps::ManagedBufferType::Vec3    )
    .value(ps::typeName(ps::ManagedBufferType::Vec4    ).c_str(),   ps::ManagedBufferType::Vec4    )
    .value(ps::typeName(ps::ManagedBufferType::Arr2Vec3).c_str(),   ps::ManagedBufferType::Arr2Vec3)
    .value(ps::typeName(ps::ManagedBufferType::Arr3Vec3).c_str(),   ps::ManagedBufferType::Arr3Vec3)
    .value(ps::typeName(ps::ManagedBufferType::Arr4Vec3).c_str(),   ps::ManagedBufferType::Arr4Vec3)
    .value(ps::typeName(ps::ManagedBufferType::UInt32  ).c_str(),   ps::ManagedBufferType::UInt32  )
    .value(ps::typeName(ps::ManagedBufferType::Int32   ).c_str(),   ps::ManagedBufferType::Int32   )
    .value(ps::typeName(ps::ManagedBufferType::UVec2   ).c_str(),   ps::ManagedBufferType::UVec2   )
    .value(ps::typeName(ps::ManagedBufferType::UVec3   ).c_str(),   ps::ManagedBufferType::UVec3   )
    .value(ps::typeName(ps::ManagedBufferType::UVec4   ).c_str(),   ps::ManagedBufferType::UVec4   )
    .value(ps::typeName(ps::ManagedBufferType::IVec2   ).c_str(),   ps::ManagedBufferType::IVec2   )
    .value(ps::typeName(ps::ManagedBufferType::IVec3   ).c_str(),   ps::ManagedBufferType::IVec3   )
    .value(ps::typeName(ps::ManagedBufferType::IVec4   ).c_str(),   ps::ManagedBufferType::IVec4   )
    ; 
  
  nb::enum_<ps::DeviceBufferType>(m, "DeviceBufferType")
    .value("attribute", ps::DeviceBufferType::Attribute)
    .value("texture1d", ps::DeviceBufferType::Texture1d)
    .value("texture2d", ps::DeviceBufferType::Texture2d)
    .value("texture3d", ps::DeviceBufferType::Texture3d)
    ; 

  nb::enum_<ps::AnnotationSpace>(m, "AnnotationSpace")
    .value("screen", ps::AnnotationSpace::Screen)
    .value("viewport", ps::AnnotationSpace::Viewport)
    ;

  nb::enum_<ps::ScreenLocation>(m, "ScreenLocation")
    .value("top", ps::ScreenLocation::Top)
    .value("bottom", ps::ScreenLocation::Bottom)
    ;


  // === Mini bindings for a little bit of glm
  nb::class_<glm::vec2>(m, "glm_vec2").
    def(nb::init<float, float>())
   .def("as_tuple",
        [](const glm::vec2& x) {
        return std::tuple<float, float>(x[0], x[1]);
        });

  nb::class_<glm::vec3>(m, "glm_vec3").
    def(nb::init<float, float, float>())
   .def("as_tuple",
        [](const glm::vec3& x) {
        return std::tuple<float, float, float>(x[0], x[1], x[2]);
        });
  
  nb::class_<glm::vec4>(m, "glm_vec4").
    def(nb::init<float, float, float, float>())
   .def("as_tuple",
        [](const glm::vec4& x) {
        return std::tuple<float, float, float, float>(x[0], x[1], x[2], x[3]);
        });
  
  nb::class_<glm::ivec2>(m, "glm_ivec2").
    def(nb::init<int32_t, int32_t>())
   .def("as_tuple",
        [](const glm::ivec2& x) {
        return std::tuple<int32_t, int32_t>(x[0], x[1]); 
        });

  nb::class_<glm::ivec3>(m, "glm_ivec3").
    def(nb::init<int32_t, int32_t, int32_t>())
   .def("as_tuple",
        [](const glm::ivec3& x) {
        return std::tuple<int32_t, int32_t, int32_t>(x[0], x[1], x[2]); 
        });

  nb::class_<glm::ivec4>(m, "glm_ivec4").
    def(nb::init<int32_t, int32_t, int32_t, int32_t>())
   .def("as_tuple",
        [](const glm::ivec4& x) {
        return std::tuple<int32_t, int32_t, int32_t, int32_t>(x[0], x[1], x[2], x[3]);
        });

  nb::class_<glm::uvec2>(m, "glm_uvec2").
    def(nb::init<uint32_t, uint32_t>())
   .def("as_tuple",
        [](const glm::uvec2& x) {
        return std::tuple<uint32_t, uint32_t>(x[0], x[1]);
        });

  nb::class_<glm::uvec3>(m, "glm_uvec3").
    def(nb::init<uint32_t, uint32_t, uint32_t>())
   .def("as_tuple",
        [](const glm::uvec3& x) {
        return std::tuple<uint32_t, uint32_t, uint32_t>(x[0], x[1], x[2]); 
        });

  nb::class_<glm::uvec4>(m, "glm_uvec4").
    def(nb::init<uint32_t, uint32_t, uint32_t, uint32_t>())
   .def("as_tuple",
        [](const glm::uvec4& x) {
        return std::tuple<uint32_t, uint32_t, uint32_t, uint32_t>(x[0], x[1], x[2], x[3]);
        });


  // === Bind structures defined in other files
  bind_floating_quantities(m);
  bind_implicit_helpers(m);
  bind_point_cloud(m);
  bind_curve_network(m);
  bind_surface_mesh(m);
  bind_simple_triangle_mesh(m);
  bind_volume_mesh(m);
  bind_volume_grid(m);
  bind_sparse_volume_grid(m);
  bind_camera_view(m);
  bind_gaussian_particles(m);
  bind_managed_buffer(m);
  bind_imgui(m);
  bind_implot(m);
}

// clang-format on
