#!/usr/bin/env python3
"""
Bulk enrich companies from Rusprofile using premium cookies.
v2: Fixed address, revenue, director, contacts parsing.
"""
import urllib.request
import ssl
import re
import json
import time
import os
import html as html_mod

COOKIES = (
    "sessid=5fae6559e93aaf8172c5102f53c526c3; "
    "_gb_id=7690616072502510684; "
    "email=bezngor%40gmail.com; "
    "login=%7B%22email%22%3A%22bezngor%40gmail.com%22%2C%22has_password%22%3Atrue%2C%22phone%22%3A%22%2B79192263720%22%2C%22latest%22%3A%22email%22%7D; "
    "_sp_id.6279=3567a264-d2bb-4822-b126-abe99a9c2cef.1778754281.5.1778901467.1778861257.48549595-2bb7-48fb-90be-3db879151578.b508a4d7-325c-4721-9668-bc7be24fcb83.c0779ec2-cb3a-498d-829d-732835551fcb.1778897795288.156; "
    "__Host-csrf-token=2875e5903f108bd5ed2e4660556e8f04::2617baf114316693e0823a6bda58891983a1fc61213f6655d748f4d94cefa871"
)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Cookie": COOKIES,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
IDS_FILE = "/home/user/projects/auto-screening/data/rusprofile_company_ids.txt"
OUTPUT_DIR = "/home/user/projects/auto-screening/data/enriched"
ssl_ctx = ssl.create_default_context()
ssl_ctx.check_hostname = False
ssl_ctx.verify_mode = ssl.CERT_NONE


def fetch(url, retries=2):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            resp = urllib.request.urlopen(req, timeout=20, context=ssl_ctx)
            return resp.read().decode("utf-8", errors="replace")
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(1)
                continue
            return None
    return None


def parse_company(company_id):
    data = {"id": company_id}
    html = fetch(f"https://www.rusprofile.ru/id/{company_id}")
    if not html:
        return data | {"error": "No response"}
    
    decoded = html_mod.unescape(html)

    # --- Name ---
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", decoded, re.DOTALL)
    if h1:
        data["name"] = re.sub(r"<[^>]+>", "", h1.group(1)).strip()
    if not data.get("name"):
        title = re.search(r"<title>(.*?)</title>", decoded)
        if title:
            data["name"] = title.group(1).replace(" - Rusprofile.ru", "").strip()

    # --- All standard dl/dt/dd pairs ---
    for d in re.findall(r"<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>", decoded, re.DOTALL):
        t = re.sub(r"<[^>]+>", "", d[0]).strip()
        v = re.sub(r"<[^>]+>", "", d[1]).strip()
        if not t or not v:
            continue
        if t == "ИНН/КПП":
            data["inn"] = v.split("/")[0].strip()
        elif t == "ОГРН":
            data["ogrn"] = v
        elif t == "Дата регистрации":
            data["registration_date"] = v
        elif t == "Уставный капитал":
            data["capital"] = v
        elif t == "Юридический адрес":
            data["address"] = v
        elif "Учредител" in t or "Участник" in t:
            data["founders"] = v[:200]
        elif t == "Среднесписочная численность":
            # Extract number: "2025: 119 сотрудников"
            m = re.search(r"(\d{2,5})\s+сотрудник", v)
            if m:
                data["employees"] = m.group(1)

    # If address not found in dt/dd, try from resume-tile
    if "address" not in data or not data.get("address"):
        resume_ps = re.findall(
            r'<p class="resume-tile__text">(.*?)</p>', decoded, re.DOTALL
        )
        if resume_ps:
            first_p = re.sub(r'<[^>]+>', ' ', resume_ps[0])
            first_p = re.sub(r'\s+', ' ', first_p).strip()
            # Extract text between company name (after closing ") and "зарегистрирована"
            addr_m = re.search(r'"\s+(.+?)зарегистрирован', first_p)
            if addr_m:
                data["address"] = addr_m.group(1).strip()
                data["address"] = re.sub(r'\s+', ' ', data["address"]).strip()

    # --- Director from resume-tile ---
    director = re.search(
        r'Руководитель организации[:\s]*[^<]{0,80}?([А-Я][а-я]+\s[А-Я][а-я]+\s[А-Я][а-я]+)',
        html,
    )
    if not director:
        # meta keywords fallback
        meta = re.search(r'<meta name="keywords"[^>]*content="([^"]+)"', html)
        if meta:
            fio = re.search(r"([А-Я][а-я]+\s[А-Я][а-я]+\s[А-Я][а-я]+)", meta.group(1))
            if fio:
                data["director"] = fio.group(1)
    else:
        data["director"] = director.group(1)

    # --- Status ---
    status = re.search(r'company-header__icon[^>]*>\s*([А-Яа-я\s]+)', html)
    if status:
        data["status"] = status.group(1).strip()
    else:
        s2 = re.search(
            r"(Действующая|Ликвидирована|В процессе ликвидации|В процессе банкротства)",
            html,
        )
        if s2:
            data["status"] = s2.group(1)

    # --- Phones from tel: links and contact blocks ---
    phones = re.findall(r'href="tel:([^"]+)"', html)
    if phones:
        data["phones"] = list(set(phones))[:5]
    else:
        # Try phone pattern in contact blocks
        phone_blocks = re.findall(
            r'class="company-info__contact phone[^"]*"[^>]*>.*?([+]?[\d\s()]{7,20})',
            html, re.DOTALL
        )
        if phone_blocks:
            data["phones"] = [p.strip() for p in phone_blocks[:5]]

    # --- Emails ---
    emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", html)
    data["emails"] = list(set(e for e in emails if "bezngor" not in e))[:5]

    # --- Website ---
    site_links = re.findall(
        r'class="company-info__contact site[^"]*"[^>]*>.*?href="(https?://[^"]+)"',
        html, re.DOTALL | re.I
    )
    if site_links:
        data["site"] = site_links[0]

    # OKVED from resume-tile
    okved_match = re.search(
        r'Основным видом деятельности является\s*<a[^>]*>\s*([^<]+)', html
    )
    if okved_match:
        data["okved_main"] = okved_match.group(1).strip()

    # --- Government Contracts ---
    gz_html = fetch(f"https://www.rusprofile.ru/gz/{company_id}")
    if gz_html:
        data["government_contracts"] = parse_gz_page(gz_html)

    # --- Finance page ---
    if fin_html:
        # Revenue: "Выручка" → <span class="num">604</span> млн
        rev_match = re.search(
            r'Выручка</div>\s*<span>\s*<span class="num">([^<]+)</span>\s*([^<]*)',
            fin_html, re.DOTALL
        )
        if rev_match:
            num = rev_match.group(1).strip()
            unit = rev_match.group(2).strip() if rev_match.group(2) else ""
            data["revenue"] = f"{num} {unit} руб.".strip()

        # Profit
        profit_match = re.search(
            r'Чистая прибыль</div>\s*<span>\s*<span class="num">([^<]+)</span>\s*([^<]*)',
            fin_html, re.DOTALL
        )
        if profit_match:
            num = profit_match.group(1).strip()
            unit = profit_match.group(2).strip() if profit_match.group(2) else ""
            data["profit"] = f"{num} {unit} руб.".strip()

    return data


