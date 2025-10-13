from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pype.step import Step


class PypelineError(Exception):
    step_name: str
    input: Any
    original_exception: Exception

    def __init__(self, *, step: "Step", input: Any, original_exception: Exception) -> None:
        self.step_name = step.name
        self.input = input
        self.original_exception = original_exception

        message = (
            f"Pipeline execution failed at step '{self.step_name}'",
            f"Input that caused the error: {input!r}",
            f"Original error: {type(original_exception).__name__}: {original_exception}",
        )

        super().__init__("\n".join(message))


class UnreachableCodeReachedError(Exception):
    """
    Exception raised when the code reaches a point that should be logically unreachable.
    """

    def __init__(self) -> None:
        super().__init__("Unreachable code reached.")


class StepAlreadyHasNextError(Exception):
    """
    Exception raised when trying to add a next step to a step that already has one.
    """

    step_name: str
    current_next_name: str
    next_name: str

    def __init__(self, step_name: str, current_next_name: str, next_name: str) -> None:
        super().__init__(
            f"'{next_name}' cannot be set as next step for '{step_name}' because it already has "
            f"'{current_next_name}' as next step."
        )

        self.step_name = step_name
        self.current_next_name = current_next_name
        self.next_name = next_name
