"""Test JSON Patch validation and conversion"""

from typing import Any

import pytest
from pydantic import ValidationError

from ..json_patch import JSONPatchOperation, convert_json_patch


@pytest.mark.parametrize(
    argnames="op",
    argvalues=["add", "replace", "test"],
)
@pytest.mark.parametrize(
    argnames="value",
    argvalues=[False, 0, "", [], {}, None],
    ids=["false", "zero", "empty-string", "empty-list", "empty-dict", "null"],
)
def test_convert_json_patch_preserves_falsy_values(op: str, value: Any) -> None:
    """convert_json_patch preserves falsy and null values rather than dropping the value key."""
    operation = JSONPatchOperation.model_validate(
        {"op": op, "path": "/active", "value": value}
    )
    assert convert_json_patch([operation]) == [
        {"op": op, "path": "/active", "value": value}
    ]


@pytest.mark.parametrize(
    argnames="payload,expected",
    argvalues=[
        (
            {"op": "remove", "path": "/active"},
            {"op": "remove", "path": "/active"},
        ),
        (
            {"op": "move", "from": "/name/0", "path": "/name/1"},
            {"op": "move", "from": "/name/0", "path": "/name/1"},
        ),
        (
            {"op": "copy", "from": "/name/0", "path": "/name/1"},
            {"op": "copy", "from": "/name/0", "path": "/name/1"},
        ),
    ],
    ids=["remove", "move", "copy"],
)
def test_json_patch_ops_without_value(
    payload: dict[str, Any], expected: dict[str, Any]
) -> None:
    """remove, move, and copy operations validate without a value field."""
    operation = JSONPatchOperation(**payload)
    assert convert_json_patch([operation]) == [expected]


@pytest.mark.parametrize(
    argnames="payload",
    argvalues=[
        {"op": "add", "path": "/active"},
        {"op": "replace", "path": "/active"},
        {"op": "test", "path": "/active"},
        {"op": "remove", "path": "/active", "value": False},
        {"op": "move", "from": "/name/0", "path": "/name/1", "value": False},
        {"op": "copy", "from": "/name/0", "path": "/name/1", "value": False},
        {"op": "remove", "path": "/active", "value": None},
        {"op": "move", "from": None, "path": "/name/1"},
        {"op": "copy", "from": None, "path": "/name/1"},
    ],
    ids=[
        "add-missing-value",
        "replace-missing-value",
        "test-missing-value",
        "remove-extra-value",
        "move-extra-value",
        "copy-extra-value",
        "remove-extra-null-value",
        "move-null-from",
        "copy-null-from",
    ],
)
def test_json_patch_invalid_value_presence(payload: dict[str, Any]) -> None:
    """Operations still reject missing required values or unexpected values."""
    with pytest.raises(ValidationError):
        JSONPatchOperation(**payload)
