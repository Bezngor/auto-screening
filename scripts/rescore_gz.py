#!/usr/bin/env python3
"""
rescore_gz.py — Добавляет баллы за госзакупки в скоринг.

Балльная система:
  +3  → 1+ контракт (сигнал стабильности, E2)
  +5  → 10+ выигранных контрактов (активный госзаказчик, B3)
  +2  → 100+ контрактов всего (массовый госзаказчик)

Запуск:
  python3 scripts/rescore_gz.py

Результат:
  - Обновляет all_companies_scored.json (поле blocks.gz_scores + total_score)
  - Выводит сводку
"""
import json
import os

MAIN_JSON = "/home/user/projects/auto-screening/data/merged/all_companies_scored.json"


def calc_gz_scores(gz):
    """Рассчитать баллы за госзакупки."""
    if not gz or not isinstance(gz, dict):
        return {"total": 0, "e2_stability": 0, "b3_active": 0, "b3_massive": 0, "note": "Нет данных"}

    # Если 404 — нет контрактов
    note = gz.get("note", "")
    if note.startswith("Нет данных"):
        return {"total": 0, "e2_stability": 0, "b3_active": 0, "b3_massive": 0, "note": "Нет госзакупок"}

    total_contracts = gz.get("total_contracts", 0)
    won_contracts = gz.get("won_contracts", 0)

    if total_contracts == 0:
        return {"total": 0, "e2_stability": 0, "b3_active": 0, "b3_massive": 0, "note": "Нет госзакупок"}

    e2 = 3 if won_contracts >= 1 else 0
    b3 = 5 if won_contracts >= 10 else 0
    massive = 2 if total_contracts >= 100 else 0

    total = e2 + b3 + massive

    return {
        "total": total,
        "e2_stability": e2,
        "b3_active": b3,
        "b3_massive": massive,
        "note": f"{total_contracts} контрактов, {won_contracts} выиграно"
    }


def main():
    with open(MAIN_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    updated = 0
    skipped = 0
    total_bonus = 0
    passed_before = sum(1 for c in data if c.get("total_score", 0) >= 50)
    pushed_over = 0
    top_movers = []

    for c in data:
        gz = c.get("government_contracts")
        gz_scores = calc_gz_scores(gz)
        if gz_scores["total"] > 0:
            updated += 1
            old_score = c.get("total_score", 0)
            bonus = gz_scores["total"]
            new_score = old_score + bonus
            c["total_score"] = new_score
            c["blocks"]["gz_scores"] = gz_scores
            total_bonus += bonus

            if old_score < 50 and new_score >= 50:
                pushed_over += 1

            top_movers.append({
                "name": c.get("name", "?"),
                "inn": c.get("inn", "?"),
                "old": old_score,
                "bonus": bonus,
                "new": new_score,
                "contracts": gz.get("total_contracts", 0),
                "won": gz.get("won_contracts", 0),
            })
        else:
            # Даже 0 баллов фиксируем в blocks (чтобы было видно, что проверено)
            c["blocks"]["gz_scores"] = gz_scores
            skipped += 1

    # Сортируем топ по бонусу
    top_movers.sort(key=lambda x: (-x["bonus"], -x["new"]))

    passed_after = sum(1 for c in data if c.get("total_score", 0) >= 50)

    # Сохраняем
    with open(MAIN_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("=" * 80)
    print("📊 ПЕРЕСЧЁТ СКОРИНГА — ГОСЗАКУПКИ (Блок GZ)")
    print("=" * 80)
    print(f"\n   Всего компаний:              {len(data)}")
    print(f"   Получили бонус:              {updated}")
    print(f"   Без бонуса:                  {skipped}")
    print(f"   Всего добавлено баллов:      +{total_bonus}")
    print(f"   Passed до:                   {passed_before}")
    print(f"   Passed после:                {passed_after}")
    print(f"   Перешагнули порог 50:        {pushed_over}")
    print(f"\n{'='*80}")
    print("🏆 ТОП-20 ПО БОНУСУ ЗА ГОСЗАКУПКИ:")
    print(f"{'Бонус':>5} | {'Было':>4} → {'Стало':>4} | {'Конт.':>5} | {'Выигр.':>6} | Компания")
    print("-" * 80)
    for m in top_movers[:20]:
        print(f"  +{m['bonus']:2d}  | {m['old']:3d} → {m['new']:3d}  | {m['contracts']:5d} | {m['won']:6d} | {m['name'][:42]}")
    print(f"\n{'='*80}")
    print(f"✅ Файл сохранён: {MAIN_JSON}")
    print(f"   Блок gz_scores добавлен в blocks для каждой компании")


if __name__ == "__main__":
    main()
