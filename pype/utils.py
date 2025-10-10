from typing import TYPE_CHECKING, Any, TypeVar

if TYPE_CHECKING:
    from pype.node import Node, NodeFunc

Input = TypeVar("Input")
Output = TypeVar("Output")


def get_node_func_name(func: "NodeFunc") -> str:
    return getattr(func, "__name__", repr(func))


def get_node_name(node: "Node") -> str:
    return get_node_func_name(node.func)


def get_input_output_type_from_node(
    node: "Node[Input, Output, Any]",
) -> tuple[type[Input], type[Output]]:
    from inspect import signature

    func_name = get_node_func_name(node.func)
    sig = signature(node.func)

    input_parameter = sig.parameters.get("input", None)
    if input_parameter is None or input_parameter.annotation is sig.empty:
        raise TypeError(
            f"Function {func_name} must have a type-annotated 'input' parameter"
        )

    output_type = sig.return_annotation
    if output_type is sig.empty:
        raise TypeError(f"Function {func_name} must have a return type annotation")

    return input_parameter.annotation, output_type


class MissingFeatureError(Exception):
    """
    Exception raised when a required feature is missing.
    """

    def __init__(self, feature: str) -> None:
        super().__init__(f"Missing required feature for pype: {feature}")
