from app.services.direction_rules import load_direction_definitions


def test_direction_definitions_load_expected_codes() -> None:
    definitions = load_direction_definitions()

    assert {item.direction_code for item in definitions.directions} >= {
        "commuter",
        "comfort",
        "warmth",
    }
