Feature: Payment methods on the checkout page
  The checkout page shows the payment methods and installment plans
  that the payment service returns for a customer.
  A faulty response must never let a customer pick a wrong method or plan.

  Scenario: S1 - Every payment method is available
    Given a customer who can use every payment method
    When the customer opens the checkout payment options
    Then the payment options follow every business rule
    And the "online" method is selectable
    And the "wallet" method is selectable
    And the "bnpl" method is selectable
    And the "1 installment" plan is eligible
    And the "3 installments" plan is eligible
    And the "1 installment" plan is the default

  Scenario: S2 - Credit payment is blocked
    Given a customer whose credit payment is blocked
    When the customer opens the checkout payment options
    Then the payment options follow every business rule
    And the "bnpl" method is not selectable
    And the "bnpl" method offers no installment plans
    And the "online" method is selectable
    And the "wallet" method is selectable

  Scenario: S3 - Not enough credit for an installment plan
    Given a customer who has no credit left for 3 installments
    When the customer opens the checkout payment options
    Then the payment options follow every business rule
    And the "3 installments" plan is not eligible
    And the "1 installment" plan is eligible
    And the "1 installment" plan is the default

  Scenario: S4 - An installment plan is inactive
    Given a customer whose 3 installments plan is inactive
    When the customer opens the checkout payment options
    Then the payment options follow every business rule
    And the "3 installments" plan is not eligible
    And the "1 installment" plan is eligible
    And the "1 installment" plan is the default

  Scenario: S5 - More than one default installment plan
    Given a customer who is offered two default installment plans
    When the customer opens the checkout payment options
    Then the check reports exactly these problems:
      | rule | field   |
      | R6   | options |

  Scenario: S6 - A payment method has no type
    Given a customer whose first payment method has no type
    When the customer opens the checkout payment options
    Then the check reports exactly these problems:
      | rule | field |
      | R1   | type  |

  Scenario: S6 - A payment method has no title
    Given a customer whose first payment method has no title
    When the customer opens the checkout payment options
    Then the check reports exactly these problems:
      | rule | field |
      | R1   | title |

  Scenario: S7 - Fields have the wrong data type
    Given a customer whose first payment method has text in its number and true/false fields
    When the customer opens the checkout payment options
    Then the check reports exactly these problems:
      | rule   | field        |
      | SCHEMA | id           |
      | SCHEMA | is_clickable |

  Scenario: S8 - The payment service fails
    Given a customer for whom the payment service fails
    When the customer opens the checkout payment options
    Then the check stops early with clear debug information

  Scenario: S8 - The payment service reports a failure inside a normal answer
    Given a customer for whom the payment service reports a failure inside a normal answer
    When the customer opens the checkout payment options
    Then the check stops early with clear debug information
