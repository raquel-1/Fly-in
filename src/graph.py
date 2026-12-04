from src.models import Zone, Connection, ZoneType


class Graph:
    """Network of zones and the connections between them"""

    def __init__(self) -> None:
        """Initialize an empty drone network graph"""

        self._zones: dict[str, Zone] = {}
        self._connections: dict[str, Connection] = {}
        self._neighbors: dict[str, list[str]] = {}
        self._name_start_zone: str | None = None
        self._name_end_zone: str | None = None

    def add_zone(self, new_zone: Zone) -> None:
        """Add zone to map and update start/end if needed
        Args:
            new_zone: Zone instance to add to the map
        Raises:0
            ValueError: If the name already exists, or if a second
                start/end zone is added
        """
        if self.has_zone(new_zone.name):
            raise ValueError(f"Duplicate zone name: {new_zone.name}")
        if new_zone.is_start and self._name_start_zone is not None:
            raise ValueError("Start zone is already defined")
        if new_zone.is_end and self._name_end_zone is not None:
            raise ValueError("End zone is already defined")

        self._zones[new_zone.name] = new_zone
        self._neighbors[new_zone.name] = []

        if new_zone.is_start:
            self._name_start_zone = new_zone.name
        if new_zone.is_end:
            self._name_end_zone = new_zone.name

    def has_zone(self, name: str) -> bool:
        """Check if a zone exists in the graph
        Args:
            name: Name of the zone
        Returns:
            bool: True if the zone exists, False otherwise
        """
        return name in self._zones

    def get_zone(self, name: str) -> Zone:
        """Returns a Zone object given name
        Args:
            name: Name of the target zone
        Returns:
            Zone: Matching zone object
        Raises:
            KeyError: If no zone with `name` exists in the graph
        """
        if not self.has_zone(name):
            raise KeyError(f"Zone '{name}' does not exist in the map")
        return self._zones[name]

    def get_all_zones(self) -> list[Zone]:
        """Returns all zones(hubs) of map
        Returns:
            list[Zone]: List of all zone objects
        """
        return list(self._zones.values())

    def add_connection(self, new_connection: Connection) -> None:
        """Add a bidirectional connection between two _zones
        Args:
            new_connection: Connection instance linking `zone_a` and `zone_b`.

        Raises:
            ValueError: If either zone is missing, both zones are the
                same, or the connection already exists (a-b or b-a)
        """
        name_a = new_connection.zone_a
        name_b = new_connection.zone_b

        if not self.has_zone(name_a) or not self.has_zone(name_b):
            raise ValueError(
                f"Unknown zone in connection: {new_connection.name}"
            )
        if name_a == name_b:
            raise ValueError(
                f"A zone cannot connect to itself: {new_connection.name}"
            )
        if self.has_connection(name_a, name_b):
            raise ValueError(f"Duplicate connection: {new_connection.name}")

        self._connections[f"{name_a}-{name_b}"] = new_connection
        self._connections[f"{name_b}-{name_a}"] = new_connection
        self._neighbors[name_a].append(name_b)
        self._neighbors[name_b].append(name_a)

    def has_connection(self, a: str, b: str) -> bool:
        """Check if a connection exists between two zones
        Both directions are stored, so a-b and b-a give the same result.
        Args:
            a: First zone name.
            b: Second zone name.
        Returns:
            bool: True if the connection exists, False otherwise
        """
        return f"{a}-{b}" in self._connections

    def get_connection(self, a: str, b: str) -> Connection:
        """Returns the connection between Zone A and Zone B
        Args:
            a: First zone name.
            b: Second zone name.
        Returns:
            Connection: Connection linking `a` and `b`
        Raises:
            KeyError: If no connection exists between `a` and `b`
        """
        if not self.has_connection(a, b):
            raise KeyError(
                f"Connection between '{a}' and '{b}' does not exist"
            )
        return self._connections[f"{a}-{b}"]

    def get_all_connections(self) -> list[Connection]:
        """Returns a list of all unique connections (no duplicates)
        Returns:
            list[Connection]: Deduplicated list of connection objects
        """
        unique_connections: list[Connection] = []

        for connection in self._connections.values():
            if connection not in unique_connections:
                unique_connections.append(connection)

        return unique_connections

    def neighborhood(
        self, name: str, include_blocked: bool = False
    ) -> list[Zone]:
        """Return neighboring zones for a given zone name
        Args:
            name: Name of the zone whose neighbors are requested
            include_blocked: If False, exclude zones with `ZoneType.BLOCKED`
        Returns:
            list[Zone]: Neighboring zone objects matching the filter
        Raises:
            KeyError: If `name` does not exist in the graph
        """
        if not self.has_zone(name):
            raise KeyError(f"Zone '{name}' does not exist in the map")
        neighbors_name = self._neighbors[name]

        zone_objects: list[Zone] = []
        for n in neighbors_name:
            obj = self._zones[n]
            if not include_blocked and obj.zone_type == ZoneType.BLOCKED:
                continue
            zone_objects.append(obj)
        return zone_objects

    @property
    def start(self) -> Zone:
        """Get the starting zone of the map
        Returns:
            Zone: The configured start zone
        Raises:
            ValueError: If no start zone has been defined
        """
        if self._name_start_zone is None:
            raise ValueError("Start zone is not defined in the map")
        return self._zones[self._name_start_zone]

    @property
    def end(self) -> Zone:
        """Get the ending zone of the map
        Returns:
            Zone: The configured end zone
        Raises:
            ValueError: If no end zone has been defined
        """
        if self._name_end_zone is None:
            raise ValueError("End zone is not defined in the map")
        return self._zones[self._name_end_zone]
