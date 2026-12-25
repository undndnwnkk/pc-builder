from src.pc_builder.dto import BuildRequest

def score(expected: dict, actual: BuildRequest) -> dict[str, bool]:
    goals = [goal.lower() for goal in actual.goals]
    games = []
    if actual.gaming is not None:
        games = [game.lower() for game in actual.gaming.games]
    resolution = actual.gaming.resolution if actual.gaming is not None else None
    refresh_rate_hz = actual.gaming.refresh_rate_hz if actual.gaming is not None else None


    return {
        "budget_from": expected["budget_from"] == actual.budget_from,
        "budget_to": expected["budget_to"] == actual.budget_to,
        "goals": set(goals) == set([goal.lower() for goal in expected["goals"]]),
        "resolution": resolution == expected["resolution"],
        "refresh_rate_hz": refresh_rate_hz == expected["refresh_rate_hz"],
        "games": set(games) == set([game.lower() for game in expected["games"]]),
        "should_ask": True if (expected["should_ask"] and len(actual.missing_info) != 0) or (not expected["should_ask"] and len(actual.missing_info) == 0) else False
    }