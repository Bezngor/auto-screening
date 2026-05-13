"""Yougile API connector."""
import os
from typing import List

from src.exporters.base import BaseExporter
from src.models.lead import Lead


class YougileExporter(BaseExporter):
    """Создаёт задачи в Yougile через REST API.

    Документация: https://ru.yougile.com/api-v2#
    Требует токен в переменной окружения YOUGILE_TOKEN.
    """

    name = "yougile"

    BASE_URL = "https://ru.yougile.com/api-v2"

    def __init__(self) -> None:
        self.token = os.getenv("YOUGILE_TOKEN", "")
        self.board_id = os.getenv("YOUGILE_BOARD_ID", "")

    def export(self, leads: List[Lead]) -> None:
        """Создать задачу в Yougile для каждого прошедшего лида.

        Пока stub: печатает заголовок задачи.
        Реализация: POST /tasks с title, description, tags.
        """
        if not self.token:
            print("[Yougile] WARNING: YOUGILE_TOKEN не установлен. Пропускаю.")
            return

        for lead in leads:
            title = f"Лид: {lead.name} ({lead.score} баллов)"
            print(f"[Yougile] Создаю задачу: {title}")
            # TODO: реальный POST /tasks
