from typing import TYPE_CHECKING, Any, Callable, TypeVar, overload

from pype._types import Feeder, FirstInput, Input, Output

if TYPE_CHECKING:
    from pype._types import StepFunc
    from pype.branch import Branch
    from pype.route import Route
    from pype.step import Step

_A = TypeVar("_A")
_B = TypeVar("_B")
_C = TypeVar("_C")
_D = TypeVar("_D")
_E = TypeVar("_E")
_T = TypeVar("_T")
_R = TypeVar("_R")


class BranchableMixin(Feeder[FirstInput, Input, Output]):
    @overload
    def branch(
        self,
        a: "Step[Output, Any, _A]",
    ) -> "Branch[FirstInput, Output, _A]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, _A]",
        b: "Step[Output, Any, _B]",
    ) -> "Branch[FirstInput, Output, _A, _B]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, _A]",
        b: "Step[Output, Any, _B]",
        c: "Step[Output, Any, _C]",
    ) -> "Branch[FirstInput, Output, _A, _B, _C]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, _A]",
        b: "Step[Output, Any, _B]",
        c: "Step[Output, Any, _C]",
        d: "Step[Output, Any, _D]",
    ) -> "Branch[FirstInput, Output, _A, _B, _C, _D]": ...

    @overload
    def branch(
        self,
        a: "Step[Output, Any, _A]",
        b: "Step[Output, Any, _B]",
        c: "Step[Output, Any, _C]",
        d: "Step[Output, Any, _D]",
        e: "Step[Output, Any, _E]",
    ) -> "Branch[FirstInput, Output, _A, _B, _C, _D, _E]": ...

    def branch(self, *args: "Step"):  # type: ignore
        from pype.branch import Branch

        branch = Branch(steps=list(args))
        branch._previous = self
        return branch


class RoutableMixin(Feeder[FirstInput, Input, Output]):
    def route(
        self,
        *choices: "Step[Output, Any, _T]",
        selector: Callable[[Output], int],
    ) -> "Route[FirstInput, Output, _T]":
        from pype.route import Route

        route = Route(choices=list(choices), selector=selector)
        route._previous = self
        return route


class NextableMixin(Feeder[FirstInput, Input, Output]):
    def next(
        self,
        func: "StepFunc[Output, _R]",
        /,
        *,
        description: str | None = None,
        name: str | None = None,
    ) -> "Step[FirstInput, Output, _R]":
        from pype.step import step

        next_step = step(func, description=description, name=name)
        next_step._previous = self
        return next_step