def parse_gz_page(html):
    """Извлекает статистику госзакупок из /gz/{id} HTML"""
    # Удаляем скрипты и стили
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
    }

    # Найдено N закупок
    found_m = re.search(r'Найдено\s+(\d+)\s+закупк', text)
    if found_m:
        result["total_contracts"] = int(found_m.group(1))

    # Выиграно / Проиграно
    won_m = re.search(r'Выиграно\s*(\d[\d\s]*)?', text)
    if won_m and won_m.group(1):
        result["won_contracts"] = int(re.sub(r'\s', '', won_m.group(1)))
    lost_m = re.search(r'Проиграно\s*(\d[\d\s]*)?', text)
    if lost_m and lost_m.group(1):
        result["lost_contracts"] = int(re.sub(r'\s', '', lost_m.group(1)))

    # Категории
    cat_section = re.search(r'Категория закупки(.*?)(?:Заказчики|Поиск|$)', text, re.DOTALL)
    if cat_section:
        cats = re.findall(r'([А-Яа-я\s\-]{3,50})\s+(\d[\d\s,]*\d)\s*тыс', cat_section.group(1))
        for name, amount in cats:
            result["categories"].append({"name": name.strip(), "amount_k": amount.strip()})

    # Заказчики
    cust_section = re.search(r'Заказчики(.*?)(?:Поиск|Сортировка|$)', text, re.DOTALL)
    if cust_section:
        customers = re.findall(r'([А-Яа-я\"\s\-]{5,80})\s+(\d[\d\s,]*\d)\s*тыс', cust_section.group(1))
        for name, amount in customers:
            result["main_customers"].append({"name": name.strip(), "amount_k": amount.strip()})

    # Суммы
    won_amt = re.search(r'Выиграно\s+(\d[\d\s,.]*)\s*(тыс|млн)?', text)
    if won_amt:
        result["won_amount"] = f"{won_amt.group(1)} {won_amt.group(2) or ''} руб.".strip()

    # Статусы
    result["completed_contracts"] = len(re.findall(r'Исполнение завершено', html))
    result["active_contracts"] = len(re.findall(r'Исполняется', html))

    # Сумма из первой попавшейся
    sums = re.findall(r'Цена\s+([\d\s]+)\s*руб', clean)
    if sums:
        result["total_amount_summary"] = f"{sums[0].strip()} руб."

    return result


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(IDS_FILE) as f:
        ids = [line.strip() for line in f if line.strip()]

    print(f"Loaded {len(ids)} company IDs\n{'='*60}")
    results = []

    for i, cid in enumerate(ids, 1):
        data = parse_company(cid)
        results.append(data)
        name = data.get("name", "?")[:35]
        di = data.get("director", "-")[:25]
        ad = data.get("address", "-")[:30]
        rv = data.get("revenue", "-")[:15]
        err = "❌" if "error" in data else "✅"
        print(f"  [{i}/{len(ids)}] {err} {name:35s} | Дир:{di:25s} | Адр:{ad:30s} | Выр:{rv}")
        if i % 25 == 0 and i < len(ids):
            time.sleep(0.3)

    out = os.path.join(OUTPUT_DIR, "enriched_155.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    total = len(results)
    stats = {
        k: sum(1 for r in results if r.get(k)) for k in
        ["phones", "emails", "site", "director", "address", "revenue", "profit", "okved_main"]
    }
    print(f"\n{'='*60}")
    print(f"✅ Done! All {total} companies enriched")
    for k, v in stats.items():
        print(f"   {k}: {v}/{total} ({v/total*100:.0f}%)")
    print(f"   File: {out}")


if __name__ == "__main__":
    main()
