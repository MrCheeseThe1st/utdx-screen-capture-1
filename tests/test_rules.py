import sys
sys.path.insert(0, 'src')
from unittest.mock import MagicMock, patch
from PIL import Image

def _mock_ocr(full_text_return="Wave 10 Speed Boost Damage Up"):
    from core.ocr import OCREngine
    ocr = MagicMock(spec=OCREngine)
    ocr.full_text.return_value = full_text_return
    ocr.extract_number_after_label.side_effect = lambda img, label: (
        10.0 if label == "Wave" else None
    )
    return ocr

def _make_image():
    return Image.new('RGB', (100, 100))

def test_screen_contains_match():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r1", "conditions": [{"screen_contains": "Speed Boost"}],
               "action": {"click_text": "Speed Boost"}}]
    result = engine.evaluate(_make_image(), rules)
    assert result is not None
    assert result['name'] == 'r1'

def test_screen_contains_no_match():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r1", "conditions": [{"screen_contains": "NOTHERE"}],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is None

def test_first_match_wins():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [
        {"name": "first", "conditions": [{"screen_contains": "Speed Boost"}], "action": {"click_text": "Speed Boost"}},
        {"name": "second", "conditions": [{"screen_contains": "Damage Up"}], "action": {"click_text": "Damage Up"}},
    ]
    result = engine.evaluate(_make_image(), rules)
    assert result['name'] == 'first'

def test_number_gte_match():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r1",
               "conditions": [{"screen_number_gte": {"label": "Wave", "value": 5}}],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is not None

def test_number_gte_no_match():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r1",
               "conditions": [{"screen_number_gte": {"label": "Wave", "value": 15}}],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is None

def test_number_eq():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r", "conditions": [{"screen_number_eq": {"label": "Wave", "value": 10}}],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is not None

def test_number_lt():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r", "conditions": [{"screen_number_lt": {"label": "Wave", "value": 11}}],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is not None

def test_number_lte():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r", "conditions": [{"screen_number_lte": {"label": "Wave", "value": 10}}],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is not None

def test_number_gt():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r", "conditions": [{"screen_number_gt": {"label": "Wave", "value": 9}}],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is not None

def test_multiple_conditions_all_must_match():
    from core.rules import RuleEngine
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r",
               "conditions": [
                   {"screen_contains": "Speed Boost"},
                   {"screen_contains": "NOTHERE"},
               ],
               "action": {"click_text": "X"}}]
    assert engine.evaluate(_make_image(), rules) is None

def test_unknown_condition_raises():
    from core.rules import RuleEngine
    import pytest
    engine = RuleEngine(_mock_ocr())
    rules = [{"name": "r", "conditions": [{"unknown_type": "x"}], "action": {"click_text": "X"}}]
    with pytest.raises(ValueError):
        engine.evaluate(_make_image(), rules)
