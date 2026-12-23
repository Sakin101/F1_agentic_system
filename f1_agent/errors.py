"""Errors the data layer raises. The tool layer turns these into messages for the model."""


class F1DataError(Exception):
    """Base class: a problem the model should be told about, not a crash."""


class RaceNotFound(F1DataError):
    pass


class SessionNotHeld(F1DataError):
    pass


class DataUnavailable(F1DataError):
    pass


class AmbiguousRace(F1DataError):
    """The race name matches several races; the model should ask or be more specific."""
class UnSupportedSession(F1DataError):
    pass
