from __future__ import annotations

from abc import ABC, abstractmethod


class NaoAdapter(ABC):
    @abstractmethod
    def speak(self, text: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def look_at_object(self, object_name: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def point_to_object(self, object_name: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def scan_environment(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def idle(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def emergency_stop(self) -> str:
        raise NotImplementedError
