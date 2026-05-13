"""Rusprofile parser — MVP primary source."""
import requests
from bs4 import BeautifulSoup
from typing import List

from src.parsers.base import BaseParser
from src.models.lead import RawData, RawDataRusprofile


class RusprofileParser(BaseParser):
    """Парсер Rusprofile.ru

    URL:
      - Поиск: https://www.rusprofile.ru/search?query={name}&type=ul
      - Карточка: https://www.rusprofile.ru/id/{inn}

    Статус: работает без авторизации (тестировано 2026-05-03).
    """

    name = "rusprofile"
    requires_auth = False

    BASE_URL = "https://www.rusprofile.ru"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "ru-RU,ru;q=0.9",
    }

    def search(self, industry: str, region: str, limit: int = 10) -> List[RawData]:
        """Поиск компаний по отрасли + региону.

        Пока stub: возвращает пустой список.
        Реализация: парсинг поисковой выдачи Rusprofile.
        """
        # TODO: implement search pagination + HTML parsing
        return []

    def fetch_by_inn(self, inn: str) -> RawData:
        """Получить карточку компании по ИНН.

        Пока stub: возвращает RawData с минимальными полями.
        Реализация: GET /id/{inn} → BeautifulSoup → извлечение полей.
        """
        # TODO: implement real fetch
        return RawData(
            inn=inn,
            from_rusprofile=RawDataRusprofile(inn=inn),
        )
