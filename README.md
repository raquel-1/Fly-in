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
| `parser_errors.py` | Parsing errors: the list of causes (`ParseErrorType`) and the exception (`ParseError`) |
| `parser.py` | Reads a map file, validates it line by line and builds the `Graph` |
| `main.py` | Entry point: reads the map path from the command line and runs the program |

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
  2. Raises `ValueError` if it is a second start or a second end zone.
  3. Stores the zone in `_zones`.
  4. Creates an empty neighbor list for it in `_neighbors`.
  5. If the zone is marked as start or end, saves its name so it can be retrieved later with `start` / `end`.

- **`has_zone(name)`**: returns `True` if a zone with that name exists. Used by the parser to check names without `try/except`.

- **`get_zone(name)`**: returns the `Zone` with that name. Raises `KeyError` with a clear message if it does not exist.

- **`get_all_zones()`**: returns a list with all the zones. Used by code that needs to iterate over the whole map (display, `--capacity-info`).

- **`add_connection(new_connection)`**: links two zones.
  1. Raises `ValueError` if any of the two zones does not exist.
  2. Raises `ValueError` if both names are the same zone (`a-a`).
  3. Raises `ValueError` if the connection already exists. Only `"a-b"` is checked, but since both `"a-b"` and `"b-a"` are stored, duplicates are detected in both directions.
  4. Stores the connection under both keys.
  5. Adds each zone to the other's neighbor list (the connection is bidirectional).

- **`has_connection(a, b)`**: returns `True` if the connection exists, in any order (`a-b` or `b-a`).

- **`get_connection(a, b)`**: returns the `Connection` between `a` and `b`, in any order. Raises `KeyError` if it does not exist. Used to read `max_link_capacity`.

- **`get_all_connections()`**: returns every connection **once**. The dictionary holds each connection twice (under `"a-b"` and `"b-a"`), so it goes through all the values and only adds a connection to the result list if it is not already there.

- **`neighborhood(name, include_blocked=False)`**: returns the neighbors of a zone as `Zone` objects. By default it skips blocked zones, so the pathfinder never sees them. It turns the names stored in `_neighbors` into `Zone` objects by looking them up in `_zones`. Raises `KeyError` if the zone does not exist.

- **`start` and `end` (properties)**: return the start and end `Zone`. They are used without parentheses: `graph.start`. Raise `ValueError` if they were not defined.

---

### `parser_errors.py`

Everything related to parsing errors lives in this file, so `parser.py` only contains parsing logic.

#### `ParseErrorType` (Enum)

The list of every possible cause of a parsing error. The value of each member is the message shown to the user. Using an enum means every error has a fixed name (easy to test and compare) and all the messages are in one place.

| Member | Message |
|---|---|
| `FILE_ERROR` | cannot read map file |
| `EMPTY_FILE` | map file is empty |
| `NB_DRONES_NOT_FIRST` | first line must be 'nb_drones: <number>' |
| `INVALID_NB_DRONES` | nb_drones must be a positive integer |
| `DUPLICATE_NB_DRONES` | nb_drones defined more than once |
| `MISSING_COLON` | missing ':' after line type |
| `UNKNOWN_LINE_TYPE` | unknown line type |
| `INVALID_ZONE_FORMAT` | expected '<name> <x> <y> [metadata]' |
| `INVALID_ZONE_NAME` | zone name cannot contain '-' |
| `INVALID_COORDINATE` | coordinate must be an integer |
| `INVALID_ZONE_TYPE` | zone must be normal, blocked, restricted or priority |
| `INVALID_CAPACITY` | capacity must be a positive integer |
| `DUPLICATE_ZONE` | zone name already defined |
| `DUPLICATE_START` | more than one start_hub |
| `DUPLICATE_END` | more than one end_hub |
| `MISSING_START` | no start_hub defined |
| `MISSING_END` | no end_hub defined |
| `INVALID_CONNECTION_FORMAT` | expected '<zone1>-<zone2> [metadata]' |
| `UNKNOWN_ZONE` | connection uses an undefined zone |
| `SELF_CONNECTION` | a zone cannot connect to itself |
| `DUPLICATE_CONNECTION` | connection already defined |
| `INVALID_METADATA` | invalid metadata block |
| `UNKNOWN_METADATA_KEY` | unknown metadata key |
| `DUPLICATE_METADATA_KEY` | metadata key repeated |

#### `ParseError` (Exception)

The exception raised by the parser. It is built from three pieces:

