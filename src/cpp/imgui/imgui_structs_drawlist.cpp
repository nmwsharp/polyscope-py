// ImDrawList struct bindings

#include "imgui_utils.h"
#include <nanobind/stl/vector.h>

// clang-format off

void bind_imgui_drawlist(nb::module_& m) {

    nb::class_<ImDrawList>(m, "ImDrawList")

        // Clip Rect
        .def(
            "PushClipRect",
            [](ImDrawList& self, const Vec2T& clip_rect_min, const Vec2T& clip_rect_max, bool intersect_with_current_clip_rect) {
                self.PushClipRect(to_vec2(clip_rect_min), to_vec2(clip_rect_max), intersect_with_current_clip_rect);
            },
            nb::arg("clip_rect_min"),
            nb::arg("clip_rect_max"),
            nb::arg("intersect_with_current_clip_rect") = false
        )
        .def("PushClipRectFullScreen", &ImDrawList::PushClipRectFullScreen)
        .def("PopClipRect", &ImDrawList::PopClipRect)
        .def("GetClipRectMin", [](ImDrawList& self) { return from_vec2(self.GetClipRectMin()); })
        .def("GetClipRectMax", [](ImDrawList& self) { return from_vec2(self.GetClipRectMax()); })
        .def("PushDrawFlag", &ImDrawList::PushDrawFlag, nb::arg("flags"), nb::arg("enabled"))
        .def("PopDrawFlag", &ImDrawList::PopDrawFlag)

        // Primitives - Lines and Shapes
        .def(
            "AddLine",
            [](ImDrawList& draw_list, const Vec2T& p1, const Vec2T& p2, ImU32 col, float thickness, ImDrawFlags flags) {
                draw_list.AddLine(to_vec2(p1), to_vec2(p2), col, thickness, flags);
            },
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("col"),
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddLineH",
            [](ImDrawList& self, float min_x, float max_x, float y, ImU32 col, float thickness, ImDrawFlags flags) {
                self.AddLineH(min_x, max_x, y, col, thickness, flags);
            },
            nb::arg("min_x"),
            nb::arg("max_x"),
            nb::arg("y"),
            nb::arg("col"),
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddLineV",
            [](ImDrawList& self, float x, float min_y, float max_y, ImU32 col, float thickness, ImDrawFlags flags) {
                self.AddLineV(x, min_y, max_y, col, thickness, flags);
            },
            nb::arg("x"),
            nb::arg("min_y"),
            nb::arg("max_y"),
            nb::arg("col"),
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddRect",
            [](ImDrawList& self, const Vec2T& p_min, const Vec2T& p_max, ImU32 col, float rounding, float thickness, ImDrawFlags flags) {
                self.AddRect(to_vec2(p_min), to_vec2(p_max), col, rounding, thickness, flags);
            },
            nb::arg("p_min"),
            nb::arg("p_max"),
            nb::arg("col"),
            nb::arg("rounding") = 0.0f,
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddRectFilled",
            [](ImDrawList& self, const Vec2T& p_min, const Vec2T& p_max, ImU32 col, float rounding, ImDrawFlags flags) {
                self.AddRectFilled(to_vec2(p_min), to_vec2(p_max), col, rounding, flags);
            },
            nb::arg("p_min"),
            nb::arg("p_max"),
            nb::arg("col"),
            nb::arg("rounding") = 0.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddRectFilledMultiColor",
            [](ImDrawList& self, const Vec2T& p_min, const Vec2T& p_max, ImU32 col_upr_left, ImU32 col_upr_right, ImU32 col_bot_right, ImU32 col_bot_left) {
                self.AddRectFilledMultiColor(to_vec2(p_min), to_vec2(p_max), col_upr_left, col_upr_right, col_bot_right, col_bot_left);
            },
            nb::arg("p_min"),
            nb::arg("p_max"),
            nb::arg("col_upr_left"),
            nb::arg("col_upr_right"),
            nb::arg("col_bot_right"),
            nb::arg("col_bot_left")
        )
        .def(
            "AddQuad",
            [](ImDrawList& self, const Vec2T& p1, const Vec2T& p2, const Vec2T& p3, const Vec2T& p4, ImU32 col, float thickness, ImDrawFlags flags) {
                self.AddQuad(to_vec2(p1), to_vec2(p2), to_vec2(p3), to_vec2(p4), col, thickness, flags);
            },
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("p4"),
            nb::arg("col"),
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddQuadFilled",
            [](ImDrawList& self, const Vec2T& p1, const Vec2T& p2, const Vec2T& p3, const Vec2T& p4, ImU32 col) {
                self.AddQuadFilled(to_vec2(p1), to_vec2(p2), to_vec2(p3), to_vec2(p4), col);
            },
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("p4"),
            nb::arg("col")
        )
        .def(
            "AddTriangle",
            [](ImDrawList& self, const Vec2T& p1, const Vec2T& p2, const Vec2T& p3, ImU32 col, float thickness, ImDrawFlags flags) {
                self.AddTriangle(to_vec2(p1), to_vec2(p2), to_vec2(p3), col, thickness, flags);
            },
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("col"),
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddTriangleFilled",
            [](ImDrawList& self, const Vec2T& p1, const Vec2T& p2, const Vec2T& p3, ImU32 col) {
                self.AddTriangleFilled(to_vec2(p1), to_vec2(p2), to_vec2(p3), col);
            },
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("col")
        )
        .def(
            "AddCircle",
            [](ImDrawList& self, const Vec2T& center, const float radius, ImU32 col, int num_segments, float thickness, ImDrawFlags flags) {
                self.AddCircle(to_vec2(center), radius, col, num_segments, thickness, flags);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("col"),
            nb::arg("num_segments") = 0,
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddCircleFilled",
            [](ImDrawList& self, const Vec2T& center, const float radius, ImU32 col, int num_segments) {
                self.AddCircleFilled(to_vec2(center), radius, col, num_segments);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("col"),
            nb::arg("num_segments") = 0
        )
        .def(
            "AddNgon",
            [](ImDrawList& self, const Vec2T& center, const float radius, ImU32 col, int num_segments, float thickness, ImDrawFlags flags) {
                self.AddNgon(to_vec2(center), radius, col, num_segments, thickness, flags);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("col"),
            nb::arg("num_segments"),
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddNgonFilled",
            [](ImDrawList& self, const Vec2T& center, const float radius, ImU32 col, int num_segments) {
                self.AddNgonFilled(to_vec2(center), radius, col, num_segments);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("col"),
            nb::arg("num_segments")
        )
        .def(
            "AddEllipse",
            [](ImDrawList& self, const Vec2T& center, const Vec2T& radius, ImU32 col, float rot, int num_segments, float thickness, ImDrawFlags flags) {
                self.AddEllipse(to_vec2(center), to_vec2(radius), col, rot, num_segments, thickness, flags);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("col"),
            nb::arg("rot") = 0.0f,
            nb::arg("num_segments") = 0,
            nb::arg("thickness") = 1.0f,
            nb::arg("flags") = 0
        )
        .def(
            "AddEllipseFilled",
            [](ImDrawList& self, const Vec2T& center, const Vec2T& radius, ImU32 col, float rot, int num_segments) {
                self.AddEllipseFilled(to_vec2(center), to_vec2(radius), col, rot, num_segments);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("col"),
            nb::arg("rot") = 0.0f,
            nb::arg("num_segments") = 0
        )

        // Text
        .def(
            "AddText",
            [](ImDrawList& self, const Vec2T& pos, ImU32 col, std::string text) {
                self.AddText(to_vec2(pos), col, text.c_str());
            },
            nb::arg("pos"),
            nb::arg("col"),
            nb::arg("text")
        )

        .def(
            "AddText",
            [](ImDrawList& self, ImFont* font, float font_size, const Vec2T& pos, ImU32 col, std::string text, float wrap_width) {
                self.AddText(font, font_size, to_vec2(pos), col, text.c_str(), nullptr, wrap_width);
            },
            nb::arg("font"),
            nb::arg("font_size"),
            nb::arg("pos"),
            nb::arg("col"),
            nb::arg("text_begin"),
            nb::arg("wrap_width") = 0.0f
        )

        // Bezier curves
        .def(
            "AddBezierCubic",
            [](ImDrawList& self, const Vec2T& p1, const Vec2T& p2, const Vec2T& p3, const Vec2T& p4, ImU32 col, float thickness, int num_segments, ImDrawFlags flags) {
                self.AddBezierCubic(to_vec2(p1), to_vec2(p2), to_vec2(p3), to_vec2(p4), col, thickness, num_segments, flags);
            },
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("p4"),
            nb::arg("col"),
            nb::arg("thickness"),
            nb::arg("num_segments") = 0,
            nb::arg("flags") = 0
        )
        .def(
            "AddBezierQuadratic",
            [](ImDrawList& self, const Vec2T& p1, const Vec2T& p2, const Vec2T& p3, ImU32 col, float thickness, int num_segments, ImDrawFlags flags) {
                self.AddBezierQuadratic(to_vec2(p1), to_vec2(p2), to_vec2(p3), col, thickness, num_segments, flags);
            },
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("col"),
            nb::arg("thickness"),
            nb::arg("num_segments") = 0,
            nb::arg("flags") = 0
        )

        // General Polygon
        .def(
            "AddPolyline",
            [](ImDrawList& self, const Eigen::MatrixXf& points, ImU32 col, float thickness, ImDrawFlags flags) {
                if(points.cols() != 2) throw std::runtime_error("Points array must have shape (N, 2)");
                std::vector<ImVec2> points_vec2(points.rows());
                for (Eigen::Index i = 0; i < points.rows(); i++) {
                    points_vec2[i] = {points(i, 0), points(i, 1)};
                }
                self.AddPolyline(points_vec2.data(), static_cast<int>(points.rows()), col, thickness, flags);
            },
            nb::arg("points"),
            nb::arg("col"),
            nb::arg("thickness"),
            nb::arg("flags") = 0
        )
        .def(
            "AddConvexPolyFilled",
            [](ImDrawList& self, const Eigen::MatrixXf& points, ImU32 col, ImDrawFlags flags) {
                if(points.cols() != 2) throw std::runtime_error("Points array must have shape (N, 2)");
                std::vector<ImVec2> points_vec2(points.rows());
                for (Eigen::Index i = 0; i < points.rows(); i++) {
                    points_vec2[i] = {points(i, 0), points(i, 1)};
                }
                self.AddConvexPolyFilled(points_vec2.data(), static_cast<int>(points.rows()), col, flags);
            },
            nb::arg("points"),
            nb::arg("col"),
            nb::arg("flags") = 0
        )
        .def(
            "AddConcavePolyFilled",
            [](ImDrawList& self, const Eigen::MatrixXf& points, ImU32 col) {
                if(points.cols() != 2) throw std::runtime_error("Points array must have shape (N, 2)");
                std::vector<ImVec2> points_vec2(points.rows());
                for (Eigen::Index i = 0; i < points.rows(); i++) {
                    points_vec2[i] = {points(i, 0), points(i, 1)};
                }
                self.AddConcavePolyFilled(points_vec2.data(), static_cast<int>(points.rows()), col);
            },
            nb::arg("points"),
            nb::arg("col")
        )

        // Image primitives
        // IMGUI_API void  AddImage(ImTextureRef tex_ref, const ImVec2& p_min, const ImVec2& p_max, const ImVec2& uv_min = ImVec2(0, 0), const ImVec2& uv_max = ImVec2(1, 1), ImU32 col = IM_COL32_WHITE);
        .def(
            "AddImage",
            [](ImDrawList& self, ImTextureRef tex_ref, const Vec2T& p_min, const Vec2T& p_max, const Vec2T& uv_min, const Vec2T& uv_max, ImU32 col) {
                self.AddImage(tex_ref, to_vec2(p_min), to_vec2(p_max), to_vec2(uv_min), to_vec2(uv_max), col);
            },
            nb::arg("user_texture_ref"),
            nb::arg("p_min"),
            nb::arg("p_max"),
            nb::arg("uv_min") = Vec2T{0.0f, 0.0f},
            nb::arg("uv_max") = Vec2T{1.0f, 1.0f},
            nb::arg("col") = IM_COL32_WHITE
        )
        // IMGUI_API void  AddImageQuad(ImTextureRef tex_ref, const ImVec2& p1, const ImVec2& p2, const ImVec2& p3, const ImVec2& p4, const ImVec2& uv1 = ImVec2(0, 0), const ImVec2& uv2 = ImVec2(1, 0), const ImVec2& uv3 = ImVec2(1, 1), const ImVec2& uv4 = ImVec2(0, 1), ImU32 col = IM_COL32_WHITE);
        .def(
            "AddImageQuad",
            [](ImDrawList& self, ImTextureRef tex_ref, const Vec2T& p1, const Vec2T& p2, const Vec2T& p3, const Vec2T& p4, const Vec2T& uv1, const Vec2T& uv2, const Vec2T& uv3, const Vec2T& uv4, ImU32 col) {
                self.AddImageQuad(tex_ref, to_vec2(p1), to_vec2(p2), to_vec2(p3), to_vec2(p4), to_vec2(uv1), to_vec2(uv2), to_vec2(uv3), to_vec2(uv4), col);
            },
            nb::arg("user_texture_ref"),
            nb::arg("p1"),
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("p4"),
            nb::arg("uv1") = Vec2T{0.0f, 0.0f},
            nb::arg("uv2") = Vec2T{1.0f, 0.0f},
            nb::arg("uv3") = Vec2T{1.0f, 1.0f},
            nb::arg("uv4") = Vec2T{0.0f, 1.0f},
            nb::arg("col") = IM_COL32_WHITE
        )
        // IMGUI_API void  AddImageRounded(ImTextureRef tex_ref, const ImVec2& p_min, const ImVec2& p_max, const ImVec2& uv_min, const ImVec2& uv_max, ImU32 col, float rounding, ImDrawFlags flags = 0);
        .def(
            "AddImageRounded",
            [](ImDrawList& self, ImTextureRef tex_ref, const Vec2T& p_min, const Vec2T& p_max, const Vec2T& uv_min, const Vec2T& uv_max, ImU32 col, float rounding, ImDrawFlags flags) {
                self.AddImageRounded(tex_ref, to_vec2(p_min), to_vec2(p_max), to_vec2(uv_min), to_vec2(uv_max), col, rounding, flags);
            },
            nb::arg("user_texture_ref"),
            nb::arg("p_min"),
            nb::arg("p_max"),
            nb::arg("uv_min"),
            nb::arg("uv_max"),
            nb::arg("col"),
            nb::arg("rounding"),
            nb::arg("flags") = 0
        )

        // Stateful path API
        .def("PathClear", [](ImDrawList& self) { self.PathClear(); })
        .def("PathLineTo", [](ImDrawList& self, const Vec2T& pos) { self.PathLineTo(to_vec2(pos)); }, nb::arg("pos"))
        .def("PathLineToMergeDuplicate", [](ImDrawList& self, const Vec2T& pos) { self.PathLineToMergeDuplicate(to_vec2(pos)); }, nb::arg("pos"))
        .def("PathFillConvex", [](ImDrawList& self, ImU32 col, ImDrawFlags flags) { self.PathFillConvex(col, flags); }, nb::arg("col"), nb::arg("flags") = 0)
        .def("PathFillConcave", [](ImDrawList& self, ImU32 col) { self.PathFillConcave(col); }, nb::arg("col"))
        .def("PathStroke", [](ImDrawList& self, ImU32 col, float thickness, ImDrawFlags flags) { self.PathStroke(col, thickness, flags); },
            nb::arg("col"), nb::arg("thickness") = 1.0f, nb::arg("flags") = 0)
        .def(
            "PathArcTo",
            [](ImDrawList& self, const Vec2T& center, float radius, float a_min, float a_max, int num_segments) {
                self.PathArcTo(to_vec2(center), radius, a_min, a_max, num_segments);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("a_min"),
            nb::arg("a_max"),
            nb::arg("num_segments") = 0
        )
        .def(
            "PathArcToFast",
            [](ImDrawList& self, const Vec2T& center, float radius, int a_min_of_12, int a_max_of_12) {
                self.PathArcToFast(to_vec2(center), radius, a_min_of_12, a_max_of_12);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("a_min_of_12"),
            nb::arg("a_max_of_12")
        )
        .def(
            "PathEllipticalArcTo",
            [](ImDrawList& self, const Vec2T& center, const Vec2T& radius, float rot, float a_min, float a_max, int num_segments) {
                self.PathEllipticalArcTo(to_vec2(center), to_vec2(radius), rot, a_min, a_max, num_segments);
            },
            nb::arg("center"),
            nb::arg("radius"),
            nb::arg("rot"),
            nb::arg("a_min"),
            nb::arg("a_max"),
            nb::arg("num_segments") = 0
        )
        .def(
            "PathBezierCubicCurveTo",
            [](ImDrawList& self, const Vec2T& p2, const Vec2T& p3, const Vec2T& p4, int num_segments) {
                self.PathBezierCubicCurveTo(to_vec2(p2), to_vec2(p3), to_vec2(p4), num_segments);
            },
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("p4"),
            nb::arg("num_segments") = 0
        )
        .def(
            "PathBezierQuadraticCurveTo",
            [](ImDrawList& self, const Vec2T& p2, const Vec2T& p3, int num_segments) {
                self.PathBezierQuadraticCurveTo(to_vec2(p2), to_vec2(p3), num_segments);
            },
            nb::arg("p2"),
            nb::arg("p3"),
            nb::arg("num_segments") = 0
        )
        .def(
            "PathRect",
            [](ImDrawList& self, const Vec2T& rect_min, const Vec2T& rect_max, float rounding, ImDrawFlags flags) {
                self.PathRect(to_vec2(rect_min), to_vec2(rect_max), rounding, flags);
            },
            nb::arg("rect_min"),
            nb::arg("rect_max"),
            nb::arg("rounding") = 0.0f,
            nb::arg("flags") = 0
        )

        // Advanced: Channels
        // Note: Prefer using your own persistent instance of ImDrawListSplitter
        .def("ChannelsSplit", [](ImDrawList& self, int count) { self.ChannelsSplit(count); }, nb::arg("count"))
        .def("ChannelsMerge", [](ImDrawList& self) { self.ChannelsMerge(); })
        .def("ChannelsSetCurrent", [](ImDrawList& self, int n) { self.ChannelsSetCurrent(n); }, nb::arg("n"))

        // Advanced: Miscellaneous
        .def("AddDrawCmd", &ImDrawList::AddDrawCmd)
        .def("CloneOutput", &ImDrawList::CloneOutput, nb::rv_policy::reference)

        // Note: The following are not bound as they are low-level or internal:
        // - PushTextureID/PopTextureID (low-level texture state management)
        // - AddCallback (requires C function pointers)
        // - PrimReserve/PrimUnreserve/PrimRect/PrimRectUV/PrimQuadUV (low-level primitive allocation)
        // - PrimWriteVtx/PrimWriteIdx/PrimVtx (low-level vertex writing)
        // - All _Internal functions (prefixed with _)
    ;
}
