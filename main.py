import sys
from src.parser import MapParser
from src.parser_errors import ParseError


def main() -> None:
    """Read the map path from the command line and parse it

    Usage: python3 main.py <map_file>
    Prints the parsed zones and connections, or a clear error
    message (with line and cause) and exits with code 1
    """
    if len(sys.argv) != 2:
        print("Usage: python3 main.py <map_file>")
        sys.exit(1)

    map_path = sys.argv[1]

    try:
        graph, nb_drones = MapParser().main_parser(map_path)
    except ParseError as error:
        print(f"Error: {error}")
        sys.exit(1)

    print(f"Map OK: {map_path}")
    print(f"Drones: {nb_drones}")
    print(f"Start: {graph.start.name}")
    print(f"End: {graph.end.name}")

    print("Zones:")
    for zone in graph.get_all_zones():
        print(
            f"  {zone.name} ({zone.x}, {zone.y}) "
            f"type={zone.zone_type.value} "
            f"color={zone.color} "
            f"max_drones={zone.max_drones}"
        )

    print("Conections:")
    for connection in graph.get_all_connections():
        print(
            f"  {connection.name} "
            f"capacity={connection.max_link_capacity}"
        )


if __name__ == "__main__":
    main()
