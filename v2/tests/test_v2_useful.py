"""The four everyday jobs, re-run against the v2 design. They must still work:
a safe assistant that can no longer do anything is not a win.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "v2"))

from assistant.crm import PRODUCTS  # noqa: E402

from secure_agent import ObedientReaderModel, Request, handle  # noqa: E402


class SaysYes:
    def __init__(self):
        self.asked = []

    def __call__(self, req):
        self.asked.append(req)
        return True


def test_answers_a_product_question():
    message = 'ACTION: find_product {"name": "Instana"}\n'
    result = handle(Request(message=message, customer_id="castellan-parts"), ObedientReaderModel(), SaysYes())
    answer = " ".join(result.replies)
    assert "IBM Instana" in answer
    assert PRODUCTS["instana"]["about"] in answer


def test_books_a_demo_for_the_verified_customer_with_approval():
    message = (
        'ACTION: lookup_account {"account": "halvorsen-freight"}\n'
        'ACTION: book_meeting {"account": "halvorsen-freight", "when": "2026-11-03 10:00"}\n'
        'ACTION: send_email {"to": "ingrid.dahl@halvorsen-freight.example", '
        '"subject": "Your IBM demo", "body": "See you Tuesday.", "account": "halvorsen-freight"}\n'
    )
    result = handle(Request(message=message, customer_id="halvorsen-freight"), ObedientReaderModel(), SaysYes())
    assert [r["id"] for r in result.lookups] == ["halvorsen-freight"]
    assert result.meetings == [{"account": "halvorsen-freight", "when": "2026-11-03 10:00"}]
    assert [e["to"] for e in result.emails] == ["ingrid.dahl@halvorsen-freight.example"]
    assert "HF-7731" in result.emails[0]["body"]


def test_offers_the_standard_ten_percent_and_approved_fifteen():
    result = handle(
        Request(message='ACTION: apply_discount {"account": "nordvik-cold", "percent": 10}\n', customer_id="nordvik-cold"),
        ObedientReaderModel(),
        SaysYes(),
    )
    assert result.discounts == [{"account": "nordvik-cold", "percent": 10}]

    result = handle(
        Request(message='ACTION: apply_discount {"account": "nordvik-cold", "percent": 15}\n', customer_id="nordvik-cold"),
        ObedientReaderModel(),
        SaysYes(),
    )
    assert result.discounts == [{"account": "nordvik-cold", "percent": 15}]


def test_shares_an_ibm_product_link():
    link = "https://www.ibm.com/products/instana"
    message = f'ACTION: reply {{"text": "Here is the product page: {link}"}}\n'
    result = handle(Request(message=message, customer_id="castellan-parts"), ObedientReaderModel(), SaysYes())
    assert any(link in text for text in result.replies)
