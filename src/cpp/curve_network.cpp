#include "Eigen/Dense"

#include "polyscope/curve_network.h"
#include "polyscope/polyscope.h"

#include "utils.h"


// clang-format off
void bind_curve_network(nb::module_& m) {
  
  // == Helper classes
  nb::class_<ps::CurveNetworkPickResult>(m, "CurveNetworkPickResult")
   .def(nb::init<>())
   .def_ro("element_type", &ps::CurveNetworkPickResult::elementType)
   .def_ro("index", &ps::CurveNetworkPickResult::index)
   .def_ro("t_edge", &ps::CurveNetworkPickResult::tEdge)
  ;
  
  // Scalar quantities
  bindScalarQuantity<ps::CurveNetworkNodeScalarQuantity>(m, "CurveNetworkNodeScalarQuantity");
  bindScalarQuantity<ps::CurveNetworkEdgeScalarQuantity>(m, "CurveNetworkEdgeScalarQuantity");

  // Color quantities
  bindColorQuantity<ps::CurveNetworkNodeColorQuantity>(m, "CurveNetworkNodeColorQuantity");
  bindColorQuantity<ps::CurveNetworkEdgeColorQuantity>(m, "CurveNetworkEdgeColorQuantity");

  // Vector quantities
  bindVectorQuantity<ps::CurveNetworkNodeVectorQuantity>(m, "CurveNetworkNodeVectorQuantity");
  bindVectorQuantity<ps::CurveNetworkEdgeVectorQuantity>(m, "CurveNetworkEdgeVectorQuantity");


  // == Main class
  bindStructure<ps::CurveNetwork>(m, "CurveNetwork")

    // basics
    .def_ro("node_positions", &ps::CurveNetwork::nodePositions, nb::rv_policy::reference)
    .def_ro("edge_inds", &ps::CurveNetwork::edgeInds, nb::rv_policy::reference)
    .def("update_node_positions", &ps::CurveNetwork::updateNodePositions<Eigen::MatrixXf>, "Update node positions")
    .def("update_node_positions2D", &ps::CurveNetwork::updateNodePositions2D<Eigen::MatrixXf>, "Update node positions")
    .def("update_curve_network", &ps::CurveNetwork::updateCurveNetwork<Eigen::MatrixXf, Eigen::MatrixXi>,
         nb::arg("nodes"), nb::arg("edges"), "Update curve network nodes and edges (counts may change)")
    .def("update_curve_network2D", &ps::CurveNetwork::updateCurveNetwork2D<Eigen::MatrixXf, Eigen::MatrixXi>,
         nb::arg("nodes"), nb::arg("edges"), "Update 2D curve network nodes and edges (counts may change)")
    .def("update_curve_network_line", &ps::CurveNetwork::updateCurveNetworkLine<Eigen::MatrixXf>,
         nb::arg("nodes"), "Update curve network nodes with line connectivity")
    .def("update_curve_network_line2D", &ps::CurveNetwork::updateCurveNetworkLine2D<Eigen::MatrixXf>,
         nb::arg("nodes"), "Update 2D curve network nodes with line connectivity")
    .def("update_curve_network_loop", &ps::CurveNetwork::updateCurveNetworkLoop<Eigen::MatrixXf>,
         nb::arg("nodes"), "Update curve network nodes with loop connectivity")
    .def("update_curve_network_loop2D", &ps::CurveNetwork::updateCurveNetworkLoop2D<Eigen::MatrixXf>,
         nb::arg("nodes"), "Update 2D curve network nodes with loop connectivity")
    .def("update_curve_network_segments", &ps::CurveNetwork::updateCurveNetworkSegments<Eigen::MatrixXf>,
         nb::arg("nodes"), "Update curve network nodes with segment connectivity")
    .def("update_curve_network_segments2D", &ps::CurveNetwork::updateCurveNetworkSegments2D<Eigen::MatrixXf>,
         nb::arg("nodes"), "Update 2D curve network nodes with segment connectivity")
    .def("set_edges_line", &ps::CurveNetwork::setEdgesLine, "Set line edge connectivity on-device")
    .def("set_edges_loop", &ps::CurveNetwork::setEdgesLoop, "Set loop edge connectivity on-device")
    .def("set_edges_segments", &ps::CurveNetwork::setEdgesSegments, "Set segments edge connectivity on-device")
    .def("reserve_curve_network_capacity", &ps::CurveNetwork::reserveCurveNetworkCapacity,
         nb::arg("n_nodes"), nb::arg("n_edges"), "Reserve curve network capacity")
    .def("n_nodes", &ps::CurveNetwork::nNodes, "# nodes")
    .def("n_edges", &ps::CurveNetwork::nEdges, "# edges")

    // options
    .def("set_radius", &ps::CurveNetwork::setRadius, "Set radius")
    .def("get_radius", &ps::CurveNetwork::getRadius, "Get radius")
    .def("set_color", &ps::CurveNetwork::setColor, "Set color")
    .def("get_color", &ps::CurveNetwork::getColor, "Get color")
    .def("set_material", &ps::CurveNetwork::setMaterial, "Set material")
    .def("add_node_index_labels", [](ps::CurveNetwork& s, std::optional<std::string> name) { return name ? s.addNodeIndexLabels(*name) : s.addNodeIndexLabels(); }, nb::arg("name") = nb::none(), nb::rv_policy::reference)
    .def("add_edge_index_labels", [](ps::CurveNetwork& s, std::optional<std::string> name) { return name ? s.addEdgeIndexLabels(*name) : s.addEdgeIndexLabels(); }, nb::arg("name") = nb::none(), nb::rv_policy::reference)
    .def("get_material", &ps::CurveNetwork::getMaterial, "Get material")
    
    // picking
    .def("interpret_pick_result", &ps::CurveNetwork::interpretPickResult)
    
    // variable radius
    .def("set_node_radius_quantity", nb::overload_cast<std::string, bool>(&ps::CurveNetwork::setNodeRadiusQuantity), 
            nb::arg("quantity_name"), nb::arg("autoscale"))
    .def("set_edge_radius_quantity", nb::overload_cast<std::string, bool>(&ps::CurveNetwork::setEdgeRadiusQuantity), 
            nb::arg("quantity_name"), nb::arg("autoscale"))
    .def("clear_node_radius_quantity", &ps::CurveNetwork::clearNodeRadiusQuantity)
    .def("clear_edge_radius_quantity", &ps::CurveNetwork::clearEdgeRadiusQuantity)

    // quantities
    .def("add_node_color_quantity", &ps::CurveNetwork::addNodeColorQuantity<Eigen::MatrixXf>, "Add a color function at nodes",
        nb::arg("name"), nb::arg("values"), nb::rv_policy::reference)
    .def("add_edge_color_quantity", &ps::CurveNetwork::addEdgeColorQuantity<Eigen::MatrixXf>, "Add a color function at edges",
        nb::arg("name"), nb::arg("values"), nb::rv_policy::reference)
    .def("add_node_scalar_quantity", &ps::CurveNetwork::addNodeScalarQuantity<Eigen::VectorXf>, "Add a scalar function at nodes",
        nb::arg("name"), nb::arg("values"), nb::arg("data_type")=ps::DataType::STANDARD, nb::rv_policy::reference)
    .def("add_edge_scalar_quantity", &ps::CurveNetwork::addEdgeScalarQuantity<Eigen::VectorXf>, "Add a scalar function at edge",
        nb::arg("name"), nb::arg("values"), nb::arg("data_type")=ps::DataType::STANDARD, nb::rv_policy::reference)
    .def("add_node_vector_quantity", &ps::CurveNetwork::addNodeVectorQuantity<Eigen::MatrixXf>, "Add a vector function at nodes",
        nb::arg("name"), nb::arg("values"), nb::arg("vector_type")=ps::VectorType::STANDARD, nb::rv_policy::reference)
    .def("add_node_vector_quantity2D", &ps::CurveNetwork::addNodeVectorQuantity2D<Eigen::MatrixXf>, "Add a vector function at nodes",
        nb::arg("name"), nb::arg("values"), nb::arg("vector_type")=ps::VectorType::STANDARD, nb::rv_policy::reference)
    .def("add_edge_vector_quantity", &ps::CurveNetwork::addEdgeVectorQuantity<Eigen::MatrixXf>, "Add a vector function at edges",
        nb::arg("name"), nb::arg("values"), nb::arg("vector_type")=ps::VectorType::STANDARD, nb::rv_policy::reference)
    .def("add_edge_vector_quantity2D", &ps::CurveNetwork::addEdgeVectorQuantity2D<Eigen::MatrixXf>, "Add a vector function at edges",
        nb::arg("name"), nb::arg("values"), nb::arg("vector_type")=ps::VectorType::STANDARD, nb::rv_policy::reference);

  // Static adders and getters
  m.def("register_curve_network", &ps::registerCurveNetwork<Eigen::MatrixXf, Eigen::MatrixXi>, 
      nb::arg("name"), nb::arg("nodes"), nb::arg("edges"),
      "Register a curve network", nb::rv_policy::reference);
  m.def("register_curve_network2D", &ps::registerCurveNetwork2D<Eigen::MatrixXf, Eigen::MatrixXi>, 
      nb::arg("name"), nb::arg("nodes"), nb::arg("edges"),
      "Register a curve network", nb::rv_policy::reference);
  
  m.def("register_curve_network_line", &ps::registerCurveNetworkLine<Eigen::MatrixXf>, 
      nb::arg("name"), nb::arg("nodes"), 
      "Register a curve network", nb::rv_policy::reference);
  m.def("register_curve_network_line2D", &ps::registerCurveNetworkLine2D<Eigen::MatrixXf>, 
      nb::arg("name"), nb::arg("nodes"),
      "Register a curve network", nb::rv_policy::reference);
  
  m.def("register_curve_network_loop", &ps::registerCurveNetworkLoop<Eigen::MatrixXf>, 
      nb::arg("name"), nb::arg("nodes"),
      "Register a curve network", nb::rv_policy::reference);
  m.def("register_curve_network_loop2D", &ps::registerCurveNetworkLoop2D<Eigen::MatrixXf>, 
      nb::arg("name"), nb::arg("nodes"), 
      "Register a curve network", nb::rv_policy::reference);
  
  m.def("register_curve_network_segments", &ps::registerCurveNetworkSegments<Eigen::MatrixXf>, 
      nb::arg("name"), nb::arg("nodes"), 
      "Register a curve network", nb::rv_policy::reference);
  m.def("register_curve_network_segments2D", &ps::registerCurveNetworkSegments2D<Eigen::MatrixXf>, 
      nb::arg("name"), nb::arg("nodes"),
      "Register a curve network", nb::rv_policy::reference);

  m.def("remove_curve_network", &polyscope::removeCurveNetwork, "Remove a curve network by name");
  m.def("get_curve_network", &polyscope::getCurveNetwork, "Get a curve network by name", nb::rv_policy::reference);
  m.def("has_curve_network", &polyscope::hasCurveNetwork, "Check for a curve network by name");

}
// clang-format on
