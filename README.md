# Checkout payment methods API tests

Automated API tests for the checkout payment methods endpoint (`GET /payment/`).
The tests check the response contract and the business rules R1 to R7 that decide
which payment methods are selectable and which installment plans are eligible.

- **Stack:** Python, pytest, Playwright `APIRequestContext`, pytest-bdd, pytest-html
- **Scenarios:** S1 to S8 from the task (10 test cases)
- **Environment:** runs fully locally, no real payment service needed

## Quick start

Requirements: Python 3.10 or newer. No browser install is needed, because only Playwright's API client is used.

```bash
# 1. Create a virtual environment and install the dependencies
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r requirements.txt

# 2. Run the tests
python -m pytest
```

The tests start the mock server by themselves. After each run:

- every scenario is listed in the terminal as `PASSED` or `FAILED`
- the HTML report is written to `reports/report.html`

### Testing another API

Copy `.env.example` to `.env` and set `BASE_URL`, for example `BASE_URL=http://localhost:8080`.
When `BASE_URL` is empty, the built-in mock server is started on a free port.

### Running the mock server by hand

```bash
python -m mock_server.server            # http://localhost:8080
python -m mock_server.server --port 9000
```

Then call it from a browser or Postman, for example
`http://localhost:8080/payment/?CellNumber=09120000001`.

### Continuous integration

`.github/workflows/ci.yml` runs on GitHub Actions on every push, and can also be started by hand
from the **Actions** tab. It installs the dependencies on a clean Ubuntu machine, runs the tests,
and publishes the HTML report as the `test-report` artifact of the run, even when a test fails.

## Chosen approach: (A) a local mock server

The task allows (A) a small mock server or (B) sample JSON files. This project uses **(A)**, because:

- the tests send real HTTP requests through Playwright's `APIRequestContext`, as the task requires
- S8 needs a real non-200 HTTP status, which a JSON file alone cannot express
- the same tests can run against another API by changing `BASE_URL` only

The mock server picks the response by `CellNumber`, the endpoint's only input.
The mapping is in `testdata/scenarios.json` and the response bodies are in `testdata/responses/`.

| CellNumber | Scenario | Difference from the happy path | HTTP |
|---|---|---|---|
| 09120000001 | S1 happy path | none | 200 |
| 09120000002 | S2 BNPL blocked | `bnpl.is_clickable = false`, `options = []` | 200 |
| 09120000003 | S3 not enough credit | "3 installments" has `credit = 0` | 200 |
| 09120000004 | S4 inactive option | "3 installments" has `is_active = false` | 200 |
| 09120000005 | S5 invalid default | both options have `is_default = true` | 200 |
| 09120000006 | S6 missing field | `payment_methods[0]` has no `type` | 200 |
| 09120000007 | S6 missing field | `payment_methods[0]` has no `title` | 200 |
| 09120000008 | S7 wrong data type | `id` and `is_clickable` are strings | 200 |
| 09120000009 | S8 failed response | HTTP 500, `body.status = 500` | 500 |
| 09120000010 | S8 failed response | HTTP 200, `body.status = 500` | 200 |

## Test scenarios

The scenarios are in `features/payment_methods.feature`, written as Given / When / Then.

| Scenario | Type | Expected result | Rule |
|---|---|---|---|
| S1 Every payment method is available | positive | all rules pass, every method and plan is usable | all |
| S2 Credit payment is blocked | positive | `bnpl` is not selectable and has no plans | R2, R4 |
| S3 Not enough credit | positive | "3 installments" is not eligible | R5 |
| S4 Inactive option | positive | "3 installments" is not eligible | R5 |
| S5 More than one default plan | negative | reports R6 | R6 |
| S6 No type / no title (2 tests) | negative | reports R1 for the missing field | R1 |
| S7 Wrong data types | negative | reports SCHEMA for `id` and `is_clickable` | contract |
| S8 Service fails / reports failure (2 tests) | negative | stops early with request, HTTP status and body | S8 |

Negative scenarios **pass** when the validator finds exactly the expected problems.
A test fails when a problem is missed, or when an unexpected one is found.

## Project structure

```
features/      Scenarios in plain language, no technical steps
steps/         Step definitions that connect each sentence to code
apis/          API client that sends requests with Playwright
validators/    Contract and business rule checks (R1 to R7)
testdata/      Scenario mapping and prepared API responses
mock_server/   Local mock of the payment methods API
reports/       HTML report of the last run (not committed)
conftest.py    Shared fixtures: base URL, mock server, Playwright context
pytest.ini     pytest settings: paths, HTML report, logging
```

This follows the structure suggested in the task, with one change: the step definitions are in
`steps/test_payment_methods.py`, because pytest-bdd generates the test cases from the feature file
in the module that defines the steps.

Each layer has one job. The feature files hold no HTTP calls, JSON handling or validation logic.

## Debugging a failure

Every problem names the rule, the method or option, and the actual value, for example:

```
[R6] payment_methods[2] (bnpl).options: expected exactly one eligible option with is_default = true, actual: '2 defaults, source_id: [386, 387]'
```

Every request and response is logged. For a failed test, pytest prints them under
**Captured log call**, and the HTML report shows them for every test.

## Assumptions

1. `CellNumber` is sent as a query parameter: `GET /payment/?CellNumber=...`.
2. In S1 to S7 the API answers with HTTP 200; the problems in S5 to S7 are inside the response body.
3. A response is successful only when both the HTTP status and `body.status` are 200.
   Otherwise the check stops before the business rules (S8). A body that is not a JSON object also stops it.
4. Contract problems that have no rule number of their own (wrong data type, unknown `type`,
   missing option field) are reported as `SCHEMA`.
5. Types are checked strictly: `true` is not accepted as a number, and `"1"` or `"true"` are not accepted as a number or boolean.
6. `type` must be `online`, `wallet` or `bnpl`, and `price_type` must be `CASH_PRICE` or `CREDIT_PRICE`, both case sensitive.
7. R5: `credit` must be an integer greater than 0.
8. R6 counts eligible options only. When no option is eligible, R6 does not apply.
9. An empty `payment_methods` array is valid, because the task does not forbid it.
10. In S3 and S4 the non-default plan is changed, so only R5 is exercised and R6 still holds.
    S6 and S7 change `payment_methods[0]`, as S6 in the task names it.
11. The mock server answers 400 when `CellNumber` is missing and 404 for an unknown number or path.
    These answers are not part of the S1 to S8 scenarios.
