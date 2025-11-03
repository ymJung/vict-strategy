from pathlib import Path

import pandas as pd

from analysis.theme_mapper import (
    assign_themes_to_stocks,
    load_theme_mapping,
    summarise_themes,
)


def create_theme_workbook(path: Path) -> None:
    df = pd.DataFrame(
        [
            ["AI 테마"],
            ["Alpha Corp\nBeta Inc"],
            ["배터리"],
            ["Alpha Corp"],
        ]
    )
    df.to_excel(path, header=False, index=False)


def test_load_theme_mapping(tmp_path):
    workbook_path = tmp_path / "themes.xlsx"
    create_theme_workbook(workbook_path)
    mapping = load_theme_mapping(workbook_path)
    assert "AI 테마" in mapping
    assert "Alpha Corp" in mapping["AI 테마"]


def test_assign_and_summarise(tmp_path):
    workbook_path = tmp_path / "themes.xlsx"
    create_theme_workbook(workbook_path)
    mapping = load_theme_mapping(workbook_path)

    scores = {"Alpha Corp": 10.0, "Beta Inc": 5.0}
    assignments = assign_themes_to_stocks(scores, mapping)
    results = summarise_themes(assignments)

    assert results[0].theme == "AI 테마"
    assert results[0].representative_stock in {"Alpha Corp", "Beta Inc"}
