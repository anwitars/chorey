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
class _NodeDesc:
    name: str
    from_type: str
    to_type: str
    description: str


def _get_node_chain(node: "Node") -> list[_NodeDesc]:
    chain: list[_NodeDesc] = []

    current: "Node | None" = node
    while current is not None:
        input_type, output_type = get_input_output_type_from_node(current)

        chain.append(
            _NodeDesc(
                name=get_node_name(current),
                from_type=input_type.__name__,
                to_type=output_type.__name__,
                description=current.description or "",
            )
        )

        current = current._previous

    chain.reverse()
    return chain


def print_table_from_node(node: "Node") -> None:
    try:
        from rich import box
        from rich.console import Console
        from rich.table import Table
    except ImportError as e:
        raise MissingFeatureError("display") from e

    table_nodes: list[_NodeDesc] = _get_node_chain(node)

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


def node_to_mermaid(node: "Node") -> str:
    lines = ["flowchart TD"]

    mermaid_nodes: list[_NodeDesc] = _get_node_chain(node)

    for i, mermaid_node in enumerate(mermaid_nodes):
        node_id = f"node{i+1}"
        current_label = f"<b>{mermaid_node.name}</b>"

        if mermaid_node.description:
            current_label += f"<br/><sub>{mermaid_node.description}</sub>"

        if i == 0:
            lines.append(
                f"    Input[Input] -->|{mermaid_node.from_type}| {node_id}[{current_label}]"
            )

        inbetween_label = mermaid_node.to_type

        has_next = i < len(mermaid_nodes) - 1
        if has_next:
            next_label = mermaid_nodes[i + 1].name
            next_node_id = f"node{i+2}"
        else:
            next_label = "Output"
            next_node_id = "Output"

        lines.append(
            f"    {node_id} -->|{inbetween_label}| {next_node_id}[{next_label}]"
        )

    return "\n".join(lines)
