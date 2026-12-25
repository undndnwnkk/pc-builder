from evals.scoring import score
from pc_builder.dto import BuildRequest

def test_score_normal() -> None:
    data = {
        "summary": "doesn't matter now",
        "budget_from": 2000,
        "budget_to": 3000,
        "goals": ["games"],
        "gaming": {
            "resolution": "1440p",
            "refresh_rate_hz": 144,
            "games": ["Red Dead Redemption 2", "Counter-Strike 2"]
        },
        "preferences": [],
        "constraints": [],
        "missing_info": []
    }

    expected_data = {
        "budget_from": 2000,
        "budget_to": 3000,
        "goals": ["games"],
        "resolution": "1440p",
        "refresh_rate_hz": 144,
        "games": ["Red Dead Redemption 2", "Counter-Strike 2"],
        "should_ask": False
    }

    build_request = BuildRequest.model_validate(data)
    result = score(expected_data, build_request)
    assert all(result.values()), result

def test_score_order() -> None:
    data = {
        "summary": "doesn't matter now",
        "budget_from": 2000,
        "budget_to": 3000,
        "goals": ["games"],
        "gaming": {
            "resolution": "1440p",
            "refresh_rate_hz": 144,
            "games": ["Red Dead Redemption 2", "Counter-Strike 2"]
        },
        "preferences": [],
        "constraints": [],
        "missing_info": []
    }
    expected_data = {
        "budget_from": 2000,
        "budget_to": 3000,
        "goals": ["games"],
        "resolution": "1440p",
        "refresh_rate_hz": 144,
        "games": ["Counter-Strike 2", "Red Dead Redemption 2"],
        "should_ask": False
    }
    build_request = BuildRequest.model_validate(data)
    result = score(expected_data, build_request)
    assert all(result.values()), result

def test_score_gaming_none() -> None:
    data = {
        "summary": "doesn't matter now",
        "budget_from": 2000,
        "budget_to": 3000,
        "goals": ["games"],
        "gaming": None,
        "preferences": [],
        "constraints": [],
        "missing_info": []
    }

    expected_data = {
        "budget_from": 2000,
        "budget_to": 3000,
        "goals": ["games"],
        "resolution": None,
        "refresh_rate_hz": None,
        "games": [],
        "should_ask": False
    }

    build_request = BuildRequest.model_validate(data)
    result = score(expected_data, build_request)
    assert all(result.values()), result