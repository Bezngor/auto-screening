#!/usr/bin/env python3
"""
gz_collector.py — Сбор данных о госзакупках с Rusprofile Premium.

Для каждой компании из all_companies_scored.json:
  1. Вытаскиваем ID (или ИНН) из обогащённых данных
  2. Через HTTP-запрос /gz/{id} парсим: кол-во контрактов, статусы, суммы, заказчики
  3. Сохраняем поле government_contracts в JSON

Запуск:
  python3 scripts/gz_collector.py

Зависимости: только стандартная библиотека Python
"""
import urllib.request
import urllib.error
import ssl
import re
import json
import time
import os
import sys

# ───────────── Config ─────────────
COOKIES = (
    "sessid=5fae6559e93aaf8172c5102f53c526c3; "
    "_gb_id=7690616072502510684; "
    "email=bezngor%40gmail.com; "
    "login=%7B%22email%22%3A%22bezngor%40gmail.com%22%2C%22has_password%22%3Atrue%2C%22phone%22%3A%22%2B79192263720%22%2C%22latest%22%3A%22email%22%7D; "
    "_sp_id.6279=3567a264-d2bb-4822-b126-abe99a9c2cef.1778754281.5.1778901467.1778861257.48549595-2bb7-48fb-90be-3db879151578.b508a4d7-325c-4721-9668-bc7be24fcb83.c0779ec2-cb3a-498d-829d-732835551fcb.1778897795288.156; "
    "__Host-csrf-token=2875e5903f108bd5ed2e4660556e8f04::2617baf114316693e0823a6bda58891983a1fc61213f6655d748f4d94cefa871"
)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Cookie": COOKIES,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
}
MAIN_JSON = "/home/user/projects/auto-screening/data/merged/all_companies_scored.json"
ENRICHED_JSON = "/home/user/projects/auto-screening/data/enriched/enriched_155.json"
GZ_OUTPUT = "/home/user/projects/auto-screening/data/merged/gz_enriched.json"

ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE


