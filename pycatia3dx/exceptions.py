class PYCATIABaseException(Exception):
    """
    PYCATIABaseException class.
    """
    pass


class CATIAApplicationException(PYCATIABaseException):
    """

    """

    def __init__(self, message):
        """

        :param message:
        """
        super().__init__(message)
        self.message = message