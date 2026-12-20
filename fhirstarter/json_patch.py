import re
from collections.abc import Iterable, MutableSequence
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator
from pydantic_core import InitErrorDetails

_PATH_PATTERN = re.compile(r"^\/(?:[^/]+\/)*[^/]+$")


class JSONPatchOperation(BaseModel):
    """
    JSON Patch operation Pydantic model (https://datatracker.ietf.org/doc/html/rfc6902).
    """

    op: Literal["add", "remove", "replace", "move", "copy", "test"]
    from_: str | None = Field(default=None, alias="from")
    path: str
    value: Any | None = None

    model_config = {
        "extra": "forbid",
        "json_schema_extra": {
            "examples": [
                {
                    "op": "add",
                    "path": "/text",
                    "value": {
                        "status": "empty",
                        "div": (
                            '<div xmlns="http://www.w3.org/1999/xhtml">'
                            "No human-readable text provided in this case</div>"
                        ),
                    },
                }
            ]
        },
    }

    @field_validator("from_", "path")
    @classmethod
    def validate_json_pointers(cls, json_pointer: str) -> str:
        """Ensure that the from and path fields contain valid JSON Pointers."""
        if not re.fullmatch(_PATH_PATTERN, json_pointer):
            raise ValueError("invalid JSON Pointer")
        return json_pointer

    @model_validator(mode="after")
    def validate_structure(self) -> "JSONPatchOperation":
        """
        Ensure that this operation has the correct fields based on the operation type (e.g. add,
        replace, etc.)
        """
        errors: list[InitErrorDetails] = []

        for field, alias, required_by in (
            ("from_", "from", ("move", "copy")),
            ("value", "value", ("add", "replace", "test")),
        ):
            self._check_extra_field(field, alias, required_by, errors)
            self._check_missing_field(field, alias, required_by, errors)

        if errors:
            raise ValidationError.from_exception_data(title="", line_errors=errors)

        return self

    def _check_extra_field(
        self,
        field: str,
        alias: str,
        required_by: Iterable[str],
        errors: MutableSequence[InitErrorDetails],
    ) -> None:
        if field in self.model_fields_set and self.op not in required_by:
            errors.append(
                InitErrorDetails(
                    type="extra_forbidden", loc=(alias,), input=getattr(self, field)
                )
            )

    def _check_missing_field(
        self,
        field: str,
        alias: str,
        required_by: Iterable[str],
        errors: MutableSequence[InitErrorDetails],
    ) -> None:
        if field not in self.model_fields_set and self.op in required_by:
            errors.append(InitErrorDetails(type="missing", loc=(alias,), input=None))


JSONPatch = list[JSONPatchOperation]


def convert_json_patch(json_patch: JSONPatch) -> list[dict[str, Any]]:
    """
    Convert the JSON Patch object to a list of dicts.

    Fields are converted as provided, including null values, and the "from_" key is renamed to
    "from".
    """
    return [op.model_dump(by_alias=True, exclude_unset=True) for op in json_patch]