def fetch(url, retries=2):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            resp = urllib.request.urlopen(req, timeout=20, context=ssl_ctx)
            return ("ok", resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ("no_data", None)
            if attempt < retries - 1:
                time.sleep(2)
                continue
            return ("error", str(e))
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(2)
                continue
            return ("error", str(e))
    return ("error", "Exhausted retries")


def parse_gz_page(html):
    """Извлекает статистику госзакупок из HTML страницы /gz/{id}"""
    # Удаляем скрипты и стили для чистоты текста
    clean = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
    clean = re.sub(r'<style[^>]*>.*?</style>', '', clean, flags=re.DOTALL)
    text = re.sub(r'<[^>]+>', ' ', clean)
    text = re.sub(r'\s+', ' ', text).strip()

    result = {
        "total_contracts": 0,
        "total_amount_summary": "",
        "won_contracts": 0,
        "lost_contracts": 0,
        "won_amount": "",
        "active_contracts": 0,
        "completed_contracts": 0,
        "categories": [],
        "main_customers": [],
        "contracts": [],
    }

    # -- Найдено N закупок --
    found_m = re.search(r'Найдено\s+(\d+)\s+закупк', text)
    if found_m:
        result["total_contracts"] = int(found_m.group(1))

    # -- Выиграно / Проиграно --
    won_m = re.search(r'Выиграно\s*(\d[\d\s]*)?', text)
    if won_m:
        result["won_contracts"] = int(re.sub(r'\s', '', won_m.group(1))) if won_m.group(1) else 0
    lost_m = re.search(r'Проиграно\s*(\d[\d\s]*)?', text)
    if lost_m:
        result["lost_contracts"] = int(re.sub(r'\s', '', lost_m.group(1))) if lost_m.group(1) else 0

    # -- Категории закупок --
    cat_section = re.search(r'Категория закупки(.*?)(?:Заказчики|Поиск|$)', text, re.DOTALL)
    if cat_section:
        cats = re.findall(r'([А-Яа-я\s\-]{3,50})\s+(\d[\d\s,]*\d)\s*тыс', cat_section.group(1))
        for name, amount in cats:
            result["categories"].append({"name": name.strip(), "amount_k": amount.strip()})

    # -- Заказчики --
    cust_section = re.search(r'Заказчики(.*?)(?:Поиск|Сортировка|$)', text, re.DOTALL)
    if cust_section:
        customers = re.findall(r'([А-Яа-я\"\s\-]{5,80})\s+(\d[\d\s,]*\d)\s*тыс', cust_section.group(1))
        for name, amount in customers:
            result["main_customers"].append({"name": name.strip(), "amount_k": amount.strip()})

    # -- Сумма выигранных --
    # Ищем первую внятную сумму
    amt_m = re.search(r'(?:Сумма|Выиграно)\s+(?:в руб\.)?\s*([\d\s,]+)\s*(тыс|млн)?', text)
    if amt_m:
        result["total_amount_summary"] = f"{amt_m.group(1)} {amt_m.group(2) or ''} руб.".strip()

    won_amt = re.search(r'Выиграно\s+(\d[\d\s,.]*)\s*(тыс|млн)?', text)
    if won_amt:
        result["won_amount"] = f"{won_amt.group(1)} {won_amt.group(2) or ''} руб.".strip()

    # -- Отдельные контракты (парсим из HTML подробнее) --
    # Ищем блоки контрактов
    contract_blocks = re.findall(
        r'(?:Исполнение завершено|Исполняется|Расторгнут|Приостановлен)[^<]{0,300}?'
        r'Контракт\s*№\s*([^\s<]+)',
        html, re.DOTALL
    )

    # Простой подсчёт статусов
    result["completed_contracts"] = len(re.findall(r'Исполнение завершено', html))
    result["active_contracts"] = len(re.findall(r'Исполняется', html))

    # Суммы из контрактов
    sums = re.findall(r'Цена\s+([\d\s]+)\s*руб', clean)
    if sums:
        result["total_amount_summary"] = f"{sums[0].strip()} руб."

    return result


def enrich_with_gz(main_data, enriched_data):
    """Проходит по компаниям в main_data, для каждой собирает госзакупки"""
    # Строим карту ИНН→ID из enriched
    inn_to_id = {}
    for ec in enriched_data:
        inn = ec.get("inn", "")
        if inn:
            inn_to_id[inn] = ec.get("id", "")

    stats = {"total": 0, "with_gz": 0, "total_contracts": 0, "total_won": 0, "errors": 0}

    for i, company in enumerate(main_data):
        inn = company.get("inn", "")
        company_id = inn_to_id.get(inn, "")

        if not company_id:
            company["government_contracts"] = {"error": "Нет ID Rusprofile"}
            stats["errors"] += 1
            continue

        html = fetch(f"https://www.rusprofile.ru/gz/{company_id}")
        status, content = html
        if status == "error":
            company["government_contracts"] = {"error": f"Ошибка: {content}"}
            stats["errors"] += 1
            continue
        elif status == "no_data":
            company["government_contracts"] = {
                "total_contracts": 0,
                "total_amount_summary": "",
                "won_contracts": 0,
                "lost_contracts": 0,
                "won_amount": "",
                "active_contracts": 0,
                "completed_contracts": 0,
                "categories": [],
                "main_customers": [],
                "note": "Нет данных (404 — компания не участвует в госзакупках)"
            }
            stats["total"] += 1
            name = company.get("name", "?")[:35]
            print(f"  [{i+1}/{len(main_data)}] ⬜ {name:35s} | нет госзакупок (404)")
            continue

        gz_data = parse_gz_page(content)
        company["government_contracts"] = gz_data

        stats["total"] += 1
        if gz_data["total_contracts"] > 0:
            stats["with_gz"] += 1
            stats["total_contracts"] += gz_data["total_contracts"]
            stats["total_won"] += gz_data["won_contracts"]

        name = company.get("name", "?")[:35]
        tc = gz_data["total_contracts"]
        won = gz_data["won_contracts"]
        amt = gz_data["total_amount_summary"][:20] if gz_data["total_amount_summary"] else "-"
        icon = "🏛️" if tc > 0 else ("❌" if "error" in gz_data else "⬜")
        print(f"  [{i+1}/{len(main_data)}] {icon} {name:35s} | контрактов: {tc} | выиграно: {won} | сумма: {amt}")

        if i % 40 == 0 and i < len(main_data) - 1:
            time.sleep(0.5)

    return stats


def main():
    os.makedirs(os.path.dirname(MAIN_JSON), exist_ok=True)

    # Загружаем main и enriched
    with open(MAIN_JSON, "r", encoding="utf-8") as f:
        main_data = json.load(f)
    with open(ENRICHED_JSON, "r", encoding="utf-8") as f:
        enriched_data = json.load(f)

    print(f"📦 Загружено: {len(main_data)} компаний (main) + {len(enriched_data)} (enriched)")
    print(f"{'='*80}")
    print()

    stats = enrich_with_gz(main_data, enriched_data)

    # Сохраняем обновлённый main JSON
    with open(MAIN_JSON, "w", encoding="utf-8") as f:
        json.dump(main_data, f, ensure_ascii=False, indent=2)

    # Сохраняем отдельный GZ-report
    gz_report = []
    for c in main_data:
        gz = c.get("government_contracts", {})
        if gz and isinstance(gz, dict) and gz.get("total_contracts", 0) > 0:
            gz_report.append({
                "name": c.get("name"),
                "inn": c.get("inn"),
                "score": c.get("total_score"),
                "government_contracts": gz,
            })
    with open(GZ_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(gz_report, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*80}")
    print(f"📊 ИТОГИ СБОРА ГОСЗАКУПОК:")
    print(f"   Всего проверено:       {stats['total']}")
    print(f"   Есть госзакупки:       {stats['with_gz']}")
    print(f"   Всего контрактов:      {stats['total_contracts']}")
    print(f"   Всего выиграно:        {stats['total_won']}")
    print(f"   Ошибок:                {stats['errors']}")
    print(f"   GZ-отчёт:              {GZ_OUTPUT}")
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
