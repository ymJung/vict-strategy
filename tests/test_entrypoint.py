from datetime import datetime
from pathlib import Path
from unittest import mock

import pandas as pd

from entrypoint import run_once
from settings import Settings, TelegramConfig
from kiwoom.client import StaticKiwoomClient, TR_0186, TR_0198


class DummyNotifier:
    def __init__(self):
        self.messages = []

    def send_message(self, text: str) -> None:
        self.messages.append(text)


@mock.patch("core.environment.ensure_runtime_environment")
@mock.patch("notifier.telegram.TelegramNotifier.send_message")
def test_run_once_builds_report(mock_send, mock_env, tmp_path, monkeypatch):
    frame_0186 = pd.DataFrame(
        [
            {
                "code": "0001",
                "name": "Alpha Corp",
                "rank": 1,
                "rank_change": -1,
                "change_rate": 5.0,
            }
        ]
    )
    frame_0198 = pd.DataFrame(
        [
            {
                "code": "0001",
                "name": "Alpha Corp",
                "rank": 2,
                "trend_flag": "▲",
                "direction_flag": "↑",
            }
        ]
    )
    client = StaticKiwoomClient(
        responses={TR_0186: frame_0186, TR_0198: frame_0198},
    )

    theme_path = tmp_path / "themes.xlsx"
    pd.DataFrame([["AI"], ["Alpha Corp"]]).to_excel(
        theme_path, header=False, index=False
    )

    settings = Settings(
        theme_db_path=theme_path,
        log_path=tmp_path / "logs",
        telegram=TelegramConfig(token_a=None, chat_id=None),
    )

    message = run_once(client, settings=settings)

    assert "[주도주 Top10]" in message
    assert "[주도테마 Top10]" in message
    # CSV logs should exist
    log_files = list((tmp_path / "logs").glob("*.csv"))
    assert log_files, "CSV logs were not written"
