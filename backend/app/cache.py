import hashlib
import time


class ResponseCache:
    """Short-lived response cache keyed by tenant, employee, and normalized query."""

    def __init__(self, ttl_seconds: int = 900, max_entries: int = 512):
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._values: dict[str, tuple[float, str, dict]] = {}

    @staticmethod
    def key(tenant_id: str, employee_id: str, question: str) -> str:
        normalized = " ".join(question.casefold().split())
        raw = f"{tenant_id}|{employee_id}|{normalized}".encode()
        return hashlib.sha256(raw).hexdigest()

    def get(self, tenant_id: str, employee_id: str, question: str) -> dict | None:
        key = self.key(tenant_id, employee_id, question)
        item = self._values.get(key)
        if not item:
            return None
        created, _, value = item
        if time.time() - created > self.ttl_seconds:
            self._values.pop(key, None)
            return None
        return value.copy()

    def set(self, tenant_id: str, employee_id: str, question: str, value: dict) -> None:
        if len(self._values) >= self.max_entries:
            oldest = min(self._values, key=lambda key: self._values[key][0])
            self._values.pop(oldest, None)
        self._values[self.key(tenant_id, employee_id, question)] = (
            time.time(), tenant_id, value.copy()
        )

    def invalidate_tenant(self, tenant_id: str) -> None:
        """Drop cached answers whenever this tenant's knowledge changes."""
        for key in [key for key, item in self._values.items() if item[1] == tenant_id]:
            self._values.pop(key, None)


response_cache = ResponseCache()
