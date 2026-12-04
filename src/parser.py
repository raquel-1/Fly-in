from enum import Enum
from src.graph import Graph
from src.models import Connection, Zone, ZoneType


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


class MapParser:
    """Read a map file and build the graph.
    Each line is parsed on its own, but the parser keeps state between
    lines (graph built so far, nb_drones, start/end found) to check
    the rules that depend on previous lines.

    Attributes:
        ZONE_PREFIXES: Line prefixes that define a zone
        ZONE_KEYS: Metadata keys allowed on zones
        CONNECTION_KEYS: Metadata keys allowed on connections
    """

    ZONE_PREFIXES = ("start_hub", "end_hub", "hub")
    ZONE_KEYS = ("zone", "color", "max_drones")
    CONNECTION_KEYS = ("max_link_capacity",)

    def __init__(self) -> None:
        """Initialize an empty parser state"""
        self._graph = Graph()
        self._nb_drones: int | None = None
        self._has_start = False
        self._has_end = False

    def main_parser(self, path: str) -> tuple[Graph, int]:
        """Parse a map file and build the graph.

        Args:
            path: Path to the map file
        Returns:
            tuple[Graph, int]: Built graph and number of drones
        Raises:
            ParseError: if the file cannot be read or is invalid, the
                message gives the line and cause of the first error
        """
        try:
            with open(path, 'r') as file:
                lines = file.readlines()
        except OSError as e:
            raise ParseError(ParseErrorType.FILE_ERROR, detail=str(e))

        # local parser
        for index, raw_line in enumerate(lines):
            line_number = index + 1
            line = self._to_clean_line(raw_line)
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

        return self._graph, self._nb_drones

    def _parse_line(self, line: str, line_number: int) -> None:
        """Read the line prefix and call the matching parse method

        Args:
            line: clean line (0 comment, 0 spaces).
            line_number: line number in the file
        Raises:
            ParseError: if there is no ':', nb_drones is not the first
                line, or the prefix is unknown
        """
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

    # -----------------nb_drones--------------------------------------

    def _parse_nb_drones(self, content: str, line_number: int) -> None:
        """Parse and store the number of drones

        Args:
            content: Number of drones
            line_number: Line number in the file
        Raises:
            ParseError: if n drones repeated or negative
        """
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

    # -----------------zones-(hub)----------------------------------

    def _parse_zone_line(
        self, pre: str, content: str, line_number: int
    ) -> None:
        """Parse a hub and add it to the graph

        Args:
            pre: Line prefix: 'start_hub', 'end_hub' or 'hub'
            content: '<name> <x> <y> [metadata]'
            line_number: Line number in the file
        Raises:
            ParseError: wrong format, name, coordinates or metadata are
                invalid, the name is repeated, or there is a second
                start/end zone
        """
        no_brackets, brackets = self._to_split_metadata(content, line_number)

        parts = no_brackets.split()
        if len(parts) != 3:
            raise ParseError(
                ParseErrorType.INVALID_ZONE_FORMAT, line_number, no_brackets
            )
        name, x_text, y_text = parts
        if "-" in name:
            raise ParseError(
                ParseErrorType.INVALID_ZONE_NAME, line_number, name
            )
        if self._graph.has_zone(name):
            raise ParseError(
                ParseErrorType.DUPLICATE_ZONE, line_number, name
            )
        is_start = pre == "start_hub"
        is_end = pre == "end_hub"
        if is_start and self._has_start:
            raise ParseError(ParseErrorType.DUPLICATE_START, line_number)
        if is_end and self._has_end:
            raise ParseError(ParseErrorType.DUPLICATE_END, line_number)

        x = self._to_int(x_text, line_number)
        y = self._to_int(y_text, line_number)

        metadata = self._to_parse_metadata(
            brackets, self.ZONE_KEYS, line_number
        )
        zone_type = self._to_zone_type(
            metadata.get("zone", "normal"), line_number
        )
        color = metadata.get("color")

        # capacity is ignored on start/end: every drone fits there
        if is_start or is_end:
            max_drones = self._nb_drones if self._nb_drones else 1
        else:
            max_drones = self._to_positive_capacity(
                metadata.get("max_drones", "1"), line_number
            )

        zone = Zone(
            name=name,
            x=x,
            y=y,
            zone_type=zone_type,
            color=color,
            max_drones=max_drones,
            is_start=is_start,
            is_end=is_end,
        )
        self._graph.add_zone(zone)

        if is_start:
            self._has_start = True
        if is_end:
            self._has_end = True

    # -----------------connections------------------------------------

    def _parse_connection_line(self, content: str, line_number: int) -> None:
        """Parse a connection line and add it to the graph

        Args:
            content: Text after the prefix, '<zone1>-<zone2> [metadata]'
            line_number: Line number in the file
        Raises:
            ParseError: format or metadata are invalid, zone undefined,
                it links a zone to itself, or it is repeated
                (a-b and b-a count as the same)
        """
        no_brackets, brackets = self._to_split_metadata(content, line_number)

        names = no_brackets.split("-")
        has_spaces = " " in no_brackets
        if len(names) != 2 or has_spaces or "" in names:
            raise ParseError(
                ParseErrorType.INVALID_CONNECTION_FORMAT,
                line_number,
                no_brackets,
            )
        zone_a, zone_b = names

        if zone_a == zone_b:
            raise ParseError(
                ParseErrorType.SELF_CONNECTION, line_number, no_brackets
            )
        for zone_name in (zone_a, zone_b):
            if not self._graph.has_zone(zone_name):
                raise ParseError(
                    ParseErrorType.UNKNOWN_ZONE, line_number, zone_name
                )
        if self._graph.has_connection(zone_a, zone_b):
            raise ParseError(
                ParseErrorType.DUPLICATE_CONNECTION, line_number, no_brackets
            )

        metadata = self._to_parse_metadata(
            brackets, self.CONNECTION_KEYS, line_number
        )
        capacity = self._to_positive_capacity(
            metadata.get("max_link_capacity", "1"), line_number
        )

        connection = Connection(
            zone_a=zone_a,
            zone_b=zone_b,
            max_link_capacity=capacity,
        )
        self._graph.add_connection(connection)

    # -----------------metadata--------------------------------------

    @staticmethod
    def _to_split_metadata(
        content: str, line_number: int
    ) -> tuple[str, str | None]:
        """Separate the body of a line from its metadata block
        'roof1 3 4 [zone=x color=red]' -> ('roof1 3 4', 'zone=x color=red')
        'hub-roof1' -> ('hub-roof1', None)

        Args:
            content: Text after the line prefix
            line_number: Line number in the file
        Returns:
            tuple[str, str | None]: Body, and metadata text without
            brackets (None if there is no block)
        Raises:
            ParseError: If the brackets are repeated, unclosed or not
                at the end of the line
        """
        n_open = content.count("[")
        n_close = content.count("]")
        if n_open == 0 and n_close == 0:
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
    def _to_parse_metadata(
        metadata: str | None,
        allowed_keys: tuple[str, ...],
        line_number: int,
    ) -> dict[str, str]:
        """Turn the metadata text into a dict
        'zone=x color=red' -> {'zone': 'x', 'color': 'red'}
        Only checks syntax and keys; values are checked later

        Args:
            metadata: Text inside the brackets, or None
            allowed_keys: Keys accepted for this kind of line
            line_number: Line number in the file
        Returns:
            dict[str, str]: Key/value pairs (empty if no metadata)
        Raises:
            ParseError: If a parts are not 'key=value', the key is not
                allowed, or the key is repeated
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
    def _to_clean_line(raw_line: str) -> str:
        """Remove the comment and surrounding spaces from a line

        Args:
            raw_line: Line as read from the file
        Returns:
            str: Clean line, empty if it was blank or only a comment
        """
        zero_comments = raw_line.split("#", 1)[0]
        return zero_comments.strip()

    @staticmethod
    def _to_int(value: str, line_number: int) -> int:
        """Convert a coordinate to int

        Args:
            value: Coordinate text from the file
            line_number: Line number in the file
        Returns:
            int: Coordinate value
        Raises:
            ParseError: If the value is not an integer
        """
        try:
            return int(value)
        except ValueError:
            raise ParseError(
                ParseErrorType.INVALID_COORDINATE, line_number, value
            )

    @staticmethod
    def _to_positive_capacity(value: str, line_number: int) -> int:
        """Convert a capacity to a positive int

        Args:
            value: Capacity text from the file
            line_number: Line number in the file
        Returns:
            int: Capacity value, greater than 0
        Raises:
            ParseError: If the value is not an integer or is <= 0
        """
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
    def _to_zone_type(value: str, line_number: int) -> ZoneType:
        """Convert a zone type text to ZoneType
        'restricted' -> ZoneType.RESTRICTED

        Args:
            value: Zone type text from the file
            line_number: Line number in the file
        Returns:
            ZoneType: Matching enum member
        Raises:
            ParseError: If the value is not a valid zone type
        """
        try:
            return ZoneType(value)
        except ValueError:
            raise ParseError(
                ParseErrorType.INVALID_ZONE_TYPE, line_number, value
            )
