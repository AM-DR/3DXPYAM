"""
    Module initially auto generated using DSYAutomation files from CATIA 3DX R2025x on 2025-09-28 13:20:20.191090

    .. warning::
        The notes denoted "3DEXPERIENCE Automation Help" are to be used as reference only.
        They are there as a guide as to how the visual basic / catscript functions work
        and thus help debugging in pycatia.
        
"""
from pycatia3dx import CATMeasurableType
from pycatia3dx.interfaces.service import Service
from pycatia3dx.measure.measurable_in_context import MeasurableInContext
from pycatia3dx.system.any_object import AnyObject
from pycatia3dx.types.measurable import measurable_in_context_types, MeasurableInContextTypes


class MeasurableService(Service):
    """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)

                SystemTS.IUnknown
                    System.IDispatch
                        System.CATBaseUnknown
                            System.CATBaseDispatch
                                System.AnyObject
                                    InfInterfaces.Service
                                        MeasurableService
                
                Interface representing the service to retrieve a measurable.
                CATIApplication.ActiveEditor.GetService("MeasurableService")
    
    """

    def __init__(self, com_object):
        super().__init__(com_object)
        self.com_object = com_object

    def get_measurable(self, i_measured_item: AnyObject, i_type: CATMeasurableType) -> MeasurableInContext:
        """
        .. note::

            3DEXPERIENCE Automation Help (2025-09-28 13:20:20.191090)
                Func GetMeasurable(AnyObject iMeasuredItem,CATMeasurableType iType) As
                MeasurableInContext
                    Retrieves the measurable object
                
                    Example:
                
                           This example get the Measurable from given
                           MeasurableType.
                           
                
                             Set theMeasureService = CATIA.ActiveEditor.GetService("MeasurableService")
                             Dim theMeasurableSurface As MeasurableSurface
                             Set theMeasurableSurface = theMeasureService.GetMeasurable(theSelection, CAAMeasurableSurface)

        :param AnyObject i_measured_item:
        :param CATMeasurableType i_type:
        :return: MeasurableInContext
        """
        raw_item = getattr(i_measured_item, "com_object", i_measured_item)
        raw_meas = self.com_object.GetMeasurable(raw_item, i_type)
        measurable_in_context = MeasurableInContext(raw_meas)
        try:
            TypeName = self.application.vba_type_name
            type_name = TypeName(measurable_in_context)
            if type_name in measurable_in_context_types:
                return measurable_in_context_types[type_name](raw_meas)
        except Exception:
            pass

        _enum_to_key = {
            int(CATMeasurableType.CAAMeasurablePoint): "MeasurablePoint",
            int(CATMeasurableType.CAAMeasurableLine): "MeasurableLine",
            int(CATMeasurableType.CAAMeasurableCircle): "MeasurableCircle",
            int(CATMeasurableType.CAAMeasurableCurve): "MeasurableCurve",
            int(CATMeasurableType.CAAMeasurablePlane): "MeasurablePlane",
            int(CATMeasurableType.CAAMeasurableCylinder): "MeasurableCylinder",
            int(CATMeasurableType.CAAMeasurableCone): "MeasurableCone",
            int(CATMeasurableType.CAAMeasurableSphere): "MeasurableSphere",
            int(CATMeasurableType.CAAMeasurableSurface): "MeasurableSurface",
            int(CATMeasurableType.CAAMeasurableVolume): "MeasurableVolume",
            int(CATMeasurableType.CAAMeasurableAxisSystem): "MeasurableAxisSystem",
        }
        key = _enum_to_key.get(int(i_type))
        if key and key in measurable_in_context_types:
            return measurable_in_context_types[key](raw_meas)

        return measurable_in_context

    def __repr__(self):
        return f'MeasurableService(name="{self.name}")'