| Argument | Type | Description |
|---|---|---|
| `error_type` | `ParseErrorType` | The cause of the error |
| `line_number` | `int \| None` | Line of the file where it happened. `None` when the error is about the whole file (e.g. no start zone) |
| `detail` | `str \| None` | Extra info, usually the wrong value |

With these pieces it builds the final message:

```
Line 6: zone must be normal, blocked, restricted or priority (lava)
^^^^^^  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^  ^^^^
line    error_type.value                                       detail
```

`error_type` and `line_number` are also saved as attributes, so code (or a test) can check *which* error happened without reading the text.

---

### `parser.py`

Reads a map file and builds the `Graph`. It does not simulate anything: it either returns a valid graph or stops at the **first** error with a `ParseError` that gives the line and the cause.

#### How it works

The file is read line by line. Each line is parsed **on its own**, but the parser keeps some **state** between lines, so it can check the rules that depend on previous lines (duplicates, `nb_drones` first, only one start...).

```
main_parser(path)
 |
 |- open the file with `with open` --fails--> FILE_ERROR
 |
 |- for each line (line_number = index + 1):
 |    _to_clean_line  -> remove "#..." and spaces; if empty -> skip
 |    _parse_line     -> look at the prefix before ':'
 |       |- "nb_drones"               -> _parse_nb_drones
 |       |- start_hub / end_hub / hub -> _parse_zone_line
 |       |- "connection"              -> _parse_connection_line
 |       |- anything else             -> UNKNOWN_LINE_TYPE
 |
 |- final checks: was there nb_drones? a start? an end?
 |
 |- return graph, nb_drones
```

There are two kinds of checks:
- **Local**: only need the current line (is `x` an integer? is the zone type valid? are the brackets closed?).
- **State**: need what was read before (does this name already exist? is there already a start zone? are the zones of this connection defined?).

The line number counts **every** line of the file, comments and blank lines included, so it matches the line shown in a text editor. The final checks have no line number because they are about the whole file.

#### Internal data structures

| Attribute | Type | Description |
|---|---|---|
| `_graph` | `Graph` | Graph being built, zone by zone and connection by connection |
| `_nb_drones` | `int \| None` | Number of drones. `None` until the `nb_drones` line is read |
| `_has_start` | `bool` | `True` once the start zone has been read |
| `_has_end` | `bool` | `True` once the end zone has been read |

Class constants:

| Constant | Value | Use |
|---|---|---|
| `ZONE_PREFIXES` | `("start_hub", "end_hub", "hub")` | Prefixes that define a zone |
| `ZONE_KEYS` | `("zone", "color", "max_drones")` | Metadata keys allowed on zones |
| `CONNECTION_KEYS` | `("max_link_capacity",)` | Metadata keys allowed on connections. The comma is needed: without it, it would be a string and not a tuple |

#### Methods

- **`main_parser(path)`**: public method. Opens the file, runs the loop above and the final checks, and returns `(graph, nb_drones)`.

- **`_parse_line(line, line_number)`**: splits the line on the first `:` into `prefix` and `content` and sends the content to the right method. It does not validate the content itself. It also checks that `nb_drones` is the first line: if `_nb_drones` is still `None` and the prefix is not `nb_drones`, it raises `NB_DRONES_NOT_FIRST`.

- **`_parse_nb_drones(content, line_number)`**: checks that `nb_drones` was not defined before and that the value is a positive integer, then saves it.

- **`_parse_zone_line(pre, content, line_number)`**: for `start_hub`, `end_hub` and `hub` lines.
  1. Separates the body from the metadata (`_to_split_metadata`).
  2. The body must have exactly 3 parts: `name x y`.
  3. The name cannot contain `-` and cannot already exist.
  4. Only one start and one end zone are allowed.
  5. Converts `x` and `y` to integers (negative values are valid).
  6. Reads the metadata and applies the default values: `zone=normal`, `color=None`, `max_drones=1`.
  7. On the start and end zones, `max_drones` is **ignored** (even if it is `0` or negative) and set to `nb_drones`, because these zones have no capacity limit: all drones must fit there.
  8. Creates the `Zone` and adds it to the graph.

- **`_parse_connection_line(content, line_number)`**: for `connection` lines.
  1. Separates the body from the metadata.
  2. The body must be exactly `zone1-zone2`: two non empty names and no spaces.
  3. A zone cannot be connected to itself.
  4. Both zones must be defined **before** the connection.
  5. The connection cannot already exist (`a-b` and `b-a` are the same).
  6. Reads `max_link_capacity` (default `1`), creates the `Connection` and adds it to the graph.

