"""Step definitions: they connect each sentence in the feature file to code."""

import json
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from validators.payment_validator import (
    UnsuccessfulResponseError,
    ensure_successful,
    find_violations,
    is_method_selectable,
    is_option_eligible,
)

scenarios("payment_methods.feature")

SCENARIOS_FILE = Path(__file__).resolve().parent.parent / "testdata" / "scenarios.json"
SCENARIOS = json.loads(SCENARIOS_FILE.read_text(encoding="utf-8"))

# Each customer description in the feature file points to one prepared response.
CUSTOMERS = {
    "who can use every payment method": "s1_happy_path",
    "whose credit payment is blocked": "s2_bnpl_blocked",
    "who has no credit left for 3 installments": "s3_zero_credit",
    "whose 3 installments plan is inactive": "s4_inactive_option",
    "who is offered two default installment plans": "s5_multiple_defaults",
    "whose first payment method has no type": "s6_missing_type",
    "whose first payment method has no title": "s6_missing_title",
    "whose first payment method has text in its number and true/false fields": "s7_wrong_types",
    "for whom the payment service fails": "s8_http_500",
    "for whom the payment service reports a failure inside a normal answer": "s8_body_status_failed",
}


# --- Given ---


@given(parsers.parse("a customer {description}"), target_fixture="cell_number")
def customer(description):
    if description not in CUSTOMERS:
        pytest.fail(f"No test data for the customer '{description}'")
    return SCENARIOS[CUSTOMERS[description]]["cell_number"]


# --- When ---


@when("the customer opens the checkout payment options", target_fixture="response")
def open_payment_options(payment_api, cell_number):
    return payment_api.get_payment_methods(cell_number)


# --- Then: the whole response ---


@then("the payment options follow every business rule")
def follows_every_rule(response):
    ensure_successful(response)
    violations = find_violations(response.body)
    assert not violations, "Expected no problems, but found:\n" + "\n".join(map(str, violations))


@then("the check reports exactly these problems:")
def reports_problems(response, datatable):
    ensure_successful(response)
    violations = find_violations(response.body)
    expected = sorted(tuple(row) for row in datatable[1:])  # Row 0 is the table header
    actual = sorted((v.rule, v.target.rsplit(".", 1)[-1]) for v in violations)
    assert actual == expected, (
        f"Expected problems (rule, field): {expected}\n"
        f"Actual problems:\n" + "\n".join(map(str, violations))
    )


@then("the check stops early with clear debug information")
def stops_early(response):
    with pytest.raises(UnsuccessfulResponseError) as error:
        ensure_successful(response)
    message = str(error.value)
    for detail in (response.url, "HTTP status", "body.status"):
        assert detail in message, f"The error message does not mention '{detail}':\n{message}"


# --- Then: one payment method ---


@then(parsers.parse('the "{method_type}" method is selectable'))
def method_selectable(response, method_type):
    assert is_method_selectable(find_method(response, method_type)), f"'{method_type}' should be selectable"


@then(parsers.parse('the "{method_type}" method is not selectable'))
def method_not_selectable(response, method_type):
    assert not is_method_selectable(find_method(response, method_type)), f"'{method_type}' should not be selectable"


@then(parsers.parse('the "{method_type}" method offers no installment plans'))
def method_has_no_plans(response, method_type):
    options = find_method(response, method_type).get("options")
    assert options == [], f"'{method_type}' should offer no plans, actual: {options!r}"


# --- Then: one installment plan ---


@then(parsers.parse('the "{title}" plan is eligible'))
def plan_eligible(response, title):
    assert is_option_eligible(find_plan(response, title)), f"'{title}' should be eligible"


@then(parsers.parse('the "{title}" plan is not eligible'))
def plan_not_eligible(response, title):
    assert not is_option_eligible(find_plan(response, title)), f"'{title}' should not be eligible"


@then(parsers.parse('the "{title}" plan is the default'))
def plan_is_default(response, title):
    assert find_plan(response, title).get("is_default") is True, f"'{title}' should be the default plan"


# --- Helpers ---


def find_method(response, method_type):
    for method in response.body["payment_methods"]:
        if method.get("type") == method_type:
            return method
    pytest.fail(f"No '{method_type}' method in the response")


def find_plan(response, title):
    for option in find_method(response, "bnpl").get("options", []):
        if option.get("title") == title:
            return option
    pytest.fail(f"No '{title}' plan in the bnpl method")
