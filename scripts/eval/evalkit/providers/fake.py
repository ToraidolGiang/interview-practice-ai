"""Provider giả tất định cho test: không mạng, không khóa."""

from typing import Callable, Dict, List, Optional, Union

from .base import CallSpec, RawResponse


class FakeProvider:
    """responses: chuỗi cố định, hàm (CallSpec)->str, hoặc danh sách trả lần lượt (lặp lại phần tử cuối)."""

    def __init__(self, responses: Union[str, Callable[[CallSpec], str], List[str]] = "{}",
                 usage: Optional[Dict[str, int]] = None):
        self._responses = responses
        self._usage = usage or {"in": 10, "out": 5}
        self.calls: List[CallSpec] = []

    def complete(self, call: CallSpec) -> RawResponse:
        self.calls.append(call)
        r = self._responses
        if callable(r):
            text = r(call)
        elif isinstance(r, list):
            text = r[min(len(self.calls) - 1, len(r) - 1)]
        else:
            text = r
        return RawResponse(text, dict(self._usage), 1)
