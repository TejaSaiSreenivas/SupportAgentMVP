"""
WinfoBots MCP Configuration Module
Loads date filters and other configuration settings
"""

import json
from pathlib import Path

# Load configuration from config.json
CONFIG_PATH = Path(__file__).parent / "config.json"

config = {}
if CONFIG_PATH.exists():
    with open(CONFIG_PATH, 'r') as f:
        config = json.load(f)
else:
    # Default configuration
    config = {
        "date_filter": {
            "today": "TRUNC(column_name) = TRUNC(SYSDATE)",
            "yesterday": "TRUNC(column_name) = TRUNC(SYSDATE) - 1",
            "this_week": "TRUNC(column_name) >= TRUNC(SYSDATE, 'IW')",
            "last_week": "TRUNC(column_name) >= TRUNC(SYSDATE, 'IW') - 7 AND TRUNC(column_name) < TRUNC(SYSDATE, 'IW')",
            "this_month": "TRUNC(column_name) >= TRUNC(SYSDATE, 'MM')",
            "last_month": "TRUNC(column_name) >= ADD_MONTHS(TRUNC(SYSDATE, 'MM'), -1) AND TRUNC(column_name) < TRUNC(SYSDATE, 'MM')",
            "this_year": "TRUNC(column_name) >= TRUNC(SYSDATE, 'YYYY')",
            "last_7_days": "column_name >= TRUNC(SYSDATE) - 7",
            "last_30_days": "column_name >= TRUNC(SYSDATE) - 30",
            "last_90_days": "column_name >= TRUNC(SYSDATE) - 90"
        }
    }
