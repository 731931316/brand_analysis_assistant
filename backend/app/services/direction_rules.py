from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from app.core.config import PROJECT_ROOT

DIRECTION_DEFINITIONS_PATH = (
    PROJECT_ROOT / "backend" / "app" / "rules" / "direction_definitions.yaml"
)


class DirectionDefinition(BaseModel):
    direction_code: str
    direction_name: str
    tag_codes: list[str]
    selling_point_codes: list[str]


class DirectionDefinitions(BaseModel):
    directions: list[DirectionDefinition]


@lru_cache
def load_direction_definitions(
    path: Path = DIRECTION_DEFINITIONS_PATH,
) -> DirectionDefinitions:
    with path.open(encoding="utf-8") as file:
        payload = yaml.safe_load(file)
    return DirectionDefinitions.model_validate(payload)
