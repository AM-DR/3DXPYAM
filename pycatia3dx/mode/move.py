"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-13 15:35:27.265802

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
        
"""

from collections.abc import Sequence

from pycatia3dx.measure._com_arrays import call_array_in_method
from pycatia3dx.system.any_object import AnyObject


class Move(AnyObject):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-13 15:35:27.265802)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    Move
                
                Represents an object associated with any kind of objects which retrieves the
                corresponding movable object.
                An object can be moved only if it is independent from other objects. For
                example, a pad can be moved, and is as such a movable object, while an edge
                cannot be moved individually. It should be moved with all the objects making up
                the pad to which it belongs as a whole. In this case, the underlying edge's
                movable object is the pad.
    
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    @property
    def movable_object(self) -> 'Move':
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-13 15:35:27.265802)
                Property MovableObject() As Move (Read Only)
                    Returns the movable object associated with the used
                    object.
                
                    Example:
                        This example retrieves the myMovableObject from Move object associated
                        with MyObject.
                
                         Dim myMovableObject As Move
                         Set myMovableObject = MyObject.Move.MovableObject

        :return: Move
        """

        return Move(self.com_object.MovableObject)

    def apply(self, i_transformation_array: Sequence[float]) -> None:
        """
        .. note::

            3DEXPERIENCE Automation Help (2026-02-08 14:05:01.675948))
                Sub Apply(CATSafeArrayVariant iTransformationArray)
                    Applies a move transformation to a movable object.
                |
                    Parameters:
                |
                        TransformationArray
                            The linear transformation array initialized successively by the
                            four columns of the transformation matrix. The first nine components represent
                            the rotation matrix. The last three components represent the translation
                            vector.
                |
                    Example:
                |
                         This example applies the transformation (45 degrees-rotation
                         around
                         the x axis and a translation) stored in
                         TransformationArray
                         to the Move object associated with myMovableObject:
                |
                |
                         Dim TransformationArray( 11 )
                         'Rotation( 45 degrees around the x axis) components
                         TransformationArray( 0 )  = 1.000
                         TransformationArray( 1 )  = 0
                         TransformationArray( 2 )  = 0
                         TransformationArray( 3 )  = 0
                         TransformationArray( 4 )  = 0.707
                         TransformationArray( 5 )  = 0.707
                         TransformationArray( 6 )  = 0
                         TransformationArray( 7 )  = -0.707
                         TransformationArray( 8 )  = 0.707
                         'Translation Vector (10,20,30)
                         TransformationArray( 9 )  = 10.000
                         TransformationArray( 10 ) = 20.000
                         TransformationArray( 11 ) = 30.000
                         MyMovableObject.Apply TransformationArray

        :param Sequence[float] i_transformation_array:
        :return: None
        """
        vals = tuple(float(v) for v in i_transformation_array)
        if len(vals) != 12:
            raise ValueError(f"Expected 12 transformation components, got {len(vals)}")
        try:
            return self.com_object.Apply(vals)
        except Exception:
            return call_array_in_method(self, "Apply", vals, cast_float=True)

    def __repr__(self):
        return f'Move(name="{self.name}")'
