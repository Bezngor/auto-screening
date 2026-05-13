"""Base exporter interface."""
from abc import ABC, abstractmethod
from typing import List
from src.models.lead import Lead


class BaseExporter(ABC):
    """Абстрактный базовый класс для экспортёров результатов."""

    name: str = "base"

    @abstractmethod
    def export(self, leads: List[Lead]) -> None:
        """Экспортировать список лидов."""
        ...
