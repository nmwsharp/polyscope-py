import polyscope_bindings as psb

from polyscope.core import glm2, glm4_rgba
from polyscope.enums import to_enum

from numpy.typing import ArrayLike

## Annotations
# Things drawn on top of the viewport, such as text labels. Unlike the ImGui UI, annotations are purely visual, and they
# are always drawn, including in screenshots (with or without the UI).


class TextLabel:
    # This class wraps a _reference_ to the underlying object, whose lifetime is managed by Polyscope

    # End users should not call this constructor, use add_text_label() instead
    def __init__(self, instance: psb.TextLabel):
        self.bound_instance = instance

    def get_name(self) -> str:
        return self.bound_instance.name

    def set_text(self, text: str) -> "TextLabel":
        self.bound_instance.set_text(text)
        return self

    def get_text(self) -> str:
        return self.bound_instance.get_text()

    def set_position(self, position: ArrayLike, space="screen") -> "TextLabel":
        self.bound_instance.set_position(glm2(position), to_enum(psb.AnnotationSpace, space))
        return self

    def get_position(self):
        return self.bound_instance.get_position()

    def set_viewport_index(self, viewport_ind: int) -> "TextLabel":
        # which viewport the position is relative to, when using space="viewport"
        self.bound_instance.set_viewport_index(viewport_ind)
        return self

    def get_viewport_index(self) -> int:
        return self.bound_instance.get_viewport_index()

    def set_anchor(self, anchor: ArrayLike) -> "TextLabel":
        self.bound_instance.set_anchor(glm2(anchor))
        return self

    def get_anchor(self):
        return self.bound_instance.get_anchor()

    def set_color(self, color: ArrayLike) -> "TextLabel":
        self.bound_instance.set_color(glm4_rgba(color))
        return self

    def get_color(self):
        return self.bound_instance.get_color()

    def set_size(self, size: float) -> "TextLabel":
        self.bound_instance.set_size(size)
        return self

    def get_size(self) -> float:
        return self.bound_instance.get_size()

    def set_background_color(self, color: ArrayLike) -> "TextLabel":
        self.bound_instance.set_background_color(glm4_rgba(color))
        return self

    def get_background_color(self):
        return self.bound_instance.get_background_color()

    def set_enabled(self, enabled: bool = True) -> "TextLabel":
        self.bound_instance.set_enabled(enabled)
        return self

    def is_enabled(self) -> bool:
        return self.bound_instance.is_enabled()

    def remove(self) -> None:
        self.bound_instance.remove()


def add_text_label(
    text: str,
    position: ArrayLike,
    space="screen",
    anchor: ArrayLike | None = None,
    color: ArrayLike | None = None,
    size: float | None = None,
    background_color: ArrayLike | None = None,
    viewport_index: int | None = None,
    name: str | None = None,
) -> TextLabel:
    """Add a text label on top of the viewport.

    With space="screen", position is in normalized window coordinates: (0,0) is the top-left, (1,1) the bottom-right.
    With space="viewport", it is the same but relative to the viewport viewport_index (default 0), so it follows the
    viewport if it is rearranged.
    anchor says which part of the text sits at the position: (0,0) top-left of the text (default), (.5,.5) centered.

    The label is registered under a name, which is generated if not given. Pass a name to look the label up later with
    get_text_label(); it must be unique among text labels. To remove the label, call its remove() or remove_text_label().
    """
    space = to_enum(psb.AnnotationSpace, space)
    if name is None:
        label = TextLabel(psb.add_text_label(text, glm2(position), space))
    else:
        label = TextLabel(psb.add_text_label(name, text, glm2(position), space))
    if viewport_index is not None:
        label.set_viewport_index(viewport_index)
    if anchor is not None:
        label.set_anchor(anchor)
    if color is not None:
        label.set_color(color)
    if size is not None:
        label.set_size(size)
    if background_color is not None:
        label.set_background_color(background_color)
    return label


def add_viewport_labels(
    texts: list[str],
    location="top",
    size: float = 1.3,
    color: ArrayLike = (0.0, 0.0, 0.0, 1.0),
    background_color: ArrayLike = (1.0, 1.0, 1.0, 0.7),
) -> list[TextLabel]:
    """Add a title label to every viewport, at the top-center (location="top") or bottom-center ("bottom") of each.

    There must be exactly one text per viewport. The labels are named "__viewport label <i>", and any existing ones are
    replaced, so calling this again is how to change the titles. They are positioned relative to their viewports, so they
    follow the viewports if rearranged. The returned labels can be restyled further like any other.
    """
    labels = psb.add_viewport_labels(
        list(texts), to_enum(psb.ScreenLocation, location), size, glm4_rgba(color), glm4_rgba(background_color)
    )
    return [TextLabel(label) for label in labels]


def get_text_label(name: str) -> TextLabel:
    return TextLabel(psb.get_text_label(name))


def has_text_label(name: str) -> bool:
    return psb.has_text_label(name)


def remove_text_label(name: str, error_if_absent: bool = False) -> None:
    psb.remove_text_label(name, error_if_absent)


def remove_all_annotations() -> None:
    psb.remove_all_annotations()
