*This project has been created as part of the 42 curriculum by raqroca-*

# Fly-in

## Description

Design and implement an efficient drone routing system that navigates multiple autonomous drones from a central base to a target location through a dynamic network. This Python project challenges learners to create a custom pathfinding algorithm that handles simultaneous drone movement while respecting zone occupancy rules, movement costs, and conflict resolution. The system must parse complex map files, implement object-oriented design principles, and optimize for minimal simulation turns. Learners will develop skills in graph algorithms, concurrent pathfinding, and performance optimization while working with real-world constraints such as restricted zones, bottlenecks, and deadlock prevention.

## Python files

Overview of the files in the repository and their responsibility. New files are added to this table as the project grows.

| File | Responsibility |
|---|---|
| `models.py` | Data only: enums and dataclasses (`ZoneType`, `DroneState`, `Zone`, `Drone`, `Connection`) |
| `graph.py` | Custom graph: stores zones and connections and answers questions about the network |

---

### `models.py`

This file only contains **data**: enums and dataclasses. It has no routing or simulation logic.

#### `ZoneType` (Enum)

Types of zones available in the drone network.

| Value | Meaning | Cost to enter |
|---|---|---|
| `NORMAL` | Standard zone (default) | 1 turn |
| `BLOCKED` | Inaccessible, drones can never enter it | n/a |
| `RESTRICTED` | Sensitive zone | 2 turns |
| `PRIORITY` | Preferred zone | 1 turn (preferred by pathfinding) |

#### `DroneState` (Enum)

State of a drone during the simulation.

| Value | Meaning |
|---|---|
| `IN_ZONE` | The drone is standing in a zone |
| `IN_TRANSIT` | The drone is on a connection heading to a restricted zone |
| `DELIVERED` | The drone reached the end zone and is no longer tracked |

#### `Zone` (dataclass)

A hub in the drone network.

| Field | Type | Default | Description |
|---|---|---|---|
| `name` | `str` | required | Unique zone name |
| `x`, `y` | `int` | required | Integer coordinates |
| `zone_type` | `ZoneType` | `NORMAL` | Type of the zone |
| `color` | `str \| None` | `None` | Optional color, used by the visual output |
| `max_drones` | `int` | `1` | Max drones that can be in the zone at the same time |
| `is_start` | `bool` | `False` | `True` for the start hub |
| `is_end` | `bool` | `False` | `True` for the end hub |

- **`move_cost() -> int`**: returns the number of turns needed to enter this zone: `2` for restricted zones, `1` for the rest.

#### `Drone` (dataclass)

A drone moving through the network.

| Field | Type | Default | Description |
|---|---|---|---|
| `drone_id` | `int` | required | Unique identifier |
| `zone` | `str` | required | Name of the zone where the drone is (or the one it left, if in transit) |
| `state` | `DroneState` | `IN_ZONE` | Current state |
| `destination` | `str \| None` | `None` | Target zone, only used while in transit |
| `turns_left` | `int` | `0` | Turns left to finish the current multi-turn movement |
| `path` | `list[str]` | empty list | Route assigned to the drone |

`path` uses `field(default_factory=list)`. In a dataclass, a plain `= []` is not allowed because the same list would be shared between all drones.

- **`name` (property)**: returns the drone name for the output, e.g. `D1`. It is computed from `drone_id` instead of being stored, so there is no duplicated data that could get out of sync.

#### `Connection` (dataclass)

Bidirectional link between two zones.

| Field | Type | Default | Description |
|---|---|---|---|
| `zone_a` | `str` | required | Name of the first zone |
| `zone_b` | `str` | required | Name of the second zone |
| `max_link_capacity` | `int` | `1` | Max drones that can use the connection at the same time |

- **`name` (property)**: returns `"<zone_a>-<zone_b>"`. It is used in the simulation output for drones still in flight toward a restricted zone. The name depends on the order in which the zones were written in the map file (`graph.py` relies on this, see `get_all_connections`).

---

### `graph.py`

Custom graph implementation. It stores zones and connections and answers questions about the network. It does **not** compute paths and does **not** know anything about drones or turns.

#### Internal data structures

