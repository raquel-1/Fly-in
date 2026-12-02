from enum import Enum
from src.graph import Graph
from src.models import Connection, Zone, ZoneType


class ParseErrorType(Enum):
    """every possible cause of a parsing error"""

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
    """Error found while reading a map file"""

    def __init__(
        self,
        error_type: ParseErrorType,
        line_number: int | None = None,
        detail: str | None = None
    ) -> None:
        """build a message like-> Line 7: <cause> (<detail>)
        Args:
            error_type: cause of error.
            line_number: line where the error is
            detail: extra info, usually the bad value
        """
        self.error_type = error_type
        self.line_number = line_number

        text = error_type.value
        if line_number is not None:
            text = f"Line {line_number}: text"
        if detail is not None:
            text = f"{text} ({detail})"
        super().__init__(text)


class MapParser:
    """read a map file and build the graph"""

    ZONE_PREFIX = ("start_hub", "end_hub", "hub")
    ZONE_KEYS = ("zone", "color", "max_drones")
    CONNECTION_KEYS = ("max_link_capacity")

    def __init__(self) -> None:
        """Initialize the parser state"""
        self._graf = Graph()
        self._nb_drones: int | None = None
        self._has_start = False
        self._has_end = False

    def main_parser(self, path: str) -> tuple[Graph, int]:
        """Parse a map file
        Args:
            path: path to the map file
        Retuns:
            tuple[Graph, int]: build graf and N drones
        """
        try:
            with open(path, 'r') as file:
                lines = file.readlines
        except Exception as e:
            raise ParseError(ParseErrorType.FILE_ERROR, detail=str(e))

        # local parser
        for index, raw_line in enumerate(lines):
            line_number = index + 1
            line = self._clean_line(raw_line)
            if line == "":
                continue
            self._parse_line(line, line_number)

        # state parser (no line_number)
        if self._nb_drones is None:
            raise ParseError(ParseErrorType.EMPTY_FILE)
        if not self._has_start:
            raise ParseError(ParseErrorType.MISSING_START)
        if not self._has_end:
            raise ParseError(ParseErrorType.MISSING_END)

    # ---------------------------------------------------------------------- 
    def _parse_line(self, line: str, line_number: int) -> None:
        if ":" not in line:
            raise ParseError(
                ParseErrorType.MISSING_COLON, line_number=line_number
            )
        pre, sub = line.split(":", 1)
        if pre != "nb_drones":
            raise ParseError(ParseErrorType.NB_DRONES_NOT_FIRST, line_number=line_number)
        pass

    # ----------------------------------------------------------------------
    @staticmethod
    def _clean_line(raw_line: str) -> str:
        """remove comments (#...)  and spaces"""
        zero_comments = raw_line.split("#", 1)[0]
        return zero_comments.strip()

    @staticmethod
    def _to_int(value: str, line_number: int) -> int:
        """convert a coordinate to int"""
        try:
            return int(value)
        except ValueError:
            raise ParseError(
                ParseErrorType.INVALID_COORDINATE, line_number, value   
            )

    @staticmethod
    def _parse_capacity(value: str, line_number) -> int:
        """capacity positive only"""
        try:
            number = int(value)
        except ValueError:
            raise ParseError(
                ParseErrorType.INVALID_CAPACITY, line_number, value
            )
        if number <= 0:
            raise ParseError(
                ParseErrorType.INVALID_CAPACITY, line_number, value
            )
        return number

    @staticmethod
    def _parse_zone_line(value: str, line_number: int) -> ZoneType:
        """restricted' -> ZoneType.RESTRICTED"""
        try:
            return ZoneType(value)
        except ValueError:
            raise ParseError(
                ParseErrorType.INVALID_ZONE_TYPE, line_number, value
            )
