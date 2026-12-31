"""Keeps the NVIDIA key in the macOS Keychain. The screens can ask whether there is one, never what it is."""

from __future__ import annotations

import threading
import time
from typing import Optional


class Secrets:
    waiting = False  # macOS is asking for permission right now
    refused = False  # permission was turned down

    def get(self, name: str) -> Optional[str]:
        raise NotImplementedError

    def set(self, name: str, value: str) -> None:
        raise NotImplementedError

    def delete(self, name: str) -> None:
        raise NotImplementedError

    def is_set(self, name: str) -> bool:
        return self.get(name) is not None


class MemorySecrets(Secrets):
    def __init__(self):
        self._store: dict[str, str] = {}

    def get(self, name: str) -> Optional[str]:
        return self._store.get(name)

    def set(self, name: str, value: str) -> None:
        self._store[name] = value

    def delete(self, name: str) -> None:
        self._store.pop(name, None)

    def is_set(self, name: str) -> bool:
        return name in self._store


class KeychainSecrets(Secrets):
    def __init__(self, service_name: str = "Pixel Crowd", keyring=None, there=None):
        if keyring is None:
            try:
                import keyring  # type: ignore
            except ImportError as exc:  # pragma: no cover
                raise RuntimeError("keyring package is required for KeychainSecrets") from exc
        self._keyring, self._service_name, self._there = keyring, service_name, there or self._ask_there
        self._kept: dict[str, str] = {}
        self._refused: set[str] = set()
        self._one = threading.Lock()  # one question on screen at a time
        self._since: Optional[float] = None

    def _ask_there(self, name: str) -> Optional[bool]:
        """Whether an item exists, without its value, which macOS answers without asking for a password. None when it cannot tell."""
        try:
            import ctypes
            from keyring.backends.macOS import api as mac
            q = mac.create_query(kSecClass=mac.k_("kSecClassGenericPassword"), kSecMatchLimit=mac.k_("kSecMatchLimitOne"), kSecAttrService=self._service_name, kSecAttrAccount=name)
            status = mac.SecItemCopyMatching(q, ctypes.byref(ctypes.c_void_p()))
            return True if status == 0 else False if status == mac.error.item_not_found else None
        except Exception:
            return None

    @property
    def waiting(self) -> bool:
        since = self._since
        return since is not None and time.monotonic() - since > 5

    @property
    def refused(self) -> bool:
        return bool(self._refused)

    def is_set(self, name: str) -> bool:
        if name in self._kept:
            return True
        found = self._there(name)
        return found if found is not None else self.get(name) is not None

    def get(self, name: str) -> Optional[str]:
        if name in self._kept:
            return self._kept[name]
        if name in self._refused or self._there(name) is False:
            return None
        with self._one:
            if name in self._kept or name in self._refused:
                return self._kept.get(name)
            self._since = time.monotonic()
            try:
                value = self._keyring.get_password(self._service_name, name)
            except Exception:  # said no: do not ask again until the app is opened again
                self._refused.add(name)
                return None
            finally:
                self._since = None
            if value is not None:
                self._kept[name] = value
            return value

    def set(self, name: str, value: str) -> None:
        self._keyring.set_password(self._service_name, name, value)
        self._kept[name] = value
        self._refused.discard(name)

    def delete(self, name: str) -> None:
        self._kept.pop(name, None)
        self._refused.discard(name)
        try:
            self._keyring.delete_password(self._service_name, name)
        except Exception:
            pass
