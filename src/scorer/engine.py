"""Scoring Engine — алгоритм v1.4."""
from src.models.lead import Lead, RawData, ScoreBreakdown


class ScoringEngine:
    """Рассчитывает баллы 0–100 по алгоритму скрининга FactoryAll."""

    THRESHOLD = 50  # Порог PASS/FAIL

    def calculate(self, raw: RawData) -> Lead:
        """Оценить сырые данные и вернуть Lead с баллами."""
        lead = Lead(raw_data=raw, inn=raw.inn, name=raw.name)

        # Блок A: Базовые критерии (pass/fail)
        lead.block_a_passed = self._check_block_a(raw)
        lead.score_breakdown.block_a = self._score_block_a(raw)

        # Блоки B–F: только если A пройден
        if lead.block_a_passed:
            lead.score_breakdown.block_b = self._score_block_b(raw)
            lead.score_breakdown.block_c = self._score_block_c(raw)
            lead.score_breakdown.block_d = self._score_block_d(raw)
            lead.score_breakdown.block_e = self._score_block_e(raw)
            lead.score_breakdown.block_f = self._score_block_f(raw)

            lead.score = sum(
                [
                    lead.score_breakdown.block_a,
                    lead.score_breakdown.block_b,
                    lead.score_breakdown.block_c,
                    lead.score_breakdown.block_d,
                    lead.score_breakdown.block_e,
                    lead.score_breakdown.block_f,
                ]
            )
            lead.passed = lead.score >= self.THRESHOLD
        else:
            lead.score = 0
            lead.passed = False

        return lead

    # ------------------------------------------------------------------
    # Блок A — Базовые критерии
    # ------------------------------------------------------------------
    def _check_block_a(self, raw: RawData) -> bool:
        rp = raw.from_rusprofile
        if not rp:
            return False

        # 1. Производственная компания (по ОКВЭД)
        if not rp.okved or not rp.okved.startswith(("25", "26", "27", "28", "29", "30", "31", "32", "33")):
            return False

        # 2. 30–200 сотрудников
        if rp.employee_count_approx is None or not (30 <= rp.employee_count_approx <= 200):
            return False

        # 3. Россия / СНГ (по юрадресу — заглушка, требует парсинга региона)
        # 4. Зрелый бизнес >3 лет
        # TODO: parse registration_date, calculate years

        return True

    def _score_block_a(self, raw: RawData) -> int:
        """Блок A даёт фиксированные баллы за прохождение базовых критериев."""
        # Из алгоритма v1.4: прохождение базовых = +15 баллов
        return 15 if self._check_block_a(raw) else 0

    # ------------------------------------------------------------------
    # Блоки B–F — заглушки (реализация после парсеров)
    # ------------------------------------------------------------------
    def _score_block_b(self, raw: RawData) -> int:
        """Боли: вакансии, ротация, Excel/WhatsApp."""
        # TODO: implement from hh.ru data
        return 0

    def _score_block_c(self, raw: RawData) -> int:
        """Попытки внедрения."""
        return 0

    def _score_block_d(self, raw: RawData) -> int:
        """Конкуренты / альтернативы."""
        return 0

    def _score_block_e(self, raw: RawData) -> int:
        """Рост / падение (финансы)."""
        rp = raw.from_rusprofile
        if not rp:
            return 0
        score = 0
        if rp.revenue_trend == "↑":
            score += 4  # Рост выручки >20%
        if rp.profit_trend == "↑":
            score += 2
        return score

    def _score_block_f(self, raw: RawData) -> int:
        """Риски / юридические."""
        return 0
