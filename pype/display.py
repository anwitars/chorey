from dataclasses import dataclass
from typing import TYPE_CHECKING

from pype.utils import (
    MissingFeatureError,
    get_input_output_type_from_node,
    get_node_name,
)

if TYPE_CHECKING:
    from pype.node import Node


@dataclass(eq=False)
class _TableNode:
    name: str
    from_type: str
    to_type: str
    description: str


def print_table_from_node(node: "Node") -> None:
    try:
        from rich import box
        from rich.console import Console
        from rich.table import Table
    except ImportError as e:
        raise MissingFeatureError("display") from e

    table_nodes: list[_TableNode] = []

    current: "Node | None" = node
    while current is not None:
        input_type, output_type = get_input_output_type_from_node(current)

        table_nodes.append(
            _TableNode(
                name=get_node_name(current),
                from_type=input_type.__name__,
                to_type=output_type.__name__,
                description=current.description or "",
            )
        )

        current = current._previous

    table_nodes.reverse()

    table = Table(
        title="Processing Pipeline",
        box=box.ROUNDED,
    )
    table.add_column("Step", style="cyan", no_wrap=True)
    table.add_column("Name", style="magenta")
    table.add_column("Input -> Output", style="green")
    table.add_column("Description", style="yellow")

    for i, table_node in enumerate(table_nodes):
        table.add_row(
            str(i + 1),
            table_node.name,
            f"{table_node.from_type} -> {table_node.to_type}",
            table_node.description,
        )

    console = Console()
    console.print(table)
