from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel

from app.core.config import PROJECT_ROOT
from app.schemas.product import FabricRecommendation, ProductSummaryResponse

FABRIC_RULES_PATH = PROJECT_ROOT / "backend" / "app" / "rules" / "fabric_recommendation_rules.yaml"


class FabricRuleWhen(BaseModel):
    categories: list[str]
    required_directions: list[str]
    min_direction_score: float = 0


class FabricRuleRecommendation(BaseModel):
    fabric_direction: str
    applicable_categories: list[str]
    recommended_material_or_process: str
    evidence_conditions: list[str]
    risks_and_validation: list[str]


class FabricRule(BaseModel):
    rule_id: str
    when: FabricRuleWhen
    recommendation: FabricRuleRecommendation


class FabricRules(BaseModel):
    rules: list[FabricRule]


@lru_cache
def load_fabric_rules(path: Path = FABRIC_RULES_PATH) -> FabricRules:
    with path.open(encoding="utf-8") as file:
        payload = yaml.safe_load(file)
    return FabricRules.model_validate(payload)


class FabricRecommendationService:
    def recommend(self, summary: ProductSummaryResponse) -> list[FabricRecommendation]:
        category_codes = set(summary.query_scope.category_codes)
        direction_scores = {
            direction.direction_code: direction.score for direction in summary.top_directions
        }
        recommendations: list[FabricRecommendation] = []

        for rule in load_fabric_rules().rules:
            if not category_codes.intersection(rule.when.categories):
                continue
            matched_scores = [
                direction_scores.get(direction_code, 0)
                for direction_code in rule.when.required_directions
            ]
            if not matched_scores or max(matched_scores) < rule.when.min_direction_score:
                continue
            recommendations.append(
                FabricRecommendation(
                    rule_id=rule.rule_id,
                    **rule.recommendation.model_dump(),
                )
            )

        return recommendations
