#include "imgui.h"
#include "implot.h"

#include "Eigen/Dense"

#include "../utils.h"
#include "imgui_utils.h"

void bind_implot_structs(nb::module_& m);
void bind_implot_methods(nb::module_& m);
void bind_implot_enums(nb::module_& m);

void bind_implot(nb::module_& m) {
  auto implot_module = m.def_submodule("implot", "ImPlot bindings");

  implot_module.attr("IMPLOT_AUTO") = IMPLOT_AUTO;
  implot_module.attr("IMPLOT_AUTO_COL") = from_vec4(IMPLOT_AUTO_COL);

  bind_implot_structs(implot_module);
  bind_implot_methods(implot_module);
  bind_implot_enums(implot_module);
}

// clang-format off

void bind_implot_structs(nb::module_& m) {

    #define SPEC_VEC4_PROPERTY(name)                          \
        def_prop_rw(#name, [](const ImPlotSpec& spec) {      \
            return from_vec4(spec.name);                      \
        }, [](ImPlotSpec& spec, const Vec4T& value) {         \
            spec.name = to_vec4(value);                       \
        })

    nb::class_<ImPlotSpec>(m, "ImPlotSpec")
        .def(nb::init<>())
        .def(
            "__init__",
            [](ImPlotSpec* self,
               const Vec4T& LineColor,
               float LineWeight,
               const Vec4T& FillColor,
               float FillAlpha,
               ImPlotMarker Marker,
               float MarkerSize,
               const Vec4T& MarkerLineColor,
               const Vec4T& MarkerFillColor,
               float Size,
               int Offset,
               int Stride,
               ImPlotItemFlags Flags) {
                new (self) ImPlotSpec();
                self->LineColor = to_vec4(LineColor);
                self->LineWeight = LineWeight;
                self->FillColor = to_vec4(FillColor);
                self->FillAlpha = FillAlpha;
                self->Marker = Marker;
                self->MarkerSize = MarkerSize;
                self->MarkerLineColor = to_vec4(MarkerLineColor);
                self->MarkerFillColor = to_vec4(MarkerFillColor);
                self->Size = Size;
                self->Offset = Offset;
                self->Stride = Stride;
                self->Flags = Flags;
            },
            nb::kw_only(),
            nb::arg("LineColor") = from_vec4(IMPLOT_AUTO_COL),
            nb::arg("LineWeight") = 1.0f,
            nb::arg("FillColor") = from_vec4(IMPLOT_AUTO_COL),
            nb::arg("FillAlpha") = 1.0f,
            nb::arg("Marker") = static_cast<ImPlotMarker>(ImPlotMarker_None),
            nb::arg("MarkerSize") = 4.0f,
            nb::arg("MarkerLineColor") = from_vec4(IMPLOT_AUTO_COL),
            nb::arg("MarkerFillColor") = from_vec4(IMPLOT_AUTO_COL),
            nb::arg("Size") = 4.0f,
            nb::arg("Offset") = 0,
            nb::arg("Stride") = IMPLOT_AUTO,
            nb::arg("Flags") = static_cast<ImPlotItemFlags>(ImPlotItemFlags_None)
        )
        .SPEC_VEC4_PROPERTY(LineColor)
        .def_rw("LineWeight", &ImPlotSpec::LineWeight)
        .SPEC_VEC4_PROPERTY(FillColor)
        .def_rw("FillAlpha", &ImPlotSpec::FillAlpha)
        .def_rw("Marker", &ImPlotSpec::Marker)
        .def_rw("MarkerSize", &ImPlotSpec::MarkerSize)
        .SPEC_VEC4_PROPERTY(MarkerLineColor)
        .SPEC_VEC4_PROPERTY(MarkerFillColor)
        .def_rw("Size", &ImPlotSpec::Size)
        .def_rw("Offset", &ImPlotSpec::Offset)
        .def_rw("Stride", &ImPlotSpec::Stride)
        .def_rw("Flags", &ImPlotSpec::Flags)
        // Note: Raw pointer array fields (LineColors, FillColors, MarkerSizes,
        // MarkerLineColors, MarkerFillColors) are not bound directly to avoid
        // dangling pointer lifetimes in Python.
    ;

    #undef SPEC_VEC4_PROPERTY

    #define VEC2_PROPERTY(name)                              \
        def_prop_rw(#name, [](const ImPlotStyle& style) {   \
            return from_vec2(style.name);                    \
        }, [](ImPlotStyle& style, const Vec2T& value) {      \
            style.name = to_vec2(value);                     \
        })

    nb::class_<ImPlotStyle>(m, "ImPlotStyle")
        // Plot styling variables
        .VEC2_PROPERTY(PlotDefaultSize)
        .VEC2_PROPERTY(PlotMinSize)
        .def_rw("PlotBorderSize", &ImPlotStyle::PlotBorderSize)
        .def_rw("MinorAlpha", &ImPlotStyle::MinorAlpha)
        .VEC2_PROPERTY(MajorTickLen)
        .VEC2_PROPERTY(MinorTickLen)
        .VEC2_PROPERTY(MajorTickSize)
        .VEC2_PROPERTY(MinorTickSize)
        .VEC2_PROPERTY(MajorGridSize)
        .VEC2_PROPERTY(MinorGridSize)
        .VEC2_PROPERTY(PlotPadding)
        .VEC2_PROPERTY(LabelPadding)
        .VEC2_PROPERTY(LegendPadding)
        .VEC2_PROPERTY(LegendInnerPadding)
        .VEC2_PROPERTY(LegendSpacing)
        .VEC2_PROPERTY(MousePosPadding)
        .VEC2_PROPERTY(AnnotationPadding)
        .VEC2_PROPERTY(FitPadding)
        .def_rw("DigitalPadding", &ImPlotStyle::DigitalPadding)
        .def_rw("DigitalSpacing", &ImPlotStyle::DigitalSpacing)

        // Style colors
        .def("GetColor", [](const ImPlotStyle& style, int idx) {
            if (idx < 0 || idx >= ImPlotCol_COUNT) {
                throw std::out_of_range("Color index out of range: " + std::to_string(idx));
            }
            return from_vec4(style.Colors[idx]);
        }, nb::arg("idx"), "Get color by index")

        .def("SetColor", [](ImPlotStyle& style, int idx, const Vec4T& color) {
            if (idx < 0 || idx >= ImPlotCol_COUNT) {
                throw std::out_of_range("Color index out of range: " + std::to_string(idx));
            }
            style.Colors[idx] = to_vec4(color);
        }, nb::arg("idx"), nb::arg("color"), "Set color by index")

        .def("GetColorCount", [](ImPlotStyle& style) {
            return static_cast<uint32_t>(ImPlotCol_COUNT);
        }, "Get total number of colors")

        // Colormap
        .def_rw("Colormap", &ImPlotStyle::Colormap)

        // Settings/flags
        .def_rw("UseLocalTime", &ImPlotStyle::UseLocalTime)
        .def_rw("UseISO8601", &ImPlotStyle::UseISO8601)
        .def_rw("Use24HourClock", &ImPlotStyle::Use24HourClock)
    ;

    #undef VEC2_PROPERTY

    nb::class_<ImPlotInputMap>(m, "ImPlotInputMap")
        .def_rw("Pan", &ImPlotInputMap::Pan)
        .def_rw("PanMod", &ImPlotInputMap::PanMod)
        .def_rw("Fit", &ImPlotInputMap::Fit)
        .def_rw("Select", &ImPlotInputMap::Select)
        .def_rw("SelectCancel", &ImPlotInputMap::SelectCancel)
        .def_rw("SelectMod", &ImPlotInputMap::SelectMod)
        .def_rw("SelectHorzMod", &ImPlotInputMap::SelectHorzMod)
        .def_rw("SelectVertMod", &ImPlotInputMap::SelectVertMod)
        .def_rw("Menu", &ImPlotInputMap::Menu)
        .def_rw("OverrideMod", &ImPlotInputMap::OverrideMod)
        .def_rw("ZoomMod", &ImPlotInputMap::ZoomMod)
        .def_rw("ZoomRate", &ImPlotInputMap::ZoomRate)
    ;

}

