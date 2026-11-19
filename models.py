from dataclasses import dataclass, field
from enum import Enum


class ZoneType(Enum):
    """Types of zones available in the drone network"""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class DroneState(Enum):
    """Types of states of the drone"""

    IN_ZONE = "in_zone"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"


@dataclass
class Zone:
    """A hub in the drone network
    Attributes:
        name: Unique identifier of the zone.
        x: Horizontal coordinate on the map.
        y: Vertical coordinate on the map.
        zone_type: Rule/behavior category of the zone.
        color: Optional display color tag.
        max_drones: Maximum number of drones allowed simultaneously.
        is_start: Whether this zone is the starting hub.
        is_end: Whether this zone is the destination hub.
    """
    name: str
    x: int
    y: int
    zone_type: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int = 1
    is_start: bool = False
    is_end: bool = False

    def move_cost(self) -> int:
        """Turns needed to enter this zone
        Returns:
            int: `2` if the zone is restricted, `1` otherwise
        """

        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1


@dataclass
class Drone:
    """A drone moving through the network
    Attributes:
        drone_id: Numeric identifier of the drone.
        zone: Name of the current or origin zone.
        state: Current state of the drone.
        destination: Target zone name when in transit, or None.
        turns_left: Remaining turns to finish the current move.
        path: Sequence of zone names visited or planned.
    """

    drone_id: int
    zone: str
    state: DroneState = DroneState.IN_ZONE
    destination: str | None = None
    turns_left: int = 0
    path: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        """
        dynamicaly generates the drone name
        Returns:
            str: Formatted drone name
        """

        return f"D{self.drone_id}"


@dataclass
class Connection:
    """Bidirectional link between two zones
    Attributes:
        zone_a: Name of the first connected zone.
        zone_b: Name of the second connected zone.
        max_link_capacity: Maximum drones that can use this link at once.
    """

    zone_a: str
    zone_b: str
    max_link_capacity: int = 1

    @property
    def name(self) -> str:
        """Return the connection name combining both zones
        Returns:
            str: Connection string formatted as `"zone_a-zone_b"`.
        """

        return f"{self.zone_a}-{self.zone_b}"
