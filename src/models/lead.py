from datetime import datetime
from typing import Optional, Dict, Any, List
import uuid

from pydantic import BaseModel, Field


class RawDataRusprofile(BaseModel):
    """Сырые данные из Rusprofile."""
    inn: Optional[str] = None
    ogrn: Optional[str] = None
    name: Optional[str] = None
    status: Optional[str] = None
    registration_date: Optional[str] = None
    okved: Optional[str] = None
    okved_name: Optional[str] = None
    head_name: Optional[str] = None
    employee_count_approx: Optional[int] = None
    revenue_approx_millions: Optional[float] = None
    revenue_trend: Optional[str] = None  # "↑", "↓", "→"
    profit_trend: Optional[str] = None
    region: Optional[str] = None
    msp_category: Optional[str] = None


class RawDataHhRu(BaseModel):
    """Сырые данные из hh.ru."""
    employer_id: Optional[str] = None
    active_vacancies: List[Dict[str, Any]] = []
    vacancy_count_3m: int = 0
    vacancy_count_6m: int = 0
    has_dispatcher_vacancy: bool = False
    has_erp_mes_vacancy: bool = False
    mentions_excel_whatsapp: bool = False
    rotation_detected: bool = False


class RawData(BaseModel):
    """Агрегированные сырые данные компании из всех источников."""
    inn: Optional[str] = None
    name: Optional[str] = None
    from_rusprofile: Optional[RawDataRusprofile] = None
    from_hhru: Optional[RawDataHhRu] = None


class ScoreBreakdown(BaseModel):
    """Разбивка баллов по блокам алгоритма v1.4."""
    block_a: int = 0  # Базовые критерии
    block_b: int = 0  # Боли
    block_c: int = 0  # Попытки внедрения
    block_d: int = 0  # Конкуренты / альтернативы
    block_e: int = 0  # Рост / падение
    block_f: int = 0  # Риски / юридические


class Lead(BaseModel):
    """Оценённый лид, готовый к экспорту."""
    lead_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str = "auto"  # rusprofile, hh.ru, manual
    inn: Optional[str] = None
    name: Optional[str] = None
    region: Optional[str] = None
    industry_okved: Optional[str] = None
    industry_name: Optional[str] = None
    raw_data: RawData
    score: int = 0
    score_breakdown: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
    passed: bool = False
    block_a_passed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# Backward compatibility alias
ScoredLead = Lead
