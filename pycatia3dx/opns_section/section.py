"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from pycatia3dx.measure.measures import Measures
from pycatia3dx.mmr_automation_interfaces.part import Part
from pycatia3dx.system.any_object import AnyObject
from pycatia3dx.system.collection import Collection

if TYPE_CHECKING:
    from pycatia3dx.interfaces.editor import Editor


class Section(AnyObject):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    Section

                Interface representing a section.
                Set or get the position of section plane, set or get the clipping mode and
                export it as 3DShape & PLMDrawing.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    @property
    def behavior(self) -> int:
        """Returns or sets the general behavior of the section (``CatSectionBehavior``)."""
        return self.com_object.Behavior

    @behavior.setter
    def behavior(self, value: int) -> None:
        self.com_object.Behavior = value

    @property
    def height(self) -> float:
        """Returns or sets the height of the section (must be > 0)."""
        return self.com_object.Height

    @height.setter
    def height(self, value: float) -> None:
        self.com_object.Height = value

    @property
    def markers(self) -> Collection:
        """Returns the Markers collection of the section."""
        return Collection(self.com_object.Markers)

    @property
    def measures(self) -> Measures:
        """Returns the Measures collection of the section."""
        return Measures(self.com_object.Measures)

    @property
    def scene_render(self) -> int:
        """Returns or sets the scene render mode (1 for clipping, 0 otherwise)."""
        return self.com_object.SceneRender

    @scene_render.setter
    def scene_render(self, value: int) -> None:
        self.com_object.SceneRender = value

    @property
    def thickness(self) -> float:
        """Returns or sets the thickness of the section for slice/box types (must be > 0)."""
        return self.com_object.Thickness

    @thickness.setter
    def thickness(self, value: float) -> None:
        self.com_object.Thickness = value

    @property
    def type(self) -> int:
        """Returns or sets the type of the section (``CatSectionType``)."""
        return self.com_object.Type

    @type.setter
    def type(self, value: int) -> None:
        self.com_object.Type = value

    @property
    def width(self) -> float:
        """Returns or sets the width of the section (must be > 0)."""
        return self.com_object.Width

    @width.setter
    def width(self, value: float) -> None:
        self.com_object.Width = value

    def export(self, io_part: Part | Any) -> None:
        """
        Exports the section curves in a 3DShape representation.

        :param Part | Any io_part: Target Part wrapper or raw COM object.
        :return: None
        """
        return self.com_object.Export(getattr(io_part, "com_object", io_part))

    def export_as_drawing(self, io_my_editor: Editor | Any) -> None:
        """
        Exports the section curves into a new 2D Drawing representation.

        :param Editor | Any io_my_editor: Drawing Editor wrapper or raw COM object.
        :return: None
        """
        return self.com_object.ExportAsDrawing(getattr(io_my_editor, "com_object", io_my_editor))

    def export_to(self, i_format: str, i_save_path: str) -> None:
        r"""
        Exports the section into ``"dxf"`` or ``"dwg"`` format (path without extension).

        Example::

            my_section.export_to("dxf", r"c:\ExportDxf")

        :param str i_format: ``"dxf"`` or ``"dwg"``.
        :param str i_save_path: Output path without extension.
        :return: None
        """
        return self.com_object.ExportTo(i_format, i_save_path)

    def export_to_existing(self, io_part: Part | Any) -> None:
        """
        Exports the section result into an existing editable Product/Part.

        :param Part | Any io_part: Target Part wrapper or raw COM object.
        :return: None
        """
        return self.com_object.ExportToExisting(getattr(io_part, "com_object", io_part))

    def get_position(self) -> tuple[float, ...] | None:
        """
        Gets the current 12-component position matrix of the section in absolute space.

        Tries direct COM invocation first and falls back to VBScript
        ``call_array_out_method(self, "GetPosition", 12)``.

        :return: 12-float tuple ``(Xx, Xy, Xz, Yx, Yy, Yz, Zx, Zy, Zz, ox, oy, oz)`` or ``None``.
        """
        try:
            direct = self.com_object.GetPosition()
            if isinstance(direct, (tuple, list)):
                return tuple(float(v) for v in direct)
        except Exception:
            pass
        from pycatia3dx.measure._com_arrays import call_array_out_method

        result = call_array_out_method(self, "GetPosition", 12)
        if result is None:
            return None
        return tuple(float(v) for v in result)

    def is_empty(self) -> int:
        """
        Indicates whether the section is empty (0 if empty, 1 if it has segments).

        :return: int
        """
        return self.com_object.IsEmpty()

    def set_position(self, i_components: Sequence[float]) -> None:
        """
        Sets the 12-component position matrix of the section in absolute space.

        Validates that ``i_components`` contains exactly 12 numeric items, tries
        direct COM invocation first, and falls back to VBScript
        ``call_array_in_method(self, "SetPosition", vals, cast_float=True)``.

        :param Sequence[float] i_components: 12 floats ``(Xx, Xy, Xz, Yx, Yy, Yz, Zx, Zy, Zz, ox, oy, oz)``.
        :raises ValueError: If ``i_components`` does not contain exactly 12 numeric values.
        :return: None
        """
        try:
            vals = tuple(float(v) for v in i_components)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"i_components must contain 12 numeric values: {exc}") from exc
        if len(vals) != 12:
            raise ValueError(f"i_components must contain 12 floats, got {len(vals)}")
        try:
            self.com_object.SetPosition(vals)
            return None
        except Exception:
            from pycatia3dx.measure._com_arrays import call_array_in_method

            call_array_in_method(self, "SetPosition", vals, cast_float=True)
            return None

    def __repr__(self) -> str:
        return f'Section(name="{getattr(self, "name", None)}")'
