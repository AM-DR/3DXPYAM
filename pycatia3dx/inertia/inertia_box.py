"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
        
"""

from pycatia3dx.system.any_object import AnyObject
from pycatia3dx import CATScriptLanguage


class InertiaBox(AnyObject):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    InertiaBox
                
                Interface representing the inertia Bounding Box of an element.
                Get the computation mode of the results.
    
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    def get_bounding_box(self) -> tuple:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)
                Sub GetBoundingBox(CATSafeArrayVariant oBoundingBoxOrigin,CATSafeArrayVariant
                oBoundingBoxLenths)
                    Retrieves the bounding box of inertia. The compute of the bounding box is
                    optimized taking into account the inertia principal axes and center of
                    gravity.
                
                    Parameters:
                
                        oBoundingBoxOrigin
                            The array of the bounding box origin:
                
                                oBoundingBoxOrigin(0) is the origin value with respect to the
                                first principal axe of inertia
                                oBoundingBoxOrigin(1) is the origin value with respect to the
                                second principal axe of inertia
                                oBoundingBoxOrigin(2) is the origin value with respect to the
                                third principal axe of inertia 
                
                        oBoundingBoxLengths
                            The array of the bounding box lengths:
                
                                oBoundingBoxLengths(0) is the length value with respect to the
                                first principal axe of inertia
                                oBoundingBoxLengths(1) is the length value with respect to the
                                second principal axe of inertia
                                oBoundingBoxLengths(2) is the length value with respect to the
                                third principal axe of inertia 
                
                    Example:
                
                            This  example  retrieves  the bounding box of
                            theInertiaBoxElement.
                            
                
                              Set theInertiaBoxService = CATIA.ActiveEditor.GetService("InertiaBoxService")
                              Dim theInertiaBoxElement As InertiaBox
                              Set theInertiaBoxElement = theInertiaBoxService.GetInertiaBoxElement(theSelection)
                              Dim theBoundingBoxOrigin(2)
                              Dim theBoundingBoxLengths(2)
                              theInertiaBoxElement.GetBoundingBox theBoundingBoxOrigin,
                              theBoundingBoxLengths

        :return: tuple
        """
        try:
            direct = self.com_object.GetBoundingBox()
            if isinstance(direct, (tuple, list)):
                return tuple(direct)
        except Exception:
            pass
        vba_function_name = "pycatiaGetBoundingBox"
        vba_code = """
        Public Function pycatiaGetBoundingBox(target_obj)
            On Error Resume Next
            Dim box_origin(2)
            Dim box_lengths(2)
            target_obj.GetBoundingBox box_origin, box_lengths
            If Err.Number <> 0 Then
                pycatiaGetBoundingBox = Null
            Else
                Dim res(1)
                res(0) = box_origin
                res(1) = box_lengths
                pycatiaGetBoundingBox = res
            End If
        End Function
        """
        result = self.application.system_service.evaluate(
            vba_code,
            CATScriptLanguage.CATVBScriptLanguage,
            vba_function_name,
            [self.com_object],
        )
        if isinstance(result, (list, tuple)) and len(result) == 2:
            if all(item is None for item in result):
                return None
            return tuple(tuple(v) if isinstance(v, (list, tuple)) else v for v in result)
        return None
        # todo: check this method, does it require system service?
        # Autogenerated comment:
        # some methods require a system service call as the methods expects a vb array object
        # passed to it and there is no way to do this directly with python. In those cases the following code
        # should be uncommented and edited accordingly. Otherwise completely remove all this.
        # vba_function_name = 'get_bounding_box'
        # vba_code = """
        # Public Function get_bounding_box(inertia_box)
        #     Dim oBoundingBoxOrigin (2)
        #     inertia_box.GetBoundingBox oBoundingBoxOrigin
        #     get_bounding_box = oBoundingBoxOrigin
        # End Function
        # """

        # system_service = SystemService(self.application.SystemService)
        # return system_service.evaluate(vba_code, 0, vba_function_name, [self.com_object])

    def __repr__(self):
        return f'InertiaBox(name="{self.name}")'
