"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
"""
from __future__ import annotations

from pycatia3dx.plm_modeller_base.plm_entity import PLMEntity
from pycatia3dx.plm_modeller_base.plm_occurrence import PLMOccurrence
from pycatia3dx.system.enums import CATScriptLanguage


class InterferenceResult(PLMEntity):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    PLMModelerBaseIDLItf.PLMEntity
                                        InterferenceResult

                Interface representing an Interference Result.
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    @property
    def analysis_status(self) -> int:
        """
        Returns or sets the status defined by user for the result.

        :return: int
        """
        return self.com_object.AnalysisStatus

    @analysis_status.setter
    def analysis_status(self, value: int) -> None:
        self.com_object.AnalysisStatus = value

    @property
    def first_product(self) -> PLMOccurrence:
        """
        Retrieves the first product in interference.

        :return: PLMOccurrence
        """
        return PLMOccurrence(self.com_object.FirstProduct)

    @property
    def second_product(self) -> PLMOccurrence:
        """
        Retrieves the second product in interference.

        :return: PLMOccurrence
        """
        return PLMOccurrence(self.com_object.SecondProduct)

    @property
    def type(self) -> int:
        """
        Retrieves the type computed for the result.

        :return: int
        """
        return self.com_object.Type

    @property
    def user_comment(self) -> str:
        """
        Returns or sets the comment defined by user for the result.

        :return: str
        """
        return self.com_object.UserComment

    @user_comment.setter
    def user_comment(self, value: str) -> None:
        self.com_object.UserComment = value

    @property
    def user_type(self) -> int:
        """
        Returns or sets the type defined by user for the result.

        :return: int
        """
        return self.com_object.UserType

    @user_type.setter
    def user_type(self, value: int) -> None:
        self.com_object.UserType = value

    def compute_picture(self, i_full_path: str, i_format: str, i_width: int, i_height: int) -> None:
        r"""
        Computes and saves an image corresponding to the result.

        Example::

            oITFResult1.ComputePicture "c:\tmp\result1.jpg", "JPEG", 1500, 1000

        :param str i_full_path: Destination image path.
        :param str i_format: Format string (for example ``"JPEG"``).
        :param int i_width: Image width in pixels.
        :param int i_height: Image height in pixels.
        :return: None
        """
        return self.com_object.ComputePicture(i_full_path, i_format, i_width, i_height)

    def get_geometrical_values(
        self,
    ) -> tuple[tuple[float, float, float], tuple[float, float, float], float] | None:
        """
        Retrieves the geometrical values for the result.

        Tries direct COM invocation first (if returning a 3-element tuple/list
        ``(point1, point2, distance)``) and falls back to VBScript
        ``SystemService.Evaluate`` with native Variant arrays.

        :return: ``((p1x, p1y, p1z), (p2x, p2y, p2z), distance)`` or ``None``.
        """
        try:
            direct = self.com_object.GetGeometricalValues()
            if isinstance(direct, (tuple, list)) and len(direct) == 3:
                p1, p2, dist = direct
                if isinstance(p1, (tuple, list)) and len(p1) >= 3 and isinstance(p2, (tuple, list)) and len(p2) >= 3:
                    return (
                        (float(p1[0]), float(p1[1]), float(p1[2])),
                        (float(p2[0]), float(p2[1]), float(p2[2])),
                        float(dist),
                    )
        except Exception:
            pass

        vba_function_name = "pycatiaItfGeomVals"
        vba_code = """
        Public Function pycatiaItfGeomVals(target_obj)
            On Error Resume Next
            Dim oPt1(2)
            Dim oPt2(2)
            Dim oDist
            oDist = 0.0
            target_obj.GetGeometricalValues oPt1, oPt2, oDist
            If Err.Number <> 0 Then
                pycatiaItfGeomVals = Null
            Else
                pycatiaItfGeomVals = Array(oPt1(0), oPt1(1), oPt1(2), oPt2(0), oPt2(1), oPt2(2), oDist)
            End If
        End Function
        """
        result = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object],
        )
        if isinstance(result, (tuple, list)) and len(result) >= 7:
            if all(v is None for v in result[:7]):
                return None
            return (
                (float(result[0]), float(result[1]), float(result[2])),
                (float(result[3]), float(result[4]), float(result[5])),
                float(result[6]),
            )
        return None

    def get_intersection_volume(self) -> tuple[tuple[float, float, float], float] | None:
        """
        Retrieves the intersection volume (mm^3) and its center of gravity (mm).

        Tries direct COM invocation first (if returning a 2-element tuple/list
        ``(cog, volume)``) and falls back to VBScript ``SystemService.Evaluate``.

        :return: ``((cx, cy, cz), volume_mm3)`` or ``None``.
        """
        try:
            direct = self.com_object.GetIntersectionVolume()
            if isinstance(direct, (tuple, list)) and len(direct) == 2:
                cog, vol = direct
                if isinstance(cog, (tuple, list)) and len(cog) >= 3:
                    return (
                        (float(cog[0]), float(cog[1]), float(cog[2])),
                        float(vol),
                    )
        except Exception:
            pass

        vba_function_name = "pycatiaItfInterVol"
        vba_code = """
        Public Function pycatiaItfInterVol(target_obj)
            On Error Resume Next
            Dim oCog(2)
            Dim oVol
            oVol = 0.0
            target_obj.GetIntersectionVolume oCog, oVol
            If Err.Number <> 0 Then
                pycatiaItfInterVol = Null
            Else
                pycatiaItfInterVol = Array(oCog(0), oCog(1), oCog(2), oVol)
            End If
        End Function
        """
        result = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object],
        )
        if isinstance(result, (tuple, list)) and len(result) >= 4:
            if all(v is None for v in result[:4]):
                return None
            return (
                (float(result[0]), float(result[1]), float(result[2])),
                float(result[3]),
            )
        return None

    def __repr__(self) -> str:
        return f'InterferenceResult(name="{getattr(self, "name", None)}")'
