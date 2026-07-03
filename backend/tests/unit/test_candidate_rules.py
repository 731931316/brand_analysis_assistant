import pytest

from app.core.errors import AppError, ErrorCode
from app.services.candidate_rules import CandidateConditionService


def test_candidate_condition_rule_returns_condition() -> None:
    condition = CandidateConditionService().get_condition("anti_pilling_upgrade")

    assert "commuter" in condition.preferred_tags
    assert "anti_pilling" in condition.exclude_selling_points


def test_candidate_condition_rule_rejects_unknown_intent() -> None:
    with pytest.raises(AppError) as error:
        CandidateConditionService().get_condition("unknown")

    assert error.value.code == ErrorCode.VALIDATION_ERROR
