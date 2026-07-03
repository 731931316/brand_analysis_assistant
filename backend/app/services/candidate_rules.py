from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from app.core.config import PROJECT_ROOT
from app.core.errors import AppError, ErrorCode
from app.schemas.product import CandidateCondition

CANDIDATE_RULES_PATH = PROJECT_ROOT / "backend" / "app" / "rules" / "candidate_condition_rules.yaml"


class CandidateConditionRule(BaseModel):
    intent_code: str
    display_name: str
    aliases: list[str]
    candidate_condition: CandidateCondition
    recommendation_focus: list[str]


class CandidateConditionRules(BaseModel):
    rules: list[CandidateConditionRule]


@lru_cache
def load_candidate_condition_rules(path: Path = CANDIDATE_RULES_PATH) -> CandidateConditionRules:
    with path.open(encoding="utf-8") as file:
        payload = yaml.safe_load(file)
    return CandidateConditionRules.model_validate(payload)


class CandidateConditionService:
    def get_condition(self, intent_code: str) -> CandidateCondition:
        for rule in load_candidate_condition_rules().rules:
            if rule.intent_code == intent_code:
                return rule.candidate_condition
        raise AppError(
            code=ErrorCode.VALIDATION_ERROR,
            message="不支持的候选商品筛选意图",
            status_code=422,
            details={"intent_code": intent_code},
        )