- **`_to_split_metadata(content, line_number)`**: separates the body of a line from the text inside the brackets. It only accepts one `[` and one `]`, and the `]` must be the last character.

  ```
  'roof1 3 4 [zone=x color=red]' -> ('roof1 3 4', 'zone=x color=red')
  'hub-roof1'                    -> ('hub-roof1', None)
  ```

- **`_to_parse_metadata(metadata, allowed_keys, line_number)`**: turns the text inside the brackets into a dictionary. Each token is split with `partition("=")`. It only checks the **syntax** and the **keys** (every token must be `key=value`, the key must be allowed for that kind of line and cannot be repeated). The **values** are checked later by the converters. Since the result is a dictionary, the order of the tags does not matter.

  ```
  'zone=restricted color=red' -> {'zone': 'restricted', 'color': 'red'}
  ```

- **Converters**: each one turns a text from the file into a value, or raises a `ParseError` with the right cause. This keeps the `try/except` blocks out of the parse methods.

  | Method | Converts | Error |
  |---|---|---|
  | `_to_clean_line(raw_line)` | Removes the comment (`#...`) and the spaces around the line | none |
  | `_to_int(value, line_number)` | Coordinate text to `int` | `INVALID_COORDINATE` |
  | `_to_positive_capacity(value, line_number)` | Capacity text to `int` greater than 0. It does **not** turn negative numbers into positive ones: `0` or negative values are an error | `INVALID_CAPACITY` |
  | `_to_zone_type(value, line_number)` | Zone type text to `ZoneType` (`"restricted"` -> `ZoneType.RESTRICTED`). Without this conversion, comparisons such as `zone_type == ZoneType.BLOCKED` would always be `False` | `INVALID_ZONE_TYPE` |

#### Decisions not defined by the subject

| Case | Decision |
|---|---|
| Comment at the end of a line (`hub: a 1 1 # text`) | Allowed, everything after `#` is ignored |
| Unknown metadata key (`colour=red`) | Error |
| Repeated metadata key (`color=red color=blue`) | Error |
| Empty brackets (`[]`) | Allowed, same as no metadata |
| Connection from a zone to itself (`a-a`) | Error |
| `nb_drones` defined twice | Error |
| Negative coordinates | Allowed, they are integers |
| No path between start and end | **Not** a parsing error (as the subject says); it is detected later by the pathfinder |

---

### `main.py`

Entry point of the program. For now it only runs the parser and prints what it read, so maps can be tested.

1. Reads the map path from the command line (`sys.argv`). If it is missing, prints the usage and exits.
2. Calls `MapParser().main_parser(path)` inside a `try/except ParseError`.
3. If there is an error, prints `Error: <message>` and exits with code `1`.
4. If the map is valid, prints the number of drones, the start and end zones, every zone (coordinates, type, color, capacity) and every connection (capacity).

```
$ python3 main.py maps_errors/valid_edge/02_comments_and_spaces.txt
Map OK: maps_errors/valid_edge/02_comments_and_spaces.txt
Drones: 2
Start: start
End: goal
Zones:
  start (0, 0) type=normal color=green max_drones=2
  goal (-2, -3) type=normal color=red max_drones=2
Connections:
  start-goal capacity=2
```

```
$ python3 main.py maps_errors/errors/11_zone_bad_type.txt
Error: Line 4: zone must be normal, blocked, restricted or priority (lava)
```

#### Testing the parser

Test maps are in `maps_errors/`:
- `maps_errors/errors/`: 28 invalid maps, at least one for each `ParseErrorType`. The file name says which error is expected.
- `maps_errors/valid_edge/`: 3 valid maps with edge cases that must **not** give an error (capacity ignored on start/end, comments and extra spaces, a map with no path).

Run from the root of the repository:

```bash
# 1. official maps: all must print "Map OK"
for f in maps/*/*.txt; do echo "== $f"; python3 main.py "$f" | head -1; done

# 2. invalid maps: all must print "Error: ..." matching the file name
for f in maps_errors/errors/*.txt; do echo "== $f"; python3 main.py "$f"; done

# 3. valid edge cases: all must print "Map OK"
for f in maps_errors/valid_edge/*.txt; do echo "== $f"; python3 main.py "$f" | head -1; done

# 4. missing file and missing argument
python3 main.py maps/nope.txt
python3 main.py

# 5. lint
flake8 . && mypy . --strict
```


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