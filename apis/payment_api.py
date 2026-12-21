"""Sends requests to the payment methods API with Playwright."""

import json
import logging
from dataclasses import dataclass
from typing import Any

from playwright.sync_api import APIRequestContext

logger = logging.getLogger(__name__)


@dataclass
class PaymentResponse:
    """What the API answered, plus the request that caused it."""

    method: str
    url: str
    http_status: int
    text: str
    body: Any  # Parsed JSON, or None when the text is not valid JSON


class PaymentApi:
    PATH = "/payment/"

    def __init__(self, request: APIRequestContext):
        self.request = request

    def get_payment_methods(self, cell_number: str) -> PaymentResponse:
        response = self.request.get(self.PATH, params={"CellNumber": cell_number})
        text = response.text()
        logger.info("Request:  GET %s\nResponse: HTTP %s\n%s", response.url, response.status, text)
        return PaymentResponse(
            method="GET",
            url=response.url,
            http_status=response.status,
            text=text,
            body=self._parse_json(text),
        )

    @staticmethod
    def _parse_json(text: str) -> Any:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None
