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