void bind_implot_methods(nb::module_& m) {
    
    //-----------------------------------------------------------------------------
    // [SECTION] Begin/End Plot
    //-----------------------------------------------------------------------------

    // IMPLOT_API bool BeginPlot(const char* title_id, const ImVec2& size=ImVec2(-1,0), ImPlotFlags flags=0);
    m.def(
        "BeginPlot",
        [](const char* title_id, const Vec2T& size, ImPlotFlags flags) {
            return ImPlot::BeginPlot(title_id, to_vec2(size), flags);
        },
        nb::arg("title_id"),
        nb::arg("size") = std::make_tuple(-1.f, 0.f),
        nb::arg("flags") = 0
    );

    // IMPLOT_API void EndPlot();
    m.def("EndPlot", []() { ImPlot::EndPlot(); });

    /*
    IMPLOT_API bool BeginSubplots(const char* title_id,
                                int rows,
                                int cols,
                                const ImVec2& size,
                                ImPlotSubplotFlags flags = 0,
                                float* row_ratios        = nullptr,
                                float* col_ratios        = nullptr);
    */
    m.def(
        "BeginSubplots",
        [](const char* title_id, int rows, int cols, const Vec2T& size, ImPlotSubplotFlags flags, std::vector<float> row_ratios, std::vector<float> col_ratios) {

            float* row_ratios_ptr = nullptr;
            float* col_ratios_ptr = nullptr;
            if(row_ratios.size() > 0) {
                if((int)row_ratios.size() != rows) throw std::runtime_error("invalid row_ratios size");
                row_ratios_ptr = row_ratios.data();
            }
            if(col_ratios.size() > 0) {
                if((int)col_ratios.size() != cols) throw std::runtime_error("invalid col_ratios size");
                col_ratios_ptr = col_ratios.data();
            }

            return ImPlot::BeginSubplots(title_id, rows, cols, to_vec2(size), flags, row_ratios_ptr, col_ratios_ptr);
        },
        nb::arg("title_id"),
        nb::arg("rows"),
        nb::arg("cols"),
        nb::arg("size") = std::make_tuple(-1.f, 0.f),
        nb::arg("flags") = 0,
        nb::arg("row_ratios") = std::vector<float>(),
        nb::arg("col_ratios") = std::vector<float>()
    );

    // IMPLOT_API void EndSubplots();
    m.def("EndSubplots", []() { ImPlot::EndSubplots(); });


    //-----------------------------------------------------------------------------
    // [SECTION] Setup
    //-----------------------------------------------------------------------------
    
    // IMPLOT_API void SetupAxis(ImAxis axis, const char* label=nullptr, ImPlotAxisFlags flags=0);
    m.def(
        "SetupAxis",
        [](ImAxis axis, const char* label, ImPlotAxisFlags flags) {
            ImPlot::SetupAxis(axis, label, flags);
        },
        nb::arg("axis"),
        nb::arg("label") = "",
        nb::arg("flags") = 0
    );

    // IMPLOT_API void SetupAxisLimits(ImAxis axis, double v_min, double v_max, ImPlotCond cond = ImPlotCond_Once);
    m.def(
        "SetupAxisLimits",
        [](ImAxis axis, double v_min, double v_max, ImPlotCond cond) {
            ImPlot::SetupAxisLimits(axis, v_min, v_max, cond);
        },
        nb::arg("axis"),
        nb::arg("vmin"),
        nb::arg("vmax"),
        nb::arg("cond") = (int)ImPlotCond_Once
    );

    // IMPLOT_API void SetupAxisFormat(ImAxis axis, const char* fmt);
    m.def(
        "SetupAxisFormat",
        [](ImAxis axis, const char* fmt) {
            ImPlot::SetupAxisFormat(axis, fmt);
        },
        nb::arg("axis"),
        nb::arg("fmt")
    );


    // IMPLOT_API void SetupAxisTicks(ImAxis axis, const double* values, int n_ticks, const char* const labels[]=nullptr, bool keep_default=false);
    m.def(
        "SetupAxisTicks",
        [](ImAxis axis, const Eigen::VectorXd& values, const std::vector<std::string>& labels, bool keep_default) {
            if(labels.size() > 0 && (labels.size() != values.size())) throw std::runtime_error("input sizes don't match");
            const auto _labels = convert_string_items(labels);
            ImPlot::SetupAxisTicks(axis, values.data(), values.size(), labels.size() == 0 ? nullptr : _labels.data(), keep_default);
        },
        nb::arg("axis"),
        nb::arg("values"),
        nb::arg("labels") = std::vector<std::string>(),
        nb::arg("keep_default") = false
    );

    // IMPLOT_API void SetupAxisTicks(ImAxis axis, const double* values, int n_ticks, const char* const labels[]=nullptr, bool keep_default=false);
    m.def(
        "SetupAxisTicks",
        [](ImAxis axis, double v_min, double v_max, int n_ticks, const std::vector<std::string>& labels, bool keep_default) {
            if(labels.size() > 0 && (labels.size() != n_ticks)) throw std::runtime_error("input sizes don't match");
            const auto _labels = convert_string_items(labels);
            ImPlot::SetupAxisTicks(axis, v_min, v_max, n_ticks, labels.size() == 0 ? nullptr : _labels.data(), keep_default);
        },
        nb::arg("axis"),
        nb::arg("v_min"),
        nb::arg("v_max"),
        nb::arg("n_ticks"),
        nb::arg("labels") = std::vector<std::string>(),
        nb::arg("keep_default") = false
    );


    // IMPLOT_API void SetupAxisScale(ImAxis axis, ImPlotScale scale);
    m.def(
        "SetupAxisScale",
        [](ImAxis axis, ImPlotScale scale) {
            ImPlot::SetupAxisScale(axis, scale);
        },
        nb::arg("axis"),
        nb::arg("scale")
    );

    // IMPLOT_API void SetupAxisLimitsConstraints(ImAxis axis, double v_min, double v_max);
    m.def(
        "SetupAxisLimitsConstraints",
        [](ImAxis axis, double v_min, double v_max) {
            ImPlot::SetupAxisLimitsConstraints(axis, v_min, v_max);
        },
        nb::arg("axis"),
        nb::arg("v_min"),
        nb::arg("v_max")
    );

    // IMPLOT_API void SetupAxisZoomConstraints(ImAxis axis, double z_min, double z_max);
    m.def(
        "SetupAxisZoomConstraints",
        [](ImAxis axis, double z_min, double z_max) {
            ImPlot::SetupAxisZoomConstraints(axis, z_min, z_max);
        },
        nb::arg("axis"),
        nb::arg("z_min"),
        nb::arg("z_max")
    );

    // IMPLOT_API void SetupAxes(const char* x_label, const char* y_label, ImPlotAxisFlags x_flags=0, ImPlotAxisFlags y_flags=0);
    m.def(
        "SetupAxes",
        [](const char* x_label, const char* y_label, ImPlotAxisFlags x_flags, ImPlotAxisFlags y_flags) {
            ImPlot::SetupAxes(x_label, y_label, x_flags, y_flags);
        },
        nb::arg("x_label"),
        nb::arg("y_label"),
        nb::arg("x_flags") = 0,
        nb::arg("y_flags") = 0
    );

    // IMPLOT_API void SetupAxesLimits(double x_min, double x_max, double y_min, double y_max, ImPlotCond cond = ImPlotCond_Once);
    m.def(
        "SetupAxesLimits",
        [](double x_min, double x_max, double y_min, double y_max, ImPlotCond cond) {
            ImPlot::SetupAxesLimits(x_min, x_max, y_min, y_max, cond);
        },
        nb::arg("x_min"),
        nb::arg("x_max"),
        nb::arg("y_min"),
        nb::arg("y_max"),
        nb::arg("cond") = (int)ImPlotCond_Once
    );

    // IMPLOT_API void SetupLegend(ImPlotLocation location, ImPlotLegendFlags flags=0);
    m.def(
        "SetupLegend",
        [](ImPlotLocation location, ImPlotLegendFlags flags) {
            ImPlot::SetupLegend(location, flags);
        },
        nb::arg("location"),
        nb::arg("flags") = 0
    );

    // IMPLOT_API void SetupMouseText(ImPlotLocation location, ImPlotMouseTextFlags flags=0);
    m.def(
        "SetupMouseText",
        [](ImPlotLocation location, ImPlotMouseTextFlags flags) {
            ImPlot::SetupMouseText(location, flags);
        },
        nb::arg("location"),
        nb::arg("flags") = 0
    );

    // IMPLOT_API void SetupFinish();
    m.def(
        "SetupFinish",
        []() {
            ImPlot::SetupFinish();
        }
    );


    //-----------------------------------------------------------------------------
    // [SECTION] Plot Items
    //-----------------------------------------------------------------------------

    // PlotLine

    // IMPLOT_TMP void PlotLine(const char* label_id, const T* values, int count, double xscale=1, double xstart=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotLine",
        [](const char* label_id, const Eigen::VectorXd& values, double xscale, double xstart, const ImPlotSpec& spec) {
            ImPlot::PlotLine(label_id, values.data(), values.size(), xscale, xstart, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("xscale")=1.,
        nb::arg("xstart")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotLine(const char* label_id, const T* xs, const T* ys, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotLine",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotLine(label_id, xs.data(), ys.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotScatter

    // IMPLOT_TMP void PlotScatter(const char* label_id, const T* values, int count, double xscale=1, double xstart=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotScatter",
        [](const char* label_id, const Eigen::VectorXd& values, double xscale, double xstart, const ImPlotSpec& spec) {
            ImPlot::PlotScatter(label_id, values.data(), values.size(), xscale, xstart, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("xscale")=1.,
        nb::arg("xstart")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotScatter(const char* label_id, const T* xs, const T* ys, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotScatter",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotScatter(label_id, xs.data(), ys.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotBubbles

    // IMPLOT_TMP void PlotBubbles(const char* label_id, const T* values, const T* szs, int count, double xscale=1, double xstart=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotBubbles",
        [](const char* label_id, const Eigen::VectorXd& values, const Eigen::VectorXd& szs, double xscale, double xstart, const ImPlotSpec& spec) {
            if(values.size() != szs.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotBubbles(label_id, values.data(), szs.data(), values.size(), xscale, xstart, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("szs"),
        nb::arg("xscale")=1.,
        nb::arg("xstart")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotBubbles(const char* label_id, const T* xs, const T* ys, const T* szs, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotBubbles",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const Eigen::VectorXd& szs, const ImPlotSpec& spec) {
            if(xs.size() != ys.size() || xs.size() != szs.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotBubbles(label_id, xs.data(), ys.data(), szs.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("szs"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotPolygon

    // IMPLOT_TMP void PlotPolygon(const char* label_id, const T* xs, const T* ys, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotPolygon",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotPolygon(label_id, xs.data(), ys.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotStairs

    // IMPLOT_TMP void PlotStairs(const char* label_id, const T* values, int count, double xscale=1, double xstart=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotStairs",
        [](const char* label_id, const Eigen::VectorXd& values, double xscale, double xstart, const ImPlotSpec& spec) {
            ImPlot::PlotStairs(label_id, values.data(), values.size(), xscale, xstart, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("xscale")=1.,
        nb::arg("xstart")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotStairs(const char* label_id, const T* xs, const T* ys, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotStairs",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotStairs(label_id, xs.data(), ys.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotShaded

    // IMPLOT_TMP void PlotShaded(const char* label_id, const T* values, int count, double yref=0, double xscale=1, double xstart=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotShaded",
        [](const char* label_id, const Eigen::VectorXd& values, double yref, double xscale, double xstart, const ImPlotSpec& spec) {
            ImPlot::PlotShaded(label_id, values.data(), values.size(), yref, xscale, xstart, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("yref")=0.,
        nb::arg("xscale")=1.,
        nb::arg("xstart")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotShaded(const char* label_id, const T* xs, const T* ys, int count, double yref=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotShaded",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, double yref, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotShaded(label_id, xs.data(), ys.data(), xs.size(), yref, spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("yref")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotShaded(const char* label_id, const T* xs, const T* ys1, const T* ys2, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotShaded",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys1, const Eigen::VectorXd& ys2, const ImPlotSpec& spec) {
            if(xs.size() != ys1.size()) throw std::runtime_error("invalid input sizes");
            if(xs.size() != ys2.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotShaded(label_id, xs.data(), ys1.data(), ys2.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys1"),
        nb::arg("ys2"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotBars

    // IMPLOT_TMP void PlotBars(const char* label_id, const T* values, int count, double bar_size=0.67, double shift=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotBars",
        [](const char* label_id, const Eigen::VectorXd& values, double bar_size, double shift, const ImPlotSpec& spec) {
            ImPlot::PlotBars(label_id, values.data(), values.size(), bar_size, shift, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("bar_size")=0.67,
        nb::arg("shift")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotBars(const char* label_id, const T* xs, const T* ys, int count, double bar_size, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotBars",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, double bar_size, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotBars(label_id, xs.data(), ys.data(), xs.size(), bar_size, spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("bar_size"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotBarGroups

    // IMPLOT_TMP void PlotBarGroups(const char* const label_ids[], const T* values, int item_count, int group_count, double group_size=0.67, double shift=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotBarGroups",
        [](const std::vector<std::string>& label_ids, const Eigen::MatrixXd& values, double group_size, double shift, const ImPlotSpec& spec) {
            if(label_ids.size() != values.rows()) throw std::runtime_error("label_ids size must match values rows");
            const auto _label_ids = convert_string_items(label_ids);
            ImPlot::PlotBarGroups(_label_ids.data(), values.data(), values.rows(), values.cols(), group_size, shift, spec);
        },
        nb::arg("label_ids"),
        nb::arg("values"),
        nb::arg("group_size")=0.67,
        nb::arg("shift")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotErrorBars

    // IMPLOT_TMP void PlotErrorBars(const char* label_id, const T* xs, const T* ys, const T* err, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotErrorBars",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const Eigen::VectorXd& err, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            if(xs.size() != err.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotErrorBars(label_id, xs.data(), ys.data(), err.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("err"),
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotErrorBars(const char* label_id, const T* xs, const T* ys, const T* neg, const T* pos, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotErrorBars",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const Eigen::VectorXd& neg, const Eigen::VectorXd& pos, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            if(xs.size() != neg.size()) throw std::runtime_error("invalid input sizes");
            if(xs.size() != pos.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotErrorBars(label_id, xs.data(), ys.data(), neg.data(), pos.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("neg"),
        nb::arg("pos"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotStems

    // IMPLOT_TMP void PlotStems(const char* label_id, const T* values, int count, double ref=0, double scale=1, double start=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotStems",
        [](const char* label_id, const Eigen::VectorXd& values, double ref, double scale, double start, const ImPlotSpec& spec) {
            ImPlot::PlotStems(label_id, values.data(), values.size(), ref, scale, start, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("ref")=0.,
        nb::arg("scale")=1.,
        nb::arg("start")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // IMPLOT_TMP void PlotStems(const char* label_id, const T* xs, const T* ys, int count, double ref=0, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotStems",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, double ref, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotStems(label_id, xs.data(), ys.data(), xs.size(), ref, spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("ref")=0.,
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotInfLines

    // IMPLOT_TMP void PlotInfLines(const char* label_id, const T* values, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotInfLines",
        [](const char* label_id, const Eigen::VectorXd& values, const ImPlotSpec& spec) {
            ImPlot::PlotInfLines(label_id, values.data(), values.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("spec")=ImPlotSpec()
    );

    // PlotPieChart

    // IMPLOT_TMP void PlotPieChart(const char* const label_ids[], const T* values, int count, double x, double y, double radius, const char* label_fmt="%.1f", double angle0=90, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotPieChart",
        [](const std::vector<std::string>& label_ids, const Eigen::VectorXd& values, double x, double y, double radius, const char* label_fmt, double angle0, const ImPlotSpec& spec) {
            if(label_ids.size() != values.size()) throw std::runtime_error("input sizes don't match");
            const auto _label_ids = convert_string_items(label_ids);
            ImPlot::PlotPieChart(_label_ids.data(), values.data(), values.size(), x, y, radius, label_fmt, angle0, spec);
        },
        nb::arg("label_ids"),
        nb::arg("values"),
        nb::arg("x"),
        nb::arg("y"),
        nb::arg("radius"),
        nb::arg("label_fmt") = "%.1f",
        nb::arg("angle0") = 90,
        nb::arg("spec") = ImPlotSpec()
    );

    // PlotHeatmap

    // IMPLOT_TMP void PlotHeatmap(const char* label_id, const T* values, int rows, int cols, double scale_min=0, double scale_max=0, const char* label_fmt="%.1f", const ImPlotPoint& bounds_min=ImPlotPoint(0,0), const ImPlotPoint& bounds_max=ImPlotPoint(1,1), const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotHeatmap",
        [](const char* label_id, const Eigen::MatrixXd& values, double scale_min, double scale_max, const char* label_fmt, const Vec2T& bounds_min, const Vec2T& bounds_max, const ImPlotSpec& spec) {
            ImPlotPoint pt_min(std::get<0>(bounds_min), std::get<1>(bounds_min));
            ImPlotPoint pt_max(std::get<0>(bounds_max), std::get<1>(bounds_max));
            ImPlot::PlotHeatmap(label_id, values.data(), values.rows(), values.cols(), scale_min, scale_max, label_fmt, pt_min, pt_max, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("scale_min") = 0.,
        nb::arg("scale_max") = 0.,
        nb::arg("label_fmt") = "%.1f",
        nb::arg("bounds_min") = Vec2T(0., 0.),
        nb::arg("bounds_max") = Vec2T(1., 1.),
        nb::arg("spec") = ImPlotSpec()
    );

    // PlotHistogram

    // IMPLOT_TMP double PlotHistogram(const char* label_id, const T* values, int count, int bins=ImPlotBin_Sturges, double bar_scale=1.0, ImPlotRange range=ImPlotRange(), const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotHistogram",
        [](const char* label_id, const Eigen::VectorXd& values, int bins, double bar_scale, const Vec2T& range, const ImPlotSpec& spec) {
            ImPlotRange imrange(std::get<0>(range), std::get<1>(range));
            return ImPlot::PlotHistogram(label_id, values.data(), values.size(), bins, bar_scale, imrange, spec);
        },
        nb::arg("label_id"),
        nb::arg("values"),
        nb::arg("bins") = (int)ImPlotBin_Sturges,
        nb::arg("bar_scale") = 1.0,
        nb::arg("range") = std::make_tuple(0.f, 0.f),
        nb::arg("spec") = ImPlotSpec()
    );

    // PlotHistogram2D

    // IMPLOT_TMP double PlotHistogram2D(const char* label_id, const T* xs, const T* ys, int count, int x_bins=ImPlotBin_Sturges, int y_bins=ImPlotBin_Sturges, ImPlotRect range=ImPlotRect(), const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotHistogram2D",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, int x_bins, int y_bins, const Vec4T& range, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlotRect imrange(std::get<0>(range), std::get<1>(range), std::get<2>(range), std::get<3>(range));
            return ImPlot::PlotHistogram2D(label_id, xs.data(), ys.data(), xs.size(), x_bins, y_bins, imrange, spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("x_bins") = (int)ImPlotBin_Sturges,
        nb::arg("y_bins") = (int)ImPlotBin_Sturges,
        nb::arg("range") = Vec4T(0., 0., 0., 0.),
        nb::arg("spec") = ImPlotSpec()
    );

    // PlotDigital

    // IMPLOT_TMP void PlotDigital(const char* label_id, const T* xs, const T* ys, int count, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotDigital",
        [](const char* label_id, const Eigen::VectorXd& xs, const Eigen::VectorXd& ys, const ImPlotSpec& spec) {
            if(xs.size() != ys.size()) throw std::runtime_error("invalid input sizes");
            ImPlot::PlotDigital(label_id, xs.data(), ys.data(), xs.size(), spec);
        },
        nb::arg("label_id"),
        nb::arg("xs"),
        nb::arg("ys"),
        nb::arg("spec") = ImPlotSpec()
    );

    // PlotImage

    // IMPLOT_API void PlotImage(const char* label_id, ImTextureRef tex_ref, const ImPlotPoint& bounds_min, const ImPlotPoint& bounds_max, const ImVec2& uv0=ImVec2(0,0), const ImVec2& uv1=ImVec2(1,1), const ImVec4& tint_col=ImVec4(1,1,1,1), const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotImage",
        [](const char* label_id, ImTextureID tex_ref, const Vec2T& bounds_min, const Vec2T& bounds_max, const Vec2T& uv0, const Vec2T& uv1, const Vec4T& tint_col, const ImPlotSpec& spec) {
            ImPlotPoint pt_min(std::get<0>(bounds_min), std::get<1>(bounds_min));
            ImPlotPoint pt_max(std::get<0>(bounds_max), std::get<1>(bounds_max));
            ImPlot::PlotImage(label_id, tex_ref, pt_min, pt_max, to_vec2(uv0), to_vec2(uv1), to_vec4(tint_col), spec);
        },
        nb::arg("label_id"),
        nb::arg("tex_ref"),
        nb::arg("bounds_min"),
        nb::arg("bounds_max"),
        nb::arg("uv0") = Vec2T(0.f, 0.f),
        nb::arg("uv1") = Vec2T(1.f, 1.f),
        nb::arg("tint_col") = Vec4T(1.f, 1.f, 1.f, 1.f),
        nb::arg("spec") = ImPlotSpec()
    );

    // PlotText

    // IMPLOT_API void PlotText(const char* text, double x, double y, const ImVec2& pix_offset=ImVec2(0,0), const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotText",
        [](const char* text, double x, double y, const Vec2T& pix_offset, const ImPlotSpec& spec) {
            ImPlot::PlotText(text, x, y, to_vec2(pix_offset), spec);
        },
        nb::arg("text"),
        nb::arg("x"),
        nb::arg("y"),
        nb::arg("pix_offset") = Vec2T(0.f, 0.f),
        nb::arg("spec") = ImPlotSpec()
    );

    // PlotDummy

    // IMPLOT_API void PlotDummy(const char* label_id, const ImPlotSpec& spec=ImPlotSpec());
    m.def(
        "PlotDummy",
        [](const char* label_id, const ImPlotSpec& spec) {
            ImPlot::PlotDummy(label_id, spec);
        },
        nb::arg("label_id"),
        nb::arg("spec") = ImPlotSpec()
    );


    //-----------------------------------------------------------------------------
    // [SECTION] Plot Tools
    //-----------------------------------------------------------------------------

    // IMPLOT_API bool DragPoint(int id, double* x, double* y, const ImVec4& col, float size = 4, ImPlotDragToolFlags flags = 0, bool* out_clicked = nullptr, bool* out_hovered = nullptr, bool* held = nullptr);
    m.def(
        "DragPoint",
        [](int id, double x, double y, const Vec4T& col, float size, ImPlotDragToolFlags flags) {
            bool result = ImPlot::DragPoint(id, &x, &y, to_vec4(col), size, flags);
            return std::make_tuple(result, x, y);
        },
        nb::arg("id"),
        nb::arg("x"),
        nb::arg("y"),
        nb::arg("col"),
        nb::arg("size") = 4.f,
        nb::arg("flags") = 0
    );

    // IMPLOT_API bool DragLineX(int id, double* x, const ImVec4& col, float thickness = 1, ImPlotDragToolFlags flags = 0, bool* out_clicked = nullptr, bool* out_hovered = nullptr, bool* held = nullptr);
    m.def(
        "DragLineX",
        [](int id, double x, const Vec4T& col, float thickness, ImPlotDragToolFlags flags) {
            bool result = ImPlot::DragLineX(id, &x, to_vec4(col), thickness, flags);
            return std::make_tuple(result, x);
        },
        nb::arg("id"),
        nb::arg("x"),
        nb::arg("col"),
        nb::arg("thickness") = 1.f,
        nb::arg("flags") = 0
    );

    // IMPLOT_API bool DragLineY(int id, double* y, const ImVec4& col, float thickness = 1, ImPlotDragToolFlags flags = 0, bool* out_clicked = nullptr, bool* out_hovered = nullptr, bool* held = nullptr);
    m.def(
        "DragLineY",
        [](int id, double y, const Vec4T& col, float thickness, ImPlotDragToolFlags flags) {
            bool result = ImPlot::DragLineY(id, &y, to_vec4(col), thickness, flags);
            return std::make_tuple(result, y);
        },
        nb::arg("id"),
        nb::arg("y"),
        nb::arg("col"),
        nb::arg("thickness") = 1.f,
        nb::arg("flags") = 0
    );

    // IMPLOT_API bool DragRect(int id, double* x1, double* y1, double* x2, double* y2, const ImVec4& col, ImPlotDragToolFlags flags = 0, bool* out_clicked = nullptr, bool* out_hovered = nullptr, bool* held = nullptr);
    m.def(
        "DragRect",
        [](int id, double x1, double y1, double x2, double y2, const Vec4T& col, ImPlotDragToolFlags flags) {
            bool result = ImPlot::DragRect(id, &x1, &y1, &x2, &y2, to_vec4(col), flags);
            return std::make_tuple(result, x1, y1, x2, y2);
        },
        nb::arg("id"),
        nb::arg("x1"),
        nb::arg("y1"),
        nb::arg("x2"),
        nb::arg("y2"),
        nb::arg("col"),
        nb::arg("flags") = 0
    );

    // IMPLOT_API void Annotation(double x, double y, const ImVec4& col, const ImVec2& pix_offset, bool clamp, bool round = false);
    m.def(
        "Annotation",
        [](double x, double y, const Vec4T& col, const Vec2T& pix_offset, bool clamp, bool round) {
            ImPlot::Annotation(x, y, to_vec4(col), to_vec2(pix_offset), clamp, round);
        },
        nb::arg("x"),
        nb::arg("y"),
        nb::arg("col"),
        nb::arg("pix_offset"),
        nb::arg("clamp"),
        nb::arg("round") = false
    );

    // IMPLOT_API void Annotation(double x, double y, const ImVec4& col, const ImVec2& pix_offset, bool clamp, const char* fmt, ...) IM_FMTARGS(6);
    m.def(
        "Annotation",
        [](double x, double y, const Vec4T& col, const Vec2T& pix_offset, bool clamp, const char* text) {
            ImPlot::Annotation(x, y, to_vec4(col), to_vec2(pix_offset), clamp, "%s", text);
        },
        nb::arg("x"),
        nb::arg("y"),
        nb::arg("col"),
        nb::arg("pix_offset"),
        nb::arg("clamp"),
        nb::arg("text")
    );

    // IMPLOT_API void TagX(double x, const ImVec4& col, bool round = false);
    m.def(
        "TagX",
        [](double x, const Vec4T& col, bool round) {
            ImPlot::TagX(x, to_vec4(col), round);
        },
        nb::arg("x"),
        nb::arg("col"),
        nb::arg("round") = false
    );

    // IMPLOT_API void TagX(double x, const ImVec4& col, const char* fmt, ...) IM_FMTARGS(3);
    m.def(
        "TagX",
        [](double x, const Vec4T& col, const char* text) {
            ImPlot::TagX(x, to_vec4(col), "%s", text);
        },
        nb::arg("x"),
        nb::arg("col"),
        nb::arg("text")
    );

    // IMPLOT_API void TagY(double y, const ImVec4& col, bool round = false);
    m.def(
        "TagY",
        [](double y, const Vec4T& col, bool round) {
            ImPlot::TagY(y, to_vec4(col), round);
        },
        nb::arg("y"),
        nb::arg("col"),
        nb::arg("round") = false
    );

    // IMPLOT_API void TagY(double y, const ImVec4& col, const char* fmt, ...) IM_FMTARGS(3);
    m.def(
        "TagY",
        [](double y, const Vec4T& col, const char* text) {
            ImPlot::TagY(y, to_vec4(col), "%s", text);
        },
        nb::arg("y"),
        nb::arg("col"),
        nb::arg("text")
    );

    //-----------------------------------------------------------------------------
    // [SECTION] Plot Utils
    //-----------------------------------------------------------------------------

    // IMPLOT_API void SetAxis(ImAxis axis);
    m.def(
        "SetAxis",
        [](ImAxis axis) {
            ImPlot::SetAxis(axis);
        },
        nb::arg("axis")
    );

    // IMPLOT_API void SetAxes(ImAxis x_axis, ImAxis y_axis);
    m.def(
        "SetAxes",
        [](ImAxis x_axis, ImAxis y_axis) {
            ImPlot::SetAxes(x_axis, y_axis);
        },
        nb::arg("x_axis"),
        nb::arg("y_axis")
    );

    // IMPLOT_API ImPlotPoint PixelsToPlot(const ImVec2& pix, ImAxis x_axis = IMPLOT_AUTO, ImAxis y_axis = IMPLOT_AUTO);
    m.def(
        "PixelsToPlot",
        [](const Vec2T& pix, ImAxis x_axis, ImAxis y_axis) {
            ImPlotPoint result = ImPlot::PixelsToPlot(to_vec2(pix), x_axis, y_axis);
            return std::make_tuple(result.x, result.y);
        },
        nb::arg("pix"),
        nb::arg("x_axis") = IMPLOT_AUTO,
        nb::arg("y_axis") = IMPLOT_AUTO
    );

    // IMPLOT_API ImPlotPoint PixelsToPlot(float x, float y, ImAxis x_axis = IMPLOT_AUTO, ImAxis y_axis = IMPLOT_AUTO);
    m.def(
        "PixelsToPlot",
        [](float x, float y, ImAxis x_axis, ImAxis y_axis) {
            ImPlotPoint result = ImPlot::PixelsToPlot(x, y, x_axis, y_axis);
            return std::make_tuple(result.x, result.y);
        },
        nb::arg("x"),
        nb::arg("y"),
        nb::arg("x_axis") = IMPLOT_AUTO,
        nb::arg("y_axis") = IMPLOT_AUTO
    );

    // IMPLOT_API ImVec2 PlotToPixels(const ImPlotPoint& plt, ImAxis x_axis = IMPLOT_AUTO, ImAxis y_axis = IMPLOT_AUTO);
    m.def(
        "PlotToPixels",
        [](const Vec2T& plt, ImAxis x_axis, ImAxis y_axis) {
            ImPlotPoint pt(std::get<0>(plt), std::get<1>(plt));
            ImVec2 result = ImPlot::PlotToPixels(pt, x_axis, y_axis);
            return std::make_tuple(result.x, result.y);
        },
        nb::arg("plt"),
        nb::arg("x_axis") = IMPLOT_AUTO,
        nb::arg("y_axis") = IMPLOT_AUTO
    );

    // IMPLOT_API ImVec2 PlotToPixels(double x, double y, ImAxis x_axis = IMPLOT_AUTO, ImAxis y_axis = IMPLOT_AUTO);
    m.def(
        "PlotToPixels",
        [](double x, double y, ImAxis x_axis, ImAxis y_axis) {
            ImVec2 result = ImPlot::PlotToPixels(x, y, x_axis, y_axis);
            return std::make_tuple(result.x, result.y);
        },
        nb::arg("x"),
        nb::arg("y"),
        nb::arg("x_axis") = IMPLOT_AUTO,
        nb::arg("y_axis") = IMPLOT_AUTO
    );

    // IMPLOT_API ImVec2 GetPlotPos();
    m.def(
        "GetPlotPos",
        []() {
            ImVec2 result = ImPlot::GetPlotPos();
            return std::make_tuple(result.x, result.y);
        }
    );

    // IMPLOT_API ImVec2 GetPlotSize();
    m.def(
        "GetPlotSize",
        []() {
            ImVec2 result = ImPlot::GetPlotSize();
            return std::make_tuple(result.x, result.y);
        }
    );

    // IMPLOT_API ImPlotPoint GetPlotMousePos(ImAxis x_axis = IMPLOT_AUTO, ImAxis y_axis = IMPLOT_AUTO);
    m.def(
        "GetPlotMousePos",
        [](ImAxis x_axis, ImAxis y_axis) {
            ImPlotPoint result = ImPlot::GetPlotMousePos(x_axis, y_axis);
            return std::make_tuple(result.x, result.y);
        },
        nb::arg("x_axis") = IMPLOT_AUTO,
        nb::arg("y_axis") = IMPLOT_AUTO
    );

    // IMPLOT_API ImPlotRect GetPlotLimits(ImAxis x_axis = IMPLOT_AUTO, ImAxis y_axis = IMPLOT_AUTO);
    m.def(
        "GetPlotLimits",
        [](ImAxis x_axis, ImAxis y_axis) {
            ImPlotRect result = ImPlot::GetPlotLimits(x_axis, y_axis);
            return std::make_tuple(result.X.Min, result.X.Max, result.Y.Min, result.Y.Max);
        },
        nb::arg("x_axis") = IMPLOT_AUTO,
        nb::arg("y_axis") = IMPLOT_AUTO
    );

    // IMPLOT_API bool IsPlotHovered();
    m.def(
        "IsPlotHovered",
        []() {
            return ImPlot::IsPlotHovered();
        }
    );

    // IMPLOT_API bool IsAxisHovered(ImAxis axis);
    m.def(
        "IsAxisHovered",
        [](ImAxis axis) {
            return ImPlot::IsAxisHovered(axis);
        },
        nb::arg("axis")
    );

    // IMPLOT_API bool IsSubplotsHovered();
    m.def(
        "IsSubplotsHovered",
        []() {
            return ImPlot::IsSubplotsHovered();
        }
    );

    // IMPLOT_API bool IsPlotSelected();
    m.def(
        "IsPlotSelected",
        []() {
            return ImPlot::IsPlotSelected();
        }
    );

    // IMPLOT_API ImPlotRect GetPlotSelection(ImAxis x_axis = IMPLOT_AUTO, ImAxis y_axis = IMPLOT_AUTO);
    m.def(
        "GetPlotSelection",
        [](ImAxis x_axis, ImAxis y_axis) {
            ImPlotRect result = ImPlot::GetPlotSelection(x_axis, y_axis);
            return std::make_tuple(result.X.Min, result.X.Max, result.Y.Min, result.Y.Max);
        },
        nb::arg("x_axis") = IMPLOT_AUTO,
        nb::arg("y_axis") = IMPLOT_AUTO
    );

    // IMPLOT_API void CancelPlotSelection();
    m.def(
        "CancelPlotSelection",
        []() {
            ImPlot::CancelPlotSelection();
        }
    );

    // IMPLOT_API void HideNextItem(bool hidden = true, ImPlotCond cond = ImPlotCond_Once);
    m.def(
        "HideNextItem",
        [](bool hidden, ImPlotCond cond) {
            ImPlot::HideNextItem(hidden, cond);
        },
        nb::arg("hidden") = true,
        nb::arg("cond") = static_cast<int>(ImPlotCond_Once)
    );

    // IMPLOT_API bool IsItemHidden(const char* label_id);
    m.def(
        "IsItemHidden",
        [](const char* label_id) {
            return ImPlot::IsItemHidden(label_id);
        },
        nb::arg("label_id")
    );

    // IMPLOT_API bool BeginAlignedPlots(const char* group_id, bool vertical = true);
    m.def(
        "BeginAlignedPlots",
        [](const char* group_id, bool vertical) {
            return ImPlot::BeginAlignedPlots(group_id, vertical);
        },
        nb::arg("group_id"),
        nb::arg("vertical") = true
    );

    // IMPLOT_API void EndAlignedPlots();
    m.def(
        "EndAlignedPlots",
        []() {
            ImPlot::EndAlignedPlots();
        }
    );

    //-----------------------------------------------------------------------------
    // [SECTION] Legend Utils
    //-----------------------------------------------------------------------------

    // IMPLOT_API bool BeginLegendPopup(const char* label_id, ImGuiMouseButton mouse_button=1);
    m.def(
        "BeginLegendPopup",
        [](const char* label_id, ImGuiMouseButton mouse_button) {
            return ImPlot::BeginLegendPopup(label_id, mouse_button);
        },
        nb::arg("label_id"),
        nb::arg("mouse_button") = 1
    );

    // IMPLOT_API void EndLegendPopup();
    m.def(
        "EndLegendPopup",
        []() {
            ImPlot::EndLegendPopup();
        }
    );

    // IMPLOT_API bool IsLegendEntryHovered(const char* label_id);
    m.def(
        "IsLegendEntryHovered",
        [](const char* label_id) {
            return ImPlot::IsLegendEntryHovered(label_id);
        },
        nb::arg("label_id")
    );

    //-----------------------------------------------------------------------------
    // [SECTION] Drag and Drop
    //-----------------------------------------------------------------------------

    // IMPLOT_API bool BeginDragDropTargetPlot();
    m.def(
        "BeginDragDropTargetPlot",
        []() {
            return ImPlot::BeginDragDropTargetPlot();
        }
    );

    // IMPLOT_API bool BeginDragDropTargetAxis(ImAxis axis);
    m.def(
        "BeginDragDropTargetAxis",
        [](ImAxis axis) {
            return ImPlot::BeginDragDropTargetAxis(axis);
        },
        nb::arg("axis")
    );

    // IMPLOT_API bool BeginDragDropTargetLegend();
    m.def(
        "BeginDragDropTargetLegend",
        []() {
            return ImPlot::BeginDragDropTargetLegend();
        }
    );

    // IMPLOT_API void EndDragDropTarget();
    m.def(
        "EndDragDropTarget",
        []() {
            ImPlot::EndDragDropTarget();
        }
    );

    // IMPLOT_API bool BeginDragDropSourcePlot(ImGuiDragDropFlags flags=0);
    m.def(
        "BeginDragDropSourcePlot",
        [](ImGuiDragDropFlags flags) {
            return ImPlot::BeginDragDropSourcePlot(flags);
        },
        nb::arg("flags") = 0
    );

    // IMPLOT_API bool BeginDragDropSourceAxis(ImAxis axis, ImGuiDragDropFlags flags=0);
    m.def(
        "BeginDragDropSourceAxis",
        [](ImAxis axis, ImGuiDragDropFlags flags) {
            return ImPlot::BeginDragDropSourceAxis(axis, flags);
        },
        nb::arg("axis"),
        nb::arg("flags") = 0
    );

    // IMPLOT_API bool BeginDragDropSourceItem(const char* label_id, ImGuiDragDropFlags flags=0);
    m.def(
        "BeginDragDropSourceItem",
        [](const char* label_id, ImGuiDragDropFlags flags) {
            return ImPlot::BeginDragDropSourceItem(label_id, flags);
        },
        nb::arg("label_id"),
        nb::arg("flags") = 0
    );

    // IMPLOT_API void EndDragDropSource();
    m.def(
        "EndDragDropSource",
        []() {
            ImPlot::EndDragDropSource();
        }
    );

    //-----------------------------------------------------------------------------
    // [SECTION] Styling
    //-----------------------------------------------------------------------------

    // IMPLOT_API ImPlotStyle& GetStyle();
    m.def(
        "GetStyle",
        []() -> ImPlotStyle& {
            return ImPlot::GetStyle();
        },
        nb::rv_policy::reference
    );

    // IMPLOT_API void StyleColorsAuto(ImPlotStyle* dst = nullptr);
    m.def(
        "StyleColorsAuto",
        [](ImPlotStyle* dst) {
            ImPlot::StyleColorsAuto(dst);
        },
        nb::arg("dst") = nullptr
    );

    // IMPLOT_API void StyleColorsClassic(ImPlotStyle* dst = nullptr);
    m.def(
        "StyleColorsClassic",
        [](ImPlotStyle* dst) {
            ImPlot::StyleColorsClassic(dst);
        },
        nb::arg("dst") = nullptr
    );

    // IMPLOT_API void StyleColorsDark(ImPlotStyle* dst = nullptr);
    m.def(
        "StyleColorsDark",
        [](ImPlotStyle* dst) {
            ImPlot::StyleColorsDark(dst);
        },
        nb::arg("dst") = nullptr
    );

    // IMPLOT_API void StyleColorsLight(ImPlotStyle* dst = nullptr);
    m.def(
        "StyleColorsLight",
        [](ImPlotStyle* dst) {
            ImPlot::StyleColorsLight(dst);
        },
        nb::arg("dst") = nullptr
    );

    // IMPLOT_API void PushStyleColor(ImPlotCol idx, ImU32 col);
    m.def(
        "PushStyleColor",
        [](ImPlotCol idx, ImU32 col) {
            ImPlot::PushStyleColor(idx, col);
        },
        nb::arg("idx"),
        nb::arg("col")
    );

    // IMPLOT_API void PushStyleColor(ImPlotCol idx, const ImVec4& col);
    m.def(
        "PushStyleColor",
        [](ImPlotCol idx, const Vec4T& col) {
            ImPlot::PushStyleColor(idx, to_vec4(col));
        },
        nb::arg("idx"),
        nb::arg("col")
    );

    // IMPLOT_API void PopStyleColor(int count = 1);
    m.def(
        "PopStyleColor",
        [](int count) {
            ImPlot::PopStyleColor(count);
        },
        nb::arg("count") = 1
    );

    // IMPLOT_API void PushStyleVar(ImPlotStyleVar idx, float val);
    m.def(
        "PushStyleVar",
        [](ImPlotStyleVar idx, float val) {
            ImPlot::PushStyleVar(idx, val);
        },
        nb::arg("idx"),
        nb::arg("val")
    );

    // IMPLOT_API void PushStyleVar(ImPlotStyleVar idx, int val);
    m.def(
        "PushStyleVar",
        [](ImPlotStyleVar idx, int val) {
            ImPlot::PushStyleVar(idx, val);
        },
        nb::arg("idx"),
        nb::arg("val")
    );

    // IMPLOT_API void PushStyleVar(ImPlotStyleVar idx, const ImVec2& val);
    m.def(
        "PushStyleVar",
        [](ImPlotStyleVar idx, const Vec2T& val) {
            ImPlot::PushStyleVar(idx, to_vec2(val));
        },
        nb::arg("idx"),
        nb::arg("val")
    );

    // IMPLOT_API void PopStyleVar(int count = 1);
    m.def(
        "PopStyleVar",
        [](int count) {
            ImPlot::PopStyleVar(count);
        },
        nb::arg("count") = 1
    );

    // IMPLOT_API ImVec4 GetLastItemColor();
    m.def(
        "GetLastItemColor",
        []() {
            return from_vec4(ImPlot::GetLastItemColor());
        }
    );

    // IMPLOT_API bool IsLastItemHidden();
    m.def(
        "IsLastItemHidden",
        []() {
            return ImPlot::IsLastItemHidden();
        }
    );

    // IMPLOT_API const char* GetStyleColorName(ImPlotCol idx);
    m.def(
        "GetStyleColorName",
        [](ImPlotCol idx) {
            return ImPlot::GetStyleColorName(idx);
        },
        nb::arg("idx")
    );

    // IMPLOT_API const char* GetMarkerName(ImPlotMarker idx);
    m.def(
        "GetMarkerName",
        [](ImPlotMarker idx) {
            return ImPlot::GetMarkerName(idx);
        },
        nb::arg("idx")
    );

    // IMPLOT_API ImPlotMarker NextMarker();
    m.def(
        "NextMarker",
        []() {
            return ImPlot::NextMarker();
        }
    );

    //-----------------------------------------------------------------------------
    // [SECTION] Colormaps
    //-----------------------------------------------------------------------------

    // IMPLOT_API ImPlotColormap AddColormap(const char* name, const ImVec4* cols, int size, bool qual=true);
    m.def(
        "AddColormap",
        [](const char* name, const std::vector<Vec4T>& cols, bool qual) {
            std::vector<ImVec4> imcols;
            imcols.reserve(cols.size());
            for(const auto& c : cols) {
                imcols.push_back(to_vec4(c));
            }
            return ImPlot::AddColormap(name, imcols.data(), imcols.size(), qual);
        },
        nb::arg("name"),
        nb::arg("cols"),
        nb::arg("qual") = true
    );

    // IMPLOT_API int GetColormapCount();
    m.def(
        "GetColormapCount",
        []() {
            return ImPlot::GetColormapCount();
        }
    );

    // IMPLOT_API const char* GetColormapName(ImPlotColormap cmap);
    m.def(
        "GetColormapName",
        [](ImPlotColormap cmap) {
            return ImPlot::GetColormapName(cmap);
        },
        nb::arg("cmap")
    );

    // IMPLOT_API ImPlotColormap GetColormapIndex(const char* name);
    m.def(
        "GetColormapIndex",
        [](const char* name) {
            return ImPlot::GetColormapIndex(name);
        },
        nb::arg("name")
    );

    // IMPLOT_API void PushColormap(ImPlotColormap cmap);
    m.def(
        "PushColormap",
        [](ImPlotColormap cmap) {
            ImPlot::PushColormap(cmap);
        },
        nb::arg("cmap")
    );

    // IMPLOT_API void PushColormap(const char* name);
    m.def(
        "PushColormap",
        [](const char* name) {
            ImPlot::PushColormap(name);
        },
        nb::arg("name")
    );

    // IMPLOT_API void PopColormap(int count = 1);
    m.def(
        "PopColormap",
        [](int count) {
            ImPlot::PopColormap(count);
        },
        nb::arg("count") = 1
    );

    // IMPLOT_API ImVec4 NextColormapColor();
    m.def(
        "NextColormapColor",
        []() {
            return from_vec4(ImPlot::NextColormapColor());
        }
    );

    // IMPLOT_API int GetColormapSize(ImPlotColormap cmap = IMPLOT_AUTO);
    m.def(
        "GetColormapSize",
        [](ImPlotColormap cmap) {
            return ImPlot::GetColormapSize(cmap);
        },
        nb::arg("cmap") = IMPLOT_AUTO
    );

    // IMPLOT_API ImVec4 GetColormapColor(int idx, ImPlotColormap cmap = IMPLOT_AUTO);
    m.def(
        "GetColormapColor",
        [](int idx, ImPlotColormap cmap) {
            return from_vec4(ImPlot::GetColormapColor(idx, cmap));
        },
        nb::arg("idx"),
        nb::arg("cmap") = IMPLOT_AUTO
    );

    // IMPLOT_API ImVec4 SampleColormap(float t, ImPlotColormap cmap = IMPLOT_AUTO);
    m.def(
        "SampleColormap",
        [](float t, ImPlotColormap cmap) {
            return from_vec4(ImPlot::SampleColormap(t, cmap));
        },
        nb::arg("t"),
        nb::arg("cmap") = IMPLOT_AUTO
    );

    // IMPLOT_API void ColormapScale(const char* label, double scale_min, double scale_max, const ImVec2& size = ImVec2(0,0), const char* format = "%g", ImPlotColormapScaleFlags flags = 0, ImPlotColormap cmap = IMPLOT_AUTO);
    m.def(
        "ColormapScale",
        [](const char* label, double scale_min, double scale_max, const Vec2T& size, const char* format, ImPlotColormapScaleFlags flags, ImPlotColormap cmap) {
            ImPlot::ColormapScale(label, scale_min, scale_max, to_vec2(size), format, flags, cmap);
        },
        nb::arg("label"),
        nb::arg("scale_min"),
        nb::arg("scale_max"),
        nb::arg("size") = Vec2T(0.f, 0.f),
        nb::arg("format") = "%g",
        nb::arg("flags") = 0,
        nb::arg("cmap") = IMPLOT_AUTO
    );

    // IMPLOT_API bool ColormapSlider(const char* label, float* t, ImVec4* out = nullptr, const char* format = "", ImPlotColormap cmap = IMPLOT_AUTO);
    m.def(
        "ColormapSlider",
        [](const char* label, float t, const char* format, ImPlotColormap cmap) {
            ImVec4 out;
            bool result = ImPlot::ColormapSlider(label, &t, &out, format, cmap);
            return std::make_tuple(result, t, from_vec4(out));
        },
        nb::arg("label"),
        nb::arg("t"),
        nb::arg("format") = "",
        nb::arg("cmap") = IMPLOT_AUTO
    );

    // IMPLOT_API bool ColormapButton(const char* label, const ImVec2& size = ImVec2(0,0), ImPlotColormap cmap = IMPLOT_AUTO);
    m.def(
        "ColormapButton",
        [](const char* label, const Vec2T& size, ImPlotColormap cmap) {
            return ImPlot::ColormapButton(label, to_vec2(size), cmap);
        },
        nb::arg("label"),
        nb::arg("size") = Vec2T(0.f, 0.f),
        nb::arg("cmap") = IMPLOT_AUTO
    );

    // IMPLOT_API void BustColorCache(const char* plot_title_id = nullptr);
    m.def(
        "BustColorCache",
        [](const char* plot_title_id) {
            ImPlot::BustColorCache(plot_title_id);
        },
        nb::arg("plot_title_id") = nullptr
    );

    //-----------------------------------------------------------------------------
    // [SECTION] Input Mapping
    //-----------------------------------------------------------------------------

    // IMPLOT_API ImPlotInputMap& GetInputMap();
    m.def(
        "GetInputMap",
        []() -> ImPlotInputMap& {
            return ImPlot::GetInputMap();
        },
        nb::rv_policy::reference
    );

    // IMPLOT_API void MapInputDefault(ImPlotInputMap* dst = nullptr);
    m.def(
        "MapInputDefault",
        [](ImPlotInputMap* dst) {
            ImPlot::MapInputDefault(dst);
        },
        nb::arg("dst") = nullptr
    );

    // IMPLOT_API void MapInputReverse(ImPlotInputMap* dst = nullptr);
    m.def(
        "MapInputReverse",
        [](ImPlotInputMap* dst) {
            ImPlot::MapInputReverse(dst);
        },
        nb::arg("dst") = nullptr
    );

    //-----------------------------------------------------------------------------
    // [SECTION] Miscellaneous
    //-----------------------------------------------------------------------------

    // IMPLOT_API void ItemIcon(const ImVec4& col);
    m.def(
        "ItemIcon",
        [](const Vec4T& col) {
            ImPlot::ItemIcon(to_vec4(col));
        },
        nb::arg("col")
    );

    // IMPLOT_API void ItemIcon(ImU32 col);
    m.def(
        "ItemIcon",
        [](ImU32 col) {
            ImPlot::ItemIcon(col);
        },
        nb::arg("col")
    );

    // IMPLOT_API void ColormapIcon(ImPlotColormap cmap);
    m.def(
        "ColormapIcon",
        [](ImPlotColormap cmap) {
            ImPlot::ColormapIcon(cmap);
        },
        nb::arg("cmap")
    );

    // IMPLOT_API ImDrawList* GetPlotDrawList();
    m.def(
        "GetPlotDrawList",
        []() -> ImDrawList* {
            return ImPlot::GetPlotDrawList();
        },
        nb::rv_policy::reference
    );

    // IMPLOT_API void PushPlotClipRect(float expand=0);
    m.def(
        "PushPlotClipRect",
        [](float expand) {
            ImPlot::PushPlotClipRect(expand);
        },
        nb::arg("expand") = 0.f
    );

    // IMPLOT_API void PopPlotClipRect();
    m.def(
        "PopPlotClipRect",
        []() {
            ImPlot::PopPlotClipRect();
        }
    );

    // IMPLOT_API bool ShowStyleSelector(const char* label);
    m.def(
        "ShowStyleSelector",
        [](const char* label) {
            return ImPlot::ShowStyleSelector(label);
        },
        nb::arg("label")
    );

    // IMPLOT_API bool ShowColormapSelector(const char* label);
    m.def(
        "ShowColormapSelector",
        [](const char* label) {
            return ImPlot::ShowColormapSelector(label);
        },
        nb::arg("label")
    );

    // IMPLOT_API bool ShowInputMapSelector(const char* label);
    m.def(
        "ShowInputMapSelector",
        [](const char* label) {
            return ImPlot::ShowInputMapSelector(label);
        },
        nb::arg("label")
    );

    // IMPLOT_API void ShowStyleEditor(ImPlotStyle* ref = nullptr);
    m.def(
        "ShowStyleEditor",
        [](ImPlotStyle* ref) {
            ImPlot::ShowStyleEditor(ref);
        },
        nb::arg("ref") = nullptr
    );

    // IMPLOT_API void ShowUserGuide();
    m.def(
        "ShowUserGuide",
        []() {
            ImPlot::ShowUserGuide();
        }
    );

    // IMPLOT_API void ShowMetricsWindow(bool* p_popen = nullptr);
    m.def(
        "ShowMetricsWindow",
        [](bool p_open) {
            ImPlot::ShowMetricsWindow(&p_open);
            return p_open;
        },
        nb::arg("p_open") = true
    );

    // IMPLOT_API void ShowDemoWindow(bool* p_open = nullptr);
    // (commented out because we don't currently compile the demo source file)
    // m.def(
    //     "ShowDemoWindow",
    //     [](bool p_open) {
    //         ImPlot::ShowDemoWindow(&p_open);
    //         return p_open;
    //     },
    //     nb::arg("p_open") = true
    // );

}

// clang-format on
