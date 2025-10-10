from dataclasses import dataclass, field
from typing import Any, Final, Generic, Protocol, TypeVar

from pype.error import PypelineError

Input = TypeVar("Input", contravariant=True)
Output = TypeVar("Output", covariant=True)
FirstInput = TypeVar("FirstInput", contravariant=True)

T = TypeVar("T")
R = TypeVar("R")


class NodeFunc(Protocol[Input, Output]):
    """
    Describes a function that takes an input of type `Input` and returns an output of type `Output`.
    """

    def __call__(self, input: Input) -> Output: ...


@dataclass
class Node(Generic[Input, Output, FirstInput]):
    """
    Represents a node in a processing pipeline that mutates the data it receives.
    Each node is linked to its previous one to allow chaining of operations.

    Note:
        The reason why backward linkage is used is to ensure that the first input type is preserved
        throughout the chain of nodes.
    """

    func: Final[NodeFunc[Input, Output]]
    _previous: "Node[Any, Input, FirstInput] | None" = field(default=None, init=False)

    _input_type: type[Input] = field(init=False, repr=False)
    _output_type: type[Output] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        from inspect import signature

        sig = signature(self.func)

        input_parameter = sig.parameters.get("input", None)
        if input_parameter is None or input_parameter.annotation is sig.empty:
            raise TypeError(
                f"Function {self.func} must have a type-annotated 'input' parameter"
            )

        output_type = sig.return_annotation
        if output_type is sig.empty:
            raise TypeError(f"Function {self.func} must have a return type annotation")

        self._input_type = input_parameter.annotation
        self._output_type = output_type

    def __call__(self, input: Input) -> Output:
        """
        Calls the node's function with the given input and returns the output.
        """

        try:
            return self.func(input)
        except Exception as e:
            raise PypelineError(node=self, original_exception=e, input=input) from e

    def feed(self, input: FirstInput) -> Output:
        """
        Feeds the input through the chain of nodes, starting from the first node to the current one.
        """

        if self._previous is not None:
            intermediate = self._previous.feed(input)
            return self(intermediate)
        else:
            return self(input)  # type: ignore

    def next(self, func: NodeFunc[Output, R]) -> "Node[Output, R, FirstInput]":
        """
        Chains a new node to the current one, creating a new node that takes the output of the current node
        as its input.
        """

        next_node = Node(func)
        next_node._previous = self
        return next_node


def node(func: NodeFunc[Input, Output]) -> Node[Input, Output, Input]:
    """
    Sets up the initial node in the processing pipeline.
    """

    return Node(func)
