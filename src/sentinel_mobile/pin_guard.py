"""A PIN/passphrase guard with a memory-hard hash and exponential lockout.

Replaces unsalted SHA-256 comparison. Secrets are hashed with scrypt and a
per-secret random salt, compared in constant time, and repeated failures lock
the guard for 30 s, doubling to a 15 minute cap. The clock is injectable so
behaviour is testable. State round-trips through plain dicts for storage.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass

MIN_LENGTH = 8
LOCK_AFTER = 3
BASE_LOCK_S = 30
MAX_LOCK_S = 900
_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "maxmem": 64 * 1024 * 1024, "dklen": 32}


@dataclass(frozen=True)
class VerifyResult:
    ok: bool
    locked_for: int = 0
    reason: str = ""


class PinGuard:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._salt: bytes | None = None
        self._hash: bytes | None = None
        self.failures = 0
        self._locked_until = 0.0

    @staticmethod
    def _derive(secret: str, salt: bytes) -> bytes:
        return hashlib.scrypt(secret.encode("utf-8"), salt=salt, **_SCRYPT)

    def set_secret(self, secret: str) -> None:
        if len(secret) < MIN_LENGTH:
            raise ValueError(f"secret must be at least {MIN_LENGTH} characters")
        self._salt = secrets.token_bytes(16)
        self._hash = self._derive(secret, self._salt)
        self.failures = 0
        self._locked_until = 0.0

    def _remaining(self) -> int:
        return max(0, int(self._locked_until - self._clock() + 0.999))

    def verify(self, attempt: str) -> VerifyResult:
        if self._salt is None or self._hash is None:
            return VerifyResult(False, 0, "no secret set")
        left = self._remaining()
        if left:
            return VerifyResult(False, left, "locked")  # no hashing while locked
        if hmac.compare_digest(self._derive(attempt, self._salt), self._hash):
            self.failures = 0
            return VerifyResult(True)
        self.failures += 1
        if self.failures >= LOCK_AFTER:
            step = self.failures - LOCK_AFTER
            self._locked_until = self._clock() + min(BASE_LOCK_S * (2**step), MAX_LOCK_S)
        return VerifyResult(False, self._remaining(), "wrong secret")

    def to_dict(self) -> dict:
        return {
            "salt": self._salt.hex() if self._salt else None,
            "hash": self._hash.hex() if self._hash else None,
            "failures": self.failures,
        }

    @classmethod
    def from_dict(cls, data: dict, clock: Callable[[], float] = time.monotonic) -> PinGuard:
        guard = cls(clock)
        guard._salt = bytes.fromhex(data["salt"]) if data.get("salt") else None
        guard._hash = bytes.fromhex(data["hash"]) if data.get("hash") else None
        guard.failures = int(data.get("failures", 0))
        return guard
