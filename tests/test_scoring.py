import pandas as pd

from analysis.scoring import score_leading_stocks


def test_score_leading_stocks_combines_sources():
    frame_0186 = pd.DataFrame(
        [
            {
                "code": "0001",
                "name": "Alpha Corp",
                "rank": 1,
                "rank_change": -1,
                "change_rate": 3.5,
            },
            {
                "code": "0002",
                "name": "Beta Inc",
                "rank": 2,
                "rank_change": 0,
                "change_rate": -1.0,  # filtered out
            },
        ]
    )
    frame_0198 = pd.DataFrame(
        [
            {
                "code": "0001",
                "name": "Alpha Corp",
                "rank": 5,
                "trend_flag": "▲",
                "direction_flag": "↑",
            },
            {
                "code": "0003",
                "name": "Gamma Ltd",
                "rank": 1,
                "trend_flag": " ",
                "direction_flag": "▼",  # filtered
            },
        ]
    )

    weights = {
        "rank_0186": 1.0,
        "rank_change_0186": 1.0,
        "change_rate_0186": 2.0,
        "rank_0198": 1.0,
        "trend_0198": 1.0,
        "direction_0198": 1.0,
    }

    results = score_leading_stocks(frame_0186, frame_0198, weights, top_n=5)

    assert len(results) == 1
    alpha = results[0]
    assert alpha.code == "0001"
    # Change rate with weight 2 should dominate.
    assert alpha.score > 10
    assert "change_rate_0186" in alpha.contributions
