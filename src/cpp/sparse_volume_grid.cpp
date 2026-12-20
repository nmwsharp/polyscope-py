#include "Eigen/Dense"

#include "polyscope/polyscope.h"
#include "polyscope/sparse_volume_grid.h"

#include "utils.h"


void bind_sparse_volume_grid(nb::module_& m) {

  // == Helper classes
  nb::class_<ps::SparseVolumeGridPickResult>(m, "SparseVolumeGridPickResult")
      .def(nb::init<>())
      .def_ro("element_type", &ps::SparseVolumeGridPickResult::elementType)
      .def_ro("cell_index", &ps::SparseVolumeGridPickResult::cellIndex)
      .def_ro("cell_flat_index", &ps::SparseVolumeGridPickResult::cellFlatIndex)
      .def_ro("node_index", &ps::SparseVolumeGridPickResult::nodeIndex);

  // Scalar quantities
  bindScalarQuantity<ps::SparseVolumeGridCellScalarQuantity>(m, "SparseVolumeGridCellScalarQuantity");

  bindScalarQuantity<ps::SparseVolumeGridNodeScalarQuantity>(m, "SparseVolumeGridNodeScalarQuantity")
      .def("get_node_indices_are_canonical", &ps::SparseVolumeGridNodeScalarQuantity::getNodeIndicesAreCanonical)
      .def(
          "update_data_with_indices",
          [](ps::SparseVolumeGridNodeScalarQuantity& q, const Eigen::MatrixXi& nodeIndices,
             const Eigen::VectorXf& values) { q.updateData(nodeIndices, values); },
          nb::arg("node_indices"), nb::arg("values"));

  // Color quantities
  bindColorQuantity<ps::SparseVolumeGridCellColorQuantity>(m, "SparseVolumeGridCellColorQuantity");

  bindColorQuantity<ps::SparseVolumeGridNodeColorQuantity>(m, "SparseVolumeGridNodeColorQuantity")
      .def("get_node_indices_are_canonical", &ps::SparseVolumeGridNodeColorQuantity::getNodeIndicesAreCanonical)
      .def(
          "update_data_with_indices",
          [](ps::SparseVolumeGridNodeColorQuantity& q, const Eigen::MatrixXi& nodeIndices,
             const Eigen::MatrixXf& colors) { q.updateData(nodeIndices, colors); },
          nb::arg("node_indices"), nb::arg("colors"));

  // == Main class
  bindStructure<ps::SparseVolumeGrid>(m, "SparseVolumeGrid")

      // basics
      .def("n_cells", &ps::SparseVolumeGrid::nCells)
      .def("n_nodes", &ps::SparseVolumeGrid::nNodes)
      .def("get_origin", [](ps::SparseVolumeGrid& x) { return glm2eigen(x.getOrigin()); })
      .def("get_grid_cell_width", [](ps::SparseVolumeGrid& x) { return glm2eigen(x.getGridCellWidth()); })
      .def("get_occupied_cells",
           [](ps::SparseVolumeGrid& x) {
             std::vector<glm::ivec3> cells = x.getOccupiedCells();
             Eigen::Matrix<int32_t, Eigen::Dynamic, 3, Eigen::RowMajor> out(cells.size(), 3);
             for (size_t i = 0; i < cells.size(); i++) {
               out(i, 0) = cells[i].x;
               out(i, 1) = cells[i].y;
               out(i, 2) = cells[i].z;
             }
             return out;
           })
      .def("get_canonical_node_inds",
           [](ps::SparseVolumeGrid& x) {
             const std::vector<glm::ivec3>& nodes = x.getCanonicalNodeInds();
             Eigen::Matrix<int32_t, Eigen::Dynamic, 3, Eigen::RowMajor> out(nodes.size(), 3);
             for (size_t i = 0; i < nodes.size(); i++) {
               out(i, 0) = nodes[i].x;
               out(i, 1) = nodes[i].y;
               out(i, 2) = nodes[i].z;
             }
             return out;
           })
      .def_ro("cell_indices", &ps::SparseVolumeGrid::cellIndices, nb::rv_policy::reference)
      .def_ro("cell_positions", &ps::SparseVolumeGrid::cellPositions, nb::rv_policy::reference)
      .def("update_occupied_cells", &ps::SparseVolumeGrid::updateOccupiedCells<Eigen::MatrixXi>,
           nb::arg("occupied_cells"))
      .def("reserve_cell_capacity", &ps::SparseVolumeGrid::reserveCellCapacity, nb::arg("new_capacity"))

      .def("mark_nodes_as_used", &ps::SparseVolumeGrid::markNodesAsUsed)

      // options
      .def("set_color", &ps::SparseVolumeGrid::setColor)
      .def("get_color", &ps::SparseVolumeGrid::getColor)
      .def("set_edge_color", &ps::SparseVolumeGrid::setEdgeColor)
      .def("get_edge_color", &ps::SparseVolumeGrid::getEdgeColor)
      .def("set_material", &ps::SparseVolumeGrid::setMaterial, "Set material")
      .def(
          "add_cell_index_labels",
          [](ps::SparseVolumeGrid& s, std::optional<std::string> name) {
            return name ? s.addCellIndexLabels(*name) : s.addCellIndexLabels();
          },
          nb::arg("name") = nb::none(), nb::rv_policy::reference)
      .def("get_material", &ps::SparseVolumeGrid::getMaterial, "Get material")
      .def("set_edge_width", &ps::SparseVolumeGrid::setEdgeWidth, "Set edge width")
      .def("get_edge_width", &ps::SparseVolumeGrid::getEdgeWidth, "Get edge width")
      .def("set_cube_size_factor", &ps::SparseVolumeGrid::setCubeSizeFactor, "Set cube size factor")
      .def("get_cube_size_factor", &ps::SparseVolumeGrid::getCubeSizeFactor, "Get cube size factor")
      .def("set_render_mode", &ps::SparseVolumeGrid::setRenderMode, "Set voxel render mode")
      .def("get_render_mode", &ps::SparseVolumeGrid::getRenderMode, "Get voxel render mode")
      .def("set_wireframe_radius", &ps::SparseVolumeGrid::setWireframeRadius, "Set wireframe radius")
      .def("get_wireframe_radius", &ps::SparseVolumeGrid::getWireframeRadius, "Get wireframe radius")
      .def("set_wireframe_color", &ps::SparseVolumeGrid::setWireframeColor, "Set wireframe color")
      .def("get_wireframe_color", &ps::SparseVolumeGrid::getWireframeColor, "Get wireframe color")

      // picking
      .def("interpret_pick_result", &ps::SparseVolumeGrid::interpretPickResult)

      // = quantities

      // Cell scalar
      .def("add_cell_scalar_quantity", &ps::SparseVolumeGrid::addCellScalarQuantity<Eigen::VectorXf>, nb::arg("name"),
           nb::arg("values"), nb::arg("data_type") = ps::DataType::STANDARD, nb::rv_policy::reference)

      // Node scalar
      .def("add_node_scalar_quantity", &ps::SparseVolumeGrid::addNodeScalarQuantity<Eigen::MatrixXi, Eigen::VectorXf>,
           nb::arg("name"), nb::arg("node_indices"), nb::arg("node_values"),
           nb::arg("data_type") = ps::DataType::STANDARD, nb::rv_policy::reference)

      // Cell color
      .def("add_cell_color_quantity", &ps::SparseVolumeGrid::addCellColorQuantity<Eigen::MatrixXf>, nb::arg("name"),
           nb::arg("colors"), nb::rv_policy::reference)

      // Node color
      .def("add_node_color_quantity", &ps::SparseVolumeGrid::addNodeColorQuantity<Eigen::MatrixXi, Eigen::MatrixXf>,
           nb::arg("name"), nb::arg("node_indices"), nb::arg("node_colors"), nb::rv_policy::reference)

      ;

  // Static adders and getters
  m.def("register_sparse_volume_grid", &ps::registerSparseVolumeGrid<Eigen::MatrixXi>, nb::arg("name"),
        nb::arg("origin"), nb::arg("grid_cell_width"), nb::arg("occupied_cells"), nb::rv_policy::reference);

  m.def("remove_sparse_volume_grid", &polyscope::removeSparseVolumeGrid);
  m.def("get_sparse_volume_grid", &polyscope::getSparseVolumeGrid, nb::rv_policy::reference);
  m.def("has_sparse_volume_grid", &polyscope::hasSparseVolumeGrid);
}
