from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pype.node import Node


class PypelineError(Exception):
    node_name: str
    input: Any
    original_exception: Exception

    def __init__(self, *, node: "Node", input: Any, original_exception: Exception) -> None:
        self.node_name = node.name
        self.input = input
        self.original_exception = original_exception

        message = (
            f"Pipeline execution failed at node '{self.node_name}'",
            f"Input that caused the error: {input!r}",
            f"Original error: {type(original_exception).__name__}: {original_exception}",
        )

        super().__init__("\n".join(message))


class NodeAlreadyHasNextError(Exception):
    """
    Exception raised when trying to add a next node to a node that already has one.
    """

    node_name: str
    current_next_name: str
    next_name: str

    def __init__(self, node_name: str, current_next_name: str, next_name: str) -> None:
        super().__init__(
            f"'{next_name}' cannot be set as next node for '{node_name}' because it already has "
            f"'{current_next_name}' as next node."
        )

        self.node_name = node_name
        self.current_next_name = current_next_name
        self.next_name = next_name
