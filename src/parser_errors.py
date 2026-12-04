from enum import Enum


class ParseErrorType(Enum):
    """Every possible parsing error"""

    FILE_ERROR = "cannot read map file"
    EMPTY_FILE = "map file is empty"
    NB_DRONES_NOT_FIRST = "first line must be 'nb_drones: <number>'"
    INVALID_NB_DRONES = "nb_drones must be a positive integer"
    DUPLICATE_NB_DRONES = "nb_drones defined more than once"
    MISSING_COLON = "missing ':' after line type"
    UNKNOWN_LINE_TYPE = "unknown line type"
    INVALID_ZONE_FORMAT = "expected '<name> <x> <y> [metadata]'"
    INVALID_ZONE_NAME = "zone name cannot contain '-'"
    INVALID_COORDINATE = "coordinate must be an integer"
    INVALID_ZONE_TYPE = "zone must be normal, blocked, restricted or priority"
    INVALID_CAPACITY = "capacity must be a positive integer"
    DUPLICATE_ZONE = "zone name already defined"
    DUPLICATE_START = "more than one start_hub"
    DUPLICATE_END = "more than one end_hub"
    MISSING_START = "no start_hub defined"
    MISSING_END = "no end_hub defined"
    INVALID_CONNECTION_FORMAT = "expected '<zone1>-<zone2> [metadata]'"
    UNKNOWN_ZONE = "connection uses an undefined zone"
    SELF_CONNECTION = "a zone cannot connect to itself"
    DUPLICATE_CONNECTION = "connection already defined"
    INVALID_METADATA = "invalid metadata block"
    UNKNOWN_METADATA_KEY = "unknown metadata key"
    DUPLICATE_METADATA_KEY = "metadata key repeated"


class ParseError(Exception):
    """Error found while reading a map file

    Attributes:
        error_type: cause of the error
        line_number: line of the file where it happened, or None if the
            error is about the whole file
    """

    def __init__(
        self,
        error_type: ParseErrorType,
        line_number: int | None = None,
        detail: str | None = None
    ) -> None:
        """Build a message: 'Line 7: <cause> (<detail>)'

        Args:
            error_type: Cause of the error
            line_number: Line where the error is, or None
            detail: Extra info, usually the bad value, or None
        """
        self.error_type = error_type
        self.line_number = line_number

        text = error_type.value
        if detail is not None:
            text = f"{text} ({detail})"
        if line_number is not None:
            text = f"Line {line_number}: {text}"
        super().__init__(text)