| Attribute | Type | Description |
|---|---|---|
| `_zones` | `dict[str, Zone]` | Maps zone name to `Zone`. Gives instant lookup by name. |
| `_connections` | `dict[str, Connection]` | Maps `"a-b"` to `Connection`. Every connection is stored **twice**, under `"a-b"` and under `"b-a"`, pointing to the same object. This way the order of the names does not matter when querying. |
| `_neighbors` | `dict[str, list[str]]` | Adjacency list: zone name to the list of its neighbor names. |
| `_name_start_zone` | `str \| None` | Name of the start zone. `None` until it is added. |
| `_name_end_zone` | `str \| None` | Name of the end zone. `None` until it is added. |

Example: after adding the zones `hub` and `roof1` and the connection `hub-roof1`:

```
_zones       = {"hub": Zone, "roof1": Zone}
_connections = {"hub-roof1": C, "roof1-hub": C}   # same object C in both keys
_neighbors   = {"hub": ["roof1"], "roof1": ["hub"]}
```

#### Methods

- **`__init__()`**: creates all the structures empty.

- **`add_zone(new_zone)`**: adds a zone to the graph.
  1. Raises `ValueError` if the name already exists.
  2. Stores the zone in `_zones`.
  3. Creates an empty neighbor list for it in `_neighbors`.
  4. If the zone is marked as start or end, saves its name so it can be retrieved later with `start` / `end`.

- **`get_zone(name)`**: returns the `Zone` with that name. Raises `KeyError` with a clear message if it does not exist.

- **`get_all_zones()`**: returns a list with all the zones. Used by code that needs to iterate over the whole map (display, `--capacity-info`).

- **`add_connection(new_connection)`**: links two zones.
  1. Raises `ValueError` if any of the two zones does not exist.
  2. Raises `ValueError` if the connection already exists. Only `"a-b"` is checked, but since both `"a-b"` and `"b-a"` are stored, duplicates are detected in both directions.
  3. Stores the connection under both keys.
  4. Adds each zone to the other's neighbor list (the connection is bidirectional).

- **`get_connection(a, b)`**: returns the `Connection` between `a` and `b`, in any order. Raises `KeyError` if it does not exist. Used to read `max_link_capacity`.

- **`get_all_connections()`**: returns every connection **once**. Because the dictionary holds each connection twice, it keeps only the entries whose key equals the connection's own `name` (`"a-b"`) and discards the reversed ones (`"b-a"`).

- **`neighborhood(name, include_blocked=False)`**: returns the neighbors of a zone as `Zone` objects. By default it skips blocked zones, so the pathfinder never sees them. It turns the names stored in `_neighbors` into `Zone` objects by looking them up in `_zones`. Raises `KeyError` if the zone does not exist.

- **`start` and `end` (properties)**: return the start and end `Zone`. They are used without parentheses: `graph.start`. Raise `ValueError` if they were not defined.

---

### `parser.py`



#### Internal data structures


## Technical choices

### `@dataclass` vs. traditional classes

In `models.py`, Python's `@dataclass` is used on purpose for the data-heavy structures (`Zone`, `Connection`, `Drone`) instead of writing traditional classes.

**Traditional class approach:**

```python
class Zone:
    def __init__(self, name: str, x: int, y: int, max_drones: int = 1):
        self.name = name
        self.x = x
        self.y = y
        self.max_drones = max_drones

    def __repr__(self) -> str:
        return (
            f"Zone(name={self.name}, x={self.x}, "
            f"y={self.y}, max_drones={self.max_drones})"
        )
```

**`@dataclass` approach used in this project:**

```python
@dataclass
class Zone:
    name: str
    x: int
    y: int
    max_drones: int = 1
```

Why `@dataclass`: it removes boilerplate. From the type annotations it automatically generates `__init__`, `__repr__` and `__eq__`, so there is no repetitive `self.x = x` code.

Classes that hold internal state and behavior (such as `Graph`) are written as normal classes, because they need to control how their data is modified.


## References
- [`@property` in Python](https://ellibrodepython.com/decorador-property-python): a built-in decorator that turns a class method into an attribute.
- [`Enumerate` in Python](https://ellibrodepython.com/enumerate-python): Iterate with enumerate.
- [String partition()](https://www.geeksforgeeks.org/python/python-string-partition-method/): this method is particularly useful when parsing key-value pairs in a structured format.