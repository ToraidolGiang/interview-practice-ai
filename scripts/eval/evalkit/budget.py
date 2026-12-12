"""Ngân sách số lượt gọi HTTP thật (--max-calls), an toàn đa luồng (R-S4, AC-2)."""

import threading


class BudgetExhausted(Exception):
    def __init__(self, max_calls: int):
        self.max_calls = max_calls
        super().__init__("Đã chạm trần --max-calls=%d" % max_calls)


class CallBudget:
    def __init__(self, max_calls: int):
        if max_calls is None or max_calls < 0:
            raise ValueError("max_calls phải >= 0")
        self.max_calls = max_calls
        self._used = 0
        self._lock = threading.Lock()

    @property
    def used(self) -> int:
        with self._lock:
            return self._used

    @property
    def remaining(self) -> int:
        with self._lock:
            return self.max_calls - self._used

    def acquire(self) -> None:
        """Đếm một request TRƯỚC khi gửi; hết ngân sách thì ném BudgetExhausted, không đếm thêm."""
        with self._lock:
            if self._used >= self.max_calls:
                raise BudgetExhausted(self.max_calls)
            self._used += 1
