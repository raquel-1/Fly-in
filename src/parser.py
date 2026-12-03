from enum import Enum
from src.graph import Graph
from src.models import ZoneType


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

    # -----------------nb_drones--------------------------------------

    def _parse_line(self, line: str, line_number: int) -> None:
        """look the prefix and call the right method"""
        if ":" not in line:
            raise ParseError(ParseErrorType.MISSING_COLON, line_number, line)

        pre, content = line.split(":", 1)
        pre = pre.strip()
        content = content.strip()

        if self._nb_drones is None and pre != "nb_drones":
            raise ParseError(ParseErrorType.NB_DRONES_NOT_FIRST, line_number)

        if pre == "nb_drones":
            self._parse_nb_drones(content, line_number)
        elif pre in self.ZONE_PREFIXES:
            self._parse_zone_line(pre, content, line_number)
        elif pre == "connection":
            self._parse_connection_line(content, line_number)
        else:
            raise ParseError(
                ParseErrorType.UNKNOWN_LINE_TYPE, line_number, pre
            )

    def _parse_nb_drones(self, content: str, line_number: int) -> None:
        """parse 'nb_drones: <positive INT>'"""
        if self._nb_drones is not None:
            raise ParseError(ParseErrorType.DUPLICATE_NB_DRONES, line_number)
        try:
            n_cont = int(content)
        except ValueError:
            raise ParseError(
                ParseErrorType.INVALID_NB_DRONES, line_number, content
            )
        if n_cont <= 0:
            raise ParseError(
                ParseErrorType.INVALID_NB_DRONES, line_number, content
            )
        self._nb_drones = n_cont

    # -----------------zones-------------------------------------- 

    def _parse_zone_line(
        self, prefix: str, content: str, line_number: int
    ) -> None:
        """parse '<name> <x> <y> [metadata]' and add the zone"""
        pass

    # -----------------connections--------------------------------------

    def _parse_connection_line(self, content: str, line_number: int) -> None:
        """Parse '<zone1>-<zone2> [metadata]' and add the connection"""
        pass

    # -----------------metadata--------------------------------------

    @staticmethod
    def _split_metadata(
        content: str, line_number: int
    ) -> tuple[str, str | None]:
        """roof1 3 4 [zone=x color=red] → ("roof1 3 4", "zone=x color=red")

        return None as metadata if there are no brackets
        """
        n_open = content.count("[")
        n_close = content.count("]")
        if n_open == 0  and n_close == 0:
            return content, None

        if n_open != 1 or n_close != 1 or not content.endswith("]"):
            raise ParseError(
                ParseErrorType.INVALID_METADATA, line_number, content
            )
        no_brackets, brackets = content.split("[", 1)
        no_brackets = no_brackets.strip()
        brackets = brackets[:-1].strip()
        return no_brackets, brackets

    @staticmethod
    def _parse_metadata(
        metadata: str | None,
        allowed_keys: tuple[str, ...],
        line_number: int,
    ) -> dict[str, str]:
        """transform [info] -> dict
        'zone=x color=red' -> {'zone': 'x', 'color': 'red'}
        None -> {}
        only checks syntax and keys, values are checked later.
        """
        if not metadata:
            return {}

        result: dict[str, str] = {}        
        parts = metadata.split()
        for p in parts:
            key, separator, value = p.partition("=")

            if separator == "" or key == "" or value == "":
                raise ParseError(
                    ParseErrorType.INVALID_METADATA, line_number, p
                )
            if key not in allowed_keys:
                raise ParseError(
                    ParseErrorType.UNKNOWN_METADATA_KEY, line_number, key
                )
            if key in result:
                raise ParseError(
                    ParseErrorType.DUPLICATE_METADATA_KEY, line_number, key
                )
            result[key] = value

        return result

    # -------------spaces, str->int, error---------------------------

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
        """restricted -> ZoneType.RESTRICTED"""
        try:
            return ZoneType(value)
        except ValueError:
            raise ParseError(
                ParseErrorType.INVALID_ZONE_TYPE, line_number, value
            )
