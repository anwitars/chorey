import asyncio
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Final, Self, TypeVar

from pype._types import Feeder, FirstInput, Input, Output, StepFunc
from pype.error import PypelineError, UnreachableCodeReachedError
from pype.mixins import BranchableMixin, NextableMixin, RoutableMixin
from pype.utils import get_step_func_name

R = TypeVar("R")

OnFailureFunc = Callable[[Input, Exception], None | Awaitable[None]]
"""
Callback function to be called when the step fails.
Takes the input that caused the failure and the exception as arguments.
Must return None as it is only for side effects (e.g., logging).
"""


# TODO: use pydantic to validate invalid configuration
# it would be safe to use, as validation occurs only at setup time
@dataclass
class FailureConfig:
    max_attempts: int = 1
    delay_seconds: float = 0.0
    on_failure: OnFailureFunc | None = None


@dataclass
class Step(
    RoutableMixin[FirstInput, Input, Output],
    BranchableMixin[FirstInput, Input, Output],
    NextableMixin[FirstInput, Input, Output],
    Feeder[FirstInput, Input, Output],
):
    """
    Represents a step in a processing pipeline that mutates the data it receives.
    Each step is linked to its previous one to allow chaining of operations.

    Note:
        The reason why backward linkage is used is to ensure that the first input type is preserved
        throughout the chain of steps.
    """

    func: Final[StepFunc[Input, Output]]
    """ The function that the step will execute. """

    name: Final[str]
    """ The name of the step, either given or derived from the function name. """

    description: Final[str | None] = None
    """
    An optional description of what the step does. Will be displayed in the graph output.
    """

    failure_config: FailureConfig | None = field(default=None, init=False)
    """
    Configuration for handling failures in the step.
    """

    _previous: "Feeder[FirstInput, Input, Any] | None" = field(default=None, init=False)
    """
    A reference to the previous step in the chain. None if this is the first step.
    """

    async def __call__(self, input: Input) -> Output:
        """
        Calls the step's function with the given input and returns the output.
        """

        failure_config = self.failure_config or FailureConfig()

        for attempt in range(1, failure_config.max_attempts + 1):
            try:
                return await self.func(input)
            except Exception as e:
                if attempt == failure_config.max_attempts:
                    if failure_config.on_failure is not None:
                        if asyncio.iscoroutinefunction(failure_config.on_failure):
                            await failure_config.on_failure(input, e)
                        else:
                            failure_config.on_failure(input, e)

                    raise PypelineError(step=self, original_exception=e, input=input) from e
                else:
                    if failure_config.delay_seconds > 0:
                        await asyncio.sleep(failure_config.delay_seconds)

        raise UnreachableCodeReachedError()

    async def feed(self, input: FirstInput) -> Output:
        """
        Feeds the input through the chain of steps, starting from the first step to the current one.
        """

        if self._previous is not None:
            intermediate = await self._previous.feed(input)
            return await self(intermediate)
        else:
            return await self(input)  # type: ignore

    def retry(
        self,
        max_attempts: int = 3,
        delay_seconds: float = 1.0,
    ) -> Self:
        failure_config = self.failure_config or FailureConfig()
        failure_config.max_attempts = max_attempts
        failure_config.delay_seconds = delay_seconds
        self.failure_config = failure_config
        return self

    def on_failure_do(
        self,
        func: OnFailureFunc,
    ) -> Self:
        """
        Sets a callback function to be called if the step fails.
        The function takes the input that caused the failure and the exception as arguments.
        """

        failure_config = self.failure_config or FailureConfig()
        failure_config.on_failure = func
        self.failure_config = failure_config
        return self


def step(
    func: StepFunc[Input, Output],
    /,
    *,
    description: str | None = None,
    name: str | None = None,
) -> Step[Input, Input, Output]:
    """
    Sets up the initial step in the processing pipeline.
    """

    return Step(func, description=description, name=name or get_step_func_name(func))
