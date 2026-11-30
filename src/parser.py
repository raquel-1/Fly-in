from src.graph import Graph
from src.models import Connection, Zone, ZoneType

class ParseError(Exception):
    """Error found while reading a map file"""

    def __init__(
        self, message: str, line_number: int | None = None
    ) -> None:
        if line_number is None:
            text = message
        else:
            text = f"Line {line_number}: {message}"
        super().__init__(text)


class MapParser:
    """read a map file and build the graph"""


'''
parser.py
ParseError(Exception): con el número de línea y la causa.
MapParser.parse(path) -> tuple[Graph, int]: abre el archivo con with open,
                        recorre línea a línea, ignora comentarios y líneas
                        vacías, y valida todo lo del apartado VII.4
                        (nb_drones primero, un solo start y un solo end,
                        nombres únicos, tipos válidos, capacidades positivas,
                        conexiones a zonas ya definidas, duplicados a-b/b-a,
                        metadata bien formada).
Métodos auxiliares privados: _parse_zone_line,
                            _parse_connection_line,
                            _parse_metadata.

No simula nada, solo construye el Graph o falla con un error claro.

'''
