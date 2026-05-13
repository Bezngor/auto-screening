"""Base parser interface."""
from abc import ABC, abstractmethod
from typing import List
from src.models.lead import RawData


class BaseParser(ABC):
    """Абстрактный базовый класс для всех парсеров источников."""

    name: str = "base"
    requires_auth: bool = False

    @abstractmethod
    def search(self, industry: str, region: str, limit: int = 10) -> List[RawData]:
        """Поиск компаний по отрасли и региону."""
        ...

    @abstractmethod
    def fetch_by_inn(self, inn: str) -> RawData:
        """Получить данные компании по ИНН."""
        ...

    def health_check(self) -> bool:
        """Проверка доступности источника."""
        return True
