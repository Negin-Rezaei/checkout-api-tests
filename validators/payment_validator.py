"""Checks a payment methods response against the contract and rules R1 to R7.

Every problem names the rule, the method or option, and the actual value.
Problems with no rule number of their own are reported as SCHEMA.
"""

from dataclasses import dataclass
from typing import Any

from apis.payment_api import PaymentResponse

METHOD_FIELDS = {"id": int, "type": str, "title": str, "is_clickable": bool}
OPTION_FIELDS = {
    "source_id": int,
    "title": str,
    "credit": int,
    "is_active": bool,
    "is_default": bool,
    "price_type": str,
}
METHOD_TYPES = ("online", "wallet", "bnpl")
PRICE_TYPES = ("CASH_PRICE", "CREDIT_PRICE")


@dataclass
class Violation:
    rule: str
    target: str
    expected: str
    actual: Any

    def __str__(self):
        return f"[{self.rule}] {self.target}: expected {self.expected}, actual: {self.actual!r}"


class UnsuccessfulResponseError(AssertionError):
    """The API did not answer successfully, so the rules were not checked."""


# --- S8: stop early when the response is not successful ---


def ensure_successful(response: PaymentResponse):
    body_status = response.body.get("status") if isinstance(response.body, dict) else None
    if response.http_status == 200 and body_status == 200:
        return
    raise UnsuccessfulResponseError(
        "Payment API response was not successful\n"
        f"  request:     {response.method} {response.url}\n"
        f"  HTTP status: {response.http_status} (expected 200)\n"
        f"  body.status: {body_status!r} (expected 200)\n"
        f"  body:        {response.text}"
    )


# --- R2 and R5: questions about one method or one option ---


def is_method_selectable(method: dict) -> bool:
    """R2: a method is selectable only when is_clickable is true."""
    return method.get("is_clickable") is True


def is_option_eligible(option: dict) -> bool:
    """R5: an option is eligible only when it is active and has credit."""
    credit = option.get("credit")
    return option.get("is_active") is True and _has_type(credit, int) and credit > 0


# --- R1, R3, R4, R6, R7 and data types: problems in the response ---


def find_violations(body: dict) -> list[Violation]:
    """Return every problem found; an empty list means the body is valid."""
    methods = body.get("payment_methods")
    if not isinstance(methods, list):
        return [Violation("R1", "payment_methods", "an array", methods)]

    violations = []
    for index, method in enumerate(methods):
        violations += _check_method(method, f"payment_methods[{index}]")
    return violations


def _check_method(method: Any, path: str) -> list[Violation]:
    if not isinstance(method, dict):
        return [Violation("R1", path, "an object", method)]

    method_type = method.get("type")
    target = f"{path} ({method_type or 'unknown type'})"
    violations = _check_fields(method, METHOD_FIELDS, target, missing_rule="R1")

    if isinstance(method_type, str) and method_type not in METHOD_TYPES:
        violations.append(Violation("SCHEMA", f"{target}.type", f"one of {METHOD_TYPES}", method_type))
    if "description" in method and not isinstance(method["description"], str):
        violations.append(Violation("SCHEMA", f"{target}.description", "str", method["description"]))
    if method_type in ("wallet", "bnpl") and not _has_type(method.get("source_id"), int):
        violations.append(Violation("R3", f"{target}.source_id", "int", method.get("source_id", "missing")))
    if method_type == "bnpl":
        violations += _check_options(method, target)
    return violations


def _check_options(method: dict, target: str) -> list[Violation]:
    options = method.get("options", "missing")
    if not isinstance(options, list):
        return [Violation("R4", f"{target}.options", "an array", options)]
    if not options and is_method_selectable(method):
        return [Violation("R4", f"{target}.options", "at least one option for a selectable method", options)]

    violations = []
    for index, option in enumerate(options):
        violations += _check_option(option, f"{target}.options[{index}]")

    eligible = [o for o in options if isinstance(o, dict) and is_option_eligible(o)]
    defaults = [o.get("source_id") for o in eligible if o.get("is_default") is True]
    if eligible and len(defaults) != 1:
        violations.append(
            Violation(
                "R6",
                f"{target}.options",
                "exactly one eligible option with is_default = true",
                f"{len(defaults)} defaults, source_id: {defaults}",
            )
        )
    return violations


def _check_option(option: Any, path: str) -> list[Violation]:
    if not isinstance(option, dict):
        return [Violation("SCHEMA", path, "an object", option)]

    target = f"{path} ({option.get('title', 'no title')})"
    violations = _check_fields(option, OPTION_FIELDS, target, missing_rule="SCHEMA")
    price_type = option.get("price_type")
    if isinstance(price_type, str) and price_type not in PRICE_TYPES:
        violations.append(Violation("R7", f"{target}.price_type", f"one of {PRICE_TYPES}", price_type))
    return violations


def _check_fields(item: dict, fields: dict, target: str, missing_rule: str) -> list[Violation]:
    violations = []
    for name, expected_type in fields.items():
        if name not in item:
            violations.append(Violation(missing_rule, f"{target}.{name}", "a required field", "missing"))
        elif not _has_type(item[name], expected_type):
            violations.append(Violation("SCHEMA", f"{target}.{name}", expected_type.__name__, item[name]))
    return violations


def _has_type(value: Any, expected_type: type) -> bool:
    """Exact type match, because Python also counts True and False as int."""
    return type(value) is expected_type
