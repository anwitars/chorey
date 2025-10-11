from typing import Generic, TypeVar

from pype.context import PypelineContext
from pype.utils import get_type_name_for_display

T = TypeVar("T")


def test_get_name_from_type():
    class CustomClass:
        pass

    class CustomGenericClass(Generic[T]):
        pass

    assert get_type_name_for_display(int) == "int"
    assert get_type_name_for_display(CustomClass) == "CustomClass"
    assert get_type_name_for_display(list[int]) == "list[int]"
    assert get_type_name_for_display(list[CustomGenericClass[int]]) == "list[CustomGenericClass[int]]"
    assert get_type_name_for_display(type(None)) == "None"

    # it should only unwrap the data type of PypelineContext
    assert get_type_name_for_display(PypelineContext[CustomClass, None]) == "CustomClass"
