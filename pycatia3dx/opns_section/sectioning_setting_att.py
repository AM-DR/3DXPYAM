"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from pycatia3dx.system.enums import CATScriptLanguage
from pycatia3dx.system.setting_controller import SettingController


class SectioningSettingAtt(SettingController):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    System.SettingController
                                        SectioningSettingAtt

                The interface to access a CATIASectioningSettingAtt.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    def _get_long_out(self, method_name: str, placeholder: int | None = None) -> int:
        try:
            member = getattr(self.com_object, method_name)
            direct = member() if placeholder is None else member(placeholder)
            if isinstance(direct, (bool, int)):
                return int(direct)
            if isinstance(direct, (tuple, list)) and len(direct) >= 1 and direct[0] is not None:
                return int(direct[0])
        except Exception:
            pass

        vba_function_name = "pycatiaSecGetLong"
        vba_code = f"""
        Public Function {vba_function_name}(target_obj)
            Dim oVal
            oVal = 0
            target_obj.{method_name} oVal
            {vba_function_name} = oVal
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object],
        )
        return 0 if res is None else int(res)

    def _get_rgb_out(
        self,
        method_name: str,
        o_r: int | None = None,
        o_g: int | None = None,
        o_b: int | None = None,
    ) -> tuple[int, int, int]:
        try:
            member = getattr(self.com_object, method_name)
            if o_r is None and o_g is None and o_b is None:
                direct = member()
            else:
                direct = member(o_r, o_g, o_b)
            if isinstance(direct, (tuple, list)) and len(direct) >= 3:
                return (int(direct[0]), int(direct[1]), int(direct[2]))
        except Exception:
            pass

        vba_function_name = "pycatiaSecGetRgb"
        vba_code = f"""
        Public Function {vba_function_name}(target_obj)
            Dim oR
            Dim oG
            Dim oB
            oR = 0
            oG = 0
            oB = 0
            target_obj.{method_name} oR, oG, oB
            {vba_function_name} = Array(oR, oG, oB)
        End Function
        """
        res = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object],
        )
        if isinstance(res, (tuple, list)) and len(res) >= 3:
            return (int(res[0]), int(res[1]), int(res[2]))
        return (0, 0, 0)

    def get_export_mode(self, o_export_mode: int | None = None) -> int:
        """Returns the export mode."""
        return self._get_long_out("GetExportMode", o_export_mode)

    def get_only_plane_dyn_mode(self, o_only_plane_dyn_mode: int | None = None) -> int:
        """Returns the plane dynamic mode."""
        return self._get_long_out("GetOnlyPlaneDynMode", o_only_plane_dyn_mode)

    def get_plane_color(
        self,
        o_r: int | None = None,
        o_g: int | None = None,
        o_b: int | None = None,
    ) -> tuple[int, int, int]:
        """Returns the PlaneColor parameter as an ``(r, g, b)`` tuple."""
        return self._get_rgb_out("GetPlaneColor", o_r, o_g, o_b)

    def get_plane_transparency(self, o_plane_transparency: int | None = None) -> int:
        """Returns the PlaneTransparency parameter."""
        return self._get_long_out("GetPlaneTransparency", o_plane_transparency)

    def get_section_contour_color(
        self,
        o_r: int | None = None,
        o_g: int | None = None,
        o_b: int | None = None,
    ) -> tuple[int, int, int]:
        """Returns the Section Contour Color parameter as an ``(r, g, b)`` tuple."""
        return self._get_rgb_out("GetSectionContourColor", o_r, o_g, o_b)

    def get_section_contour_dominant_status(
        self,
        o_contour_dominant_status: int | None = None,
    ) -> int:
        """Returns the Contour Dominant Status parameter."""
        return self._get_long_out("GetSectionContourDominantStatus", o_contour_dominant_status)

    def get_section_info_disp_mode(
        self,
        o_section_info_disp_mode: int | None = None,
    ) -> int:
        """Returns the Section Plane Info Display parameter."""
        return self._get_long_out("GetSectionInfoDispMode", o_section_info_disp_mode)

    def get_section_mode(self, o_grid_view: int | None = None) -> int:
        """Returns the Sectioning Mode (``CATSectioningMode``)."""
        return self._get_long_out("GetSectionMode", o_grid_view)

    def get_section_plane_visu_mode(
        self,
        o_plane_visu_mode: int | None = None,
    ) -> int:
        """Returns the Plane visu mode parameter (``CATSectioningPlaneVisuMode``)."""
        return self._get_long_out("GetSectionPlaneVisuMode", o_plane_visu_mode)

    def get_section_update_mode(
        self,
        o_section_update_mode: int | None = None,
    ) -> int:
        """Returns the Section Update Mode parameter."""
        return self._get_long_out("GetSectionUpdateMode", o_section_update_mode)

    def get_thickness_line(self, o_thickness_line: int | None = None) -> int:
        """Returns the Thickness Line parameter."""
        return self._get_long_out("GetThicknessLine", o_thickness_line)

    def set_export_mode(self, i_export_mode: int) -> None:
        """Sets the export mode."""
        return self.com_object.SetExportMode(i_export_mode)

    def set_only_plane_dyn_mode(self, i_only_plane_dyn_mode: int) -> None:
        """Sets the plane dynamic mode."""
        return self.com_object.SetOnlyPlaneDynMode(i_only_plane_dyn_mode)

    def set_plane_color(self, i_r: int, i_g: int, i_b: int) -> None:
        """Sets the PlaneColor parameter."""
        return self.com_object.SetPlaneColor(i_r, i_g, i_b)

    def set_plane_transparency(self, i_plane_transparency: int) -> None:
        """Sets the PlaneTransparency parameter."""
        return self.com_object.SetPlaneTransparency(i_plane_transparency)

    def set_section_contour_color(self, i_r: int, i_g: int, i_b: int) -> None:
        """Sets the Section Contour Color parameter."""
        return self.com_object.SetSectionContourColor(i_r, i_g, i_b)

    def set_section_contour_dominant_status(self, i_contour_dominant_status: int) -> None:
        """Sets the Contour Dominant Status parameter."""
        return self.com_object.SetSectionContourDominantStatus(i_contour_dominant_status)

    def set_section_info_disp_mode(self, i_section_info_disp_mode: int) -> None:
        """Sets the Section Plane Info Display parameter."""
        return self.com_object.SetSectionInfoDispMode(i_section_info_disp_mode)

    def set_section_mode(self, i_section_mode: int) -> None:
        """Sets the Sectioning Mode (``CATSectioningMode``)."""
        return self.com_object.SetSectionMode(i_section_mode)

    def set_section_plane_visu_mode(self, i_plane_visu_mode: int) -> None:
        """Sets the Plane visu mode parameter (``CATSectioningPlaneVisuMode``)."""
        return self.com_object.SetSectionPlaneVisuMode(i_plane_visu_mode)

    def set_section_update_mode(self, i_section_update_mode: int) -> None:
        """Sets the Section Update Mode parameter."""
        return self.com_object.SetSectionUpdateMode(i_section_update_mode)

    def set_thickness_line(self, i_thickness_line: int) -> None:
        """Sets the line thickness parameter."""
        return self.com_object.SetThicknessLine(i_thickness_line)

    def __repr__(self) -> str:
        return f'SectioningSettingAtt(name="{getattr(self, "name", None)}")'
