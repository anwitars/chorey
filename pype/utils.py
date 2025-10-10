from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pype.node import Node


def get_node_name(node: "Node") -> str:
    return getattr(node.func, "__name__", repr(node.func))
