"""Yougile configuration — IDs and mapping."""
import os
from pathlib import Path

# Load .env manually (no dotenv dependency)
env_path = Path(__file__).parent.parent / '.env'
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith('#'):
            key, _, val = line.partition('=')
            if key and val:
                os.environ.setdefault(key.strip(), val.strip())

# ─── Auth ───────────────────────────────────────────
API_KEY = os.getenv('YOUGILE_API_KEY')
COMPANY_ID = os.getenv('YOUGILE_COMPANY_ID')

# ─── Project & Board ────────────────────────────────
PROJECT_ID = '707e67b7-5e9b-4f28-b4b8-ce856bbe87e0'
BOARD_ID = 'd5c17a88-36cf-402f-8f70-9f0734137fec'

# ─── Columns (Kanban stages) ────────────────────────
COLUMNS = {
    'new_lead':       'd2c93a91-49e5-4959-828d-f452a612aa8f',  # 🆕 Новый лид
    'outreach_sent':  '77c9006c-89da-4a0c-a287-98b820d76e1c',  # 📤 Outreach отправлен
    'replied':        'b17d3a02-aa75-4ed0-87f6-9876caa0312a',  # 💬 Ответил
    'meeting':        'e0d0f39c-0da1-44bd-906c-abc0a9ffb274',  # 📅 Назначена встреча
    'diagnostics':    '6fdbf1d9-32f2-4d60-a666-28c2abcaffc3',  # 🔍 Проведена диагностика
    'proposal_sent':  '6d8e7c29-0340-45dd-8a03-6027590a21ce',  # 📄 Отправлено предложение
    'closed_won':     '6e81740b-d931-4b4c-beae-b4c001146fd0',  # ✅ Закрыт (успешно)
    'follow_up':      'e00a97a8-e002-4bae-9fb8-966400de3505',  # 🔄 Отложен (follow-up)
    'closed_lost':    '45114fb5-c508-4acf-9496-9263340b8103',  # ❌ Закрыт (отказ)
}

# ─── Column by name (for reverse lookup) ────────────
COLUMN_BY_NAME = {
    '🆕 Новый лид':                 'new_lead',
    '📤 Outreach отправлен':         'outreach_sent',
    '💬 Ответил':                   'replied',
    '📅 Назначена встреча':          'meeting',
    '🔍 Проведена диагностика':      'diagnostics',
    '📄 Отправлено предложение':     'proposal_sent',
    '✅ Закрыт (успешно)':           'closed_won',
    '🔄 Отложен (follow-up)':        'follow_up',
    '❌ Закрыт (отказ)':             'closed_lost',
}

# ─── Color by score tier ────────────────────────────
# Colors: task-primary, task-green, task-yellow, task-gray
CARD_COLORS = {
    'hot':    'task-green',    # 75+
    'warm':   'task-yellow',   # 50-74
    'paused': 'task-gray',     # <50 (shouldn't get here)
}
