from types import NoneType
from typing import TYPE_CHECKING, Any, TypeVar, get_args, get_origin

from pype._types import StepFunc
from pype.context import PypelineContext

if TYPE_CHECKING:
    from pype.step import Step

Input = TypeVar("Input")
Output = TypeVar("Output")


def get_step_func_name(func: "StepFunc") -> str:
    return getattr(func, "__name__", repr(func))


def get_input_output_type_from_step(
    step: "Step[Input, Output, Any]",
) -> tuple[type[Input], type[Output]]:
    from inspect import signature

    func_name = get_step_func_name(step.func)
    sig = signature(step.func)

    input_parameter = tuple(sig.parameters.values())[0] if sig.parameters else None
    if input_parameter is None or input_parameter.annotation is sig.empty:
        raise TypeError(f"Function {func_name} must have a type-annotated first parameter")

    output_type = sig.return_annotation
    if output_type is sig.empty:
        raise TypeError(f"Function {func_name} must have a return type annotation")

    return input_parameter.annotation, output_type


class MissingFeatureError(Exception):
    """
    Exception raised when a required feature is missing.
    """

    def __init__(self, feature: str) -> None:
        super().__init__(f"Missing required feature for pype: {feature}")  # pragma: no cover


def get_type_name_for_display(ty: type) -> str:
    """
    Get a user-friendly name for a type, suitable for display in the pipeline visualization.
    """

    # unwrap PypelineContext's data type for display purposes, as context does not matter
    # in the visualization
    if get_origin(ty) is PypelineContext:
        ty, _ = get_args(ty)

    if args := get_args(ty):
        origin = get_origin(ty)
        if origin is not None:
            arg_names = ", ".join(get_type_name_for_display(arg) for arg in args)
            return f"{get_type_name_for_display(origin)}[{arg_names}]"
    elif ty is NoneType:
        return "None"

    if hasattr(ty, "__name__"):
        return ty.__name__

    return str(ty)  # pragma: no cover
