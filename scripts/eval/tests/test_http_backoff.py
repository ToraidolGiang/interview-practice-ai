import unittest

import requests

from evalkit.budget import BudgetExhausted, CallBudget
from evalkit.providers.http import HttpError, post_with_backoff

KEY = "FAKE-KEY-abc/123+xyz"


class Resp:
    def __init__(self, status, text="", headers=None):
        self.status_code, self.text, self.headers = status, text, headers or {}


class Script:
    """Transport giả: trả/ném lần lượt, ghi lại số lượt."""

    def __init__(self, *items):
        self.items, self.n = list(items), 0

    def __call__(self, url, headers, body, timeout):
        item = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(item, Exception):
            raise item
        return item


def run(script, max_calls=100, sleeps=None, **kw):
    sleeps = sleeps if sleeps is not None else []
    budget = CallBudget(max_calls)
    return budget, sleeps, lambda: post_with_backoff(
        "http://x", {"Authorization": "Bearer " + KEY}, {}, budget, [KEY],
        sleep=sleeps.append, transport=script, **kw)


class BackoffTest(unittest.TestCase):
    def test_success_first_try(self):
        b, s, f = run(Script(Resp(200, "ok")))
        self.assertEqual(f().http_calls, 1)
        self.assertEqual((b.used, s), (1, []))

    def test_429_then_ok_uses_retry_after(self):
        b, s, f = run(Script(Resp(429, "", {"Retry-After": "5"}), Resp(200, "ok")))
        self.assertEqual(f().http_calls, 2)
        self.assertEqual((b.used, s), (2, [5.0]))

    def test_503_exhausts_with_backoff_2_4_8_and_counts_four(self):
        b, s, f = run(Script(Resp(503, "busy")))
        with self.assertRaises(HttpError) as cm:
            f()
        self.assertEqual(cm.exception.code, "HTTP_503")
        self.assertEqual((b.used, s), (4, [2, 4, 8]))
        self.assertEqual(cm.exception.http_calls, 4)

    def test_timeout_and_connection_error_retry(self):
        b, s, f = run(Script(requests.Timeout(), requests.ConnectionError(), Resp(200, "ok")))
        self.assertEqual(f().text, "ok")
        self.assertEqual((b.used, s), (3, [2, 4]))

    def test_timeout_final_code(self):
        _, _, f = run(Script(requests.Timeout()))
        with self.assertRaises(HttpError) as cm:
            f()
        self.assertEqual(cm.exception.code, "TIMEOUT")

    def test_other_4xx_not_retried(self):
        b, s, f = run(Script(Resp(400, "bad")))
        with self.assertRaises(HttpError) as cm:
            f()
        self.assertEqual((cm.exception.code, b.used, s), ("HTTP_400", 1, []))

    def test_budget_exhausted_before_send_counts_retries(self):
        script = Script(Resp(503))
        b, s, f = run(script, max_calls=2)
        with self.assertRaises(BudgetExhausted):
            f()
        self.assertEqual((script.n, b.used), (2, 2))

    def test_zero_budget_sends_nothing(self):
        script = Script(Resp(200))
        _, _, f = run(script, max_calls=0)
        with self.assertRaises(BudgetExhausted):
            f()
        self.assertEqual(script.n, 0)

    def test_error_messages_redact_key(self):
        for item in (Resp(400, "echo " + KEY + " " + KEY.replace("/", "%2F").replace("+", "%2B")),
                     requests.ConnectionError("conn " + KEY)):
            _, _, f = run(Script(item))
            with self.assertRaises(HttpError) as cm:
                f()
            self.assertNotIn(KEY, str(cm.exception))
            self.assertNotIn("%2F", str(cm.exception))

    def test_result_does_not_hold_headers(self):
        _, _, f = run(Script(Resp(200, "ok")))
        r = f()
        self.assertNotIn(KEY, repr(vars(r)))


if __name__ == "__main__":
    unittest.main()
