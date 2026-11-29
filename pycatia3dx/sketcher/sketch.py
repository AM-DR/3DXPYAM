"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-27 12:30:08.885021

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
        
"""

from pycatia3dx.mmr_automation_interfaces.constraints import Constraints
from pycatia3dx.mmr_automation_interfaces.geometric_elements import GeometricElements
from pycatia3dx.sketcher.axis_2d import Axis2D
from pycatia3dx.sketcher.factory_2d import Factory2D
from pycatia3dx.sketcher.line_2d import Line2D
from pycatia3dx.system.any_object import AnyObject


class Sketch(AnyObject):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    Sketch
                
                The Sketch is a 2D based element comprising constrained 2D geometrical
                elements.
                The Sketch is created by giving a 2D support.
    
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    @property
    def absolute_axis(self) -> Axis2D:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Property AbsoluteAxis() As Axis2D (Read Only)
                    Returns the 2D absolute axis of the sketch. The absolute axis is used for
                    constraining the sketch in 3D space, and its constituting horizontal and
                    vertical directions can also be used to constrain horizontally or vertically
                    subsequent geometrical elements in the sketch.
                
                    Returns:
                        oAxis The absolute axis of the sketch (@see CATIAAxis2D for more
                        information). 
                    Example:
                
                         The following example places in myAxis the absolute
                         axis
                
                         of the sketch mySketch:
                         
                
                         Set myAxis = mySketch.AbsoluteAxis

        :return: Axis2D
        """

        return Axis2D(self.com_object.AbsoluteAxis)

    @property
    def center_line(self) -> Line2D:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Property CenterLine() As Line2D
                    Returns or Sets the geometric 2D line defined as the center line of the
                    sketch. Center lines are then used for creating shafts.
                
                    Example:
                
                         The following example returns in myCenterLine the center
                         line
                
                         in the sketch mySketch:
                         
                
                         Set myCenterLine = mySketch.CenterLine

        :return: Line2D
        """

        return Line2D(self.com_object.CenterLine)

    @center_line.setter
    def center_line(self, value: Line2D):
        """
        :param Line2D value:
        """

        self.com_object.CenterLine = value.com_object if hasattr(value, "com_object") else value

    @property
    def constraints(self) -> Constraints:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Property Constraints() As Constraints (Read Only)
                    Returns the list of constraints included in the sketch.
                
                    Returns:
                        oConstraints The list of constraints in the sketch (@see
                        CATIAConstraints
                        for more information). 
                    Example:
                
                         The following example returns in colConstraint the list of
                         constraints
                
                         in the sketch mySketch:
                         
                
                         Set colConstraint = mySketch.Constraints

        :return: Constraints
        """

        return Constraints(self.com_object.Constraints)

    @property
    def factory_2d(self) -> Factory2D:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Property Factory2D() As Factory2D (Read Only)
                    Returns the 2D factory of the sketch. Take care that you must open
                    edition
                    on a sketch before adding or modifying elements in it.
                
                    Returns:
                        oFactory The 2D geometrical factory of the sketch (@see
                        CATIAFactory2D
                        for more information). 
                    Example:
                
                         The following example returns in my2DFactory the 2D
                         factory
                
                         of the sketch mySketch:
                         
                
                         Set my2DFactory = mySketch.Factory2D

        :return: Factory2D
        """

        return Factory2D(self.com_object.Factory2D)

    @property
    def geometric_elements(self) -> GeometricElements:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Property GeometricElements() As GeometricElements (Read Only)
                    Returns the list of geometrical elements included in the
                    sketch.
                
                    Returns:
                        oGeometricElements The list of geometric elements in the sketch (@see
                        CATIAGeometricElements
                        for more information). 
                    Example:
                
                         The following example returns in colGeometry the list of
                         geometrical
                
                         elements in the sketch mySketch:
                         
                
                         Set colGeometry = mySketch.GeometricElements

        :return: GeometricElements
        """

        return GeometricElements(self.com_object.GeometricElements)

    def close_edition(self) -> None:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Sub CloseEdition()
                    Closes the Sketch Edition. Once you have finished working with the sketch,
                    you
                    must close its edition before using it for sketch-based
                    shapes.
                
                    Example:
                
                         The following example closes the edition of the sketch
                         mySketch:
                         
                
                         mySketch.mySketch.CloseEdition

        :return: None
        """
        return self.com_object.CloseEdition()

    def evaluate(self) -> None:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Sub Evaluate()
                    Evaluate the constraint system of the sketch. If SetData is used to modify
                    geometries, these geometry changes will be taken into account after an
                    evaluation of the sketch. And take care that you must open edition on a sketch
                    before adding or modifying elements in it.

        :return: None
        """
        return self.com_object.Evaluate()

    def get_absolute_axis_data(self) -> tuple:
        """
        .. note::

            3DEXPERIENCE Automation Help (2026-02-08 14:05:01.675948))
                Sub GetAbsoluteAxisData(CATSafeArrayVariant oAxisData)
                    Returns the sketch axis coordinates in 3D space. The matrix returned
                    comprises 9 doubles, the first 3 being the coordinates
                    of the axis origin, the next 3 being those of the horizontal axis, and
                    the
                    last 3 those of the vertical axis.

        :return: tuple of 9 floats ``(Ox, Oy, Oz, Hx, Hy, Hz, Vx, Vy, Vz)``
        """
        try:
            res = self.com_object.GetAbsoluteAxisData()
            if res is not None and len(res) >= 9:
                return tuple(float(v) for v in res[:9])
        except Exception:
            pass

        vb_code = (
            "Function pycatiaGetAxisData(sk)\n"
            "    Dim oAxisData(8)\n"
            "    sk.GetAbsoluteAxisData oAxisData\n"
            '    pycatiaGetAxisData = oAxisData(0) & ";" & oAxisData(1) & ";" & oAxisData(2) & ";" & '
            'oAxisData(3) & ";" & oAxisData(4) & ";" & oAxisData(5) & ";" & '
            'oAxisData(6) & ";" & oAxisData(7) & ";" & oAxisData(8)\n'
            "End Function"
        )
        sys_svc = self.com_object.Application.SystemService
        raw = sys_svc.Evaluate(vb_code, 0, "pycatiaGetAxisData", [self.com_object])
        if isinstance(raw, str) and ";" in raw:
            parts = [float(p.strip().replace(",", ".")) for p in raw.split(";")[:9]]
            if len(parts) == 9:
                return tuple(parts)
        return tuple(float(v) for v in raw[:9])

    def inverse_orientation(self) -> None:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Sub InverseOrientation()
                    Inverse the Sketch orientation.

        :return: None
        """
        return self.com_object.InverseOrientation()

    def open_edition(self) -> Factory2D:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-27 12:30:08.885021)
                Func OpenEdition() As Factory2D
                    Opens the Sketch Edition. You must open edition on a sketch before you can
                    add
                    elements in it. The CATIAFactory2D returned then enables you to create
                    2D
                    geometrical elements in the sketch.
                
                    Returns:
                        oFactory Returns the 2D FACTORY. 
                    Example:
                
                         The following example opens edition on the sketch
                         mySketch
                
                         and places the factory in my2DFactory:
                         
                
                         Set my2DFactory = mySketch.OpenEdition

        :return: Factory2D
        """
        return Factory2D(self.com_object.OpenEdition())

    def set_absolute_axis_data(self, i_axis_data: tuple) -> None:
        """
        .. note::

            3DEXPERIENCE Automation Help (2026-02-08 14:05:01.675948))
                Sub SetAbsoluteAxisData(CATSafeArrayVariant iAxisData)
                    Sets the absolute axis of the sketch in 3D space.
                    The matrix comprises 9 doubles: origin (0..2), horizontal axis (3..5),
                    and vertical axis (6..8).

        :param tuple i_axis_data: 9 floats ``(Ox, Oy, Oz, Hx, Hy, Hz, Vx, Vy, Vz)``
        :return: None
        """
        vals = tuple(float(v) for v in i_axis_data)
        if len(vals) != 9:
            raise ValueError(f"i_axis_data must contain 9 floats, got {len(vals)}")
        try:
            self.com_object.SetAbsoluteAxisData(vals)
            return None
        except Exception:
            pass

        vb_code = (
            "Function pycatiaSetAxisData(sk, a0, a1, a2, a3, a4, a5, a6, a7, a8)\n"
            "    Dim iAxisData(8)\n"
            "    iAxisData(0) = CDbl(a0)\n"
            "    iAxisData(1) = CDbl(a1)\n"
            "    iAxisData(2) = CDbl(a2)\n"
            "    iAxisData(3) = CDbl(a3)\n"
            "    iAxisData(4) = CDbl(a4)\n"
            "    iAxisData(5) = CDbl(a5)\n"
            "    iAxisData(6) = CDbl(a6)\n"
            "    iAxisData(7) = CDbl(a7)\n"
            "    iAxisData(8) = CDbl(a8)\n"
            "    sk.SetAbsoluteAxisData iAxisData\n"
            "    pycatiaSetAxisData = True\n"
            "End Function"
        )
        sys_svc = self.com_object.Application.SystemService
        sys_svc.Evaluate(vb_code, 0, "pycatiaSetAxisData", [self.com_object, *vals])
        return None

    def __repr__(self):
        return f'Sketch(name="{self.name}")'
