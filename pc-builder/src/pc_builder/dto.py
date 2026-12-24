from enum import Enum
from pydantic import BaseModel, Field, model_validator
from typing import Self

class BuildGoal(str, Enum):
    GAMES = "games"
    VIDEO_EDITING = "video_editing"
    OFFICE_WORK = "office_work"
    PROGRAMMING = "programming"
    RENDERING = "render"
    SERVER = "server"
    ML = "ml"

class Resolution(str, Enum):
    FHD = "1080p"
    QHD = "1440p"
    UHD = "4k"


class GamingRequirements(BaseModel):
    resolution: Resolution | None = Field(
        default=None,
        description=(
            "Monitor resolution the user plays at. "
            "'Full HD' or '1920x1080' -> 1080p; '2K', 'QHD', '2560x1440' "
            "or ultrawide '3440x1440' -> 1440p; '4K' or '3840x2160' -> 4k. "
            "Null if the user did not say."
        ),
    )
    refresh_rate_hz: int | None = Field(
        default=None,
        gt=0,
        description=(
            "Monitor refresh rate in Hz, or the frame rate the user wants: "
            "'144 Hz' -> 144, 'I want 240 fps' -> 240. Null if the user did not say."
        ),
    )
    games: list[str] = Field(
        default_factory=list,
        description=(
            "Games the user named, one per item, with the usual title: "
            "'киберпанк' -> 'Cyberpunk 2077', 'кс' -> 'Counter-Strike 2'. "
            "Empty if no games were named."
        ),
    )



class BuildRequest(BaseModel):
    summary: str = Field(
        description=(
            "One message, 1-3 sentences, that restates the whole request as you understood it: "
            "goal, budget, and the main wishes and limits. It is shown to the user to confirm. "
            "Use only what the user said or what follows directly from it; "
            "do not name specific parts here. Write answer in user's language."
        )
    )
    budget_from: int | None = Field(
        gt=0,
        description=(
            "Lower bound of the budget in USD, a whole number. "
            "'k' or 'к' means thousand: '1.5k' = 1500. "
            "'1000-1500' -> 1000. 'around 1500' -> 1350 (minus 10%). "
            "Null if the user gave only a maximum ('up to 1500') or no budget at all."
        ),
    )
    budget_to: int | None = Field(
        gt=0,
        description=(
            "Upper bound of the budget in USD, a whole number; the build must not cost more. "
            "'up to 1500' -> 1500. '1000-1500' -> 1500. "
            "'1500 or a bit more' and 'around 1500' -> 1650 (plus 10%). "
            "Null if the user gave no maximum. If no budget is given at all, "
            "leave both bounds null and add a question about the budget to missing_info."
        ),
    )
    goals: list[BuildGoal] = Field(
        default_factory=list,
        description=(
            "What the computer will be used for. Map concrete tasks to these values: "
            "a named game -> games, Premiere or DaVinci -> video_editing, "
            "Blender or 3D -> render, home lab or hosting -> server, "
            "training models, running local LLMs or PyTorch -> ml. "
            "Several values are allowed. If the use is unclear, leave the list empty "
            "and add a question about it to missing_info."
        ),
    )
    gaming: GamingRequirements | None = Field(
        default=None,
        description=(
            "Gaming details: resolution, refresh rate, games. "
            "Fill it only when 'games' is in goals; otherwise null."
        ),
    )
    preferences: list[str] = Field(
        default_factory=list,
        description=(
            "Soft wishes the user stated: the build is still fine without them, "
            "and they are dropped first when the budget is short. "
            "Examples: 'AMD over Intel', 'white case', 'RGB', 'quiet'. One wish per item."
            "Write to this field only in English."
        ),
    )
    constraints: list[str] = Field(
        default_factory=list,
        description=(
            "Hard limits the user stated: a build that breaks one is rejected. "
            "Examples: 'Mini-ITX only', 'reuse my current RTX 3060', 'no used parts', "
            "'must fit under a desk 40 cm high'. One limit per item. "
            "The budget goes in budget_from/budget_to, not here."
            "Write to this field only in English."
        ),
    )
    missing_info: list[str] = Field(
        default_factory=list,
        description=(
            "Questions to ask the user, one per item, written in the user's language. "
            "Only ask about things that change which parts get chosen: "
            "budget, goal, monitor resolution and refresh rate, which games or programs, "
            "parts the user already has. Do not ask about what you can infer "
            "or what is already filled in another field. "
            "Empty if the request is clear enough to build."
            "Write to this field on user's language"
        ),
    )

    @model_validator(mode="after")
    def check_budget_range(self) -> Self:
        if self.budget_from is None or self.budget_to is None:
            return self

        if self.budget_from > self.budget_to:
            raise ValueError("budget_to must be greater than budget_from")
        return self

    @model_validator(mode="after")
    def check_is_gaming_build(self) -> Self:
        if self.gaming is not None and BuildGoal.GAMES not in self.goals:
            raise ValueError("we don't need gaming requirements if this build not for games")
        return self
