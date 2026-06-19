from typing import Callable, Optional
from PIL import Image
from .ocr import OCREngine

# Handler signature: (image, ocr, condition_value) -> bool
ConditionHandler = Callable[[Image.Image, OCREngine, object], bool]

_REGISTRY: dict[str, ConditionHandler] = {}


def _register(name: str):
    def decorator(fn: ConditionHandler):
        _REGISTRY[name] = fn
        return fn
    return decorator


@_register('screen_contains')
def _contains(image: Image.Image, ocr: OCREngine, value: str) -> bool:
    return value.lower() in ocr.full_text(image).lower()


@_register('screen_number_eq')
def _eq(image: Image.Image, ocr: OCREngine, value: dict) -> bool:
    n = ocr.extract_number_after_label(image, value['label'])
    return n is not None and n == value['value']


@_register('screen_number_gt')
def _gt(image: Image.Image, ocr: OCREngine, value: dict) -> bool:
    n = ocr.extract_number_after_label(image, value['label'])
    return n is not None and n > value['value']


@_register('screen_number_gte')
def _gte(image: Image.Image, ocr: OCREngine, value: dict) -> bool:
    n = ocr.extract_number_after_label(image, value['label'])
    return n is not None and n >= value['value']


@_register('screen_number_lt')
def _lt(image: Image.Image, ocr: OCREngine, value: dict) -> bool:
    n = ocr.extract_number_after_label(image, value['label'])
    return n is not None and n < value['value']


@_register('screen_number_lte')
def _lte(image: Image.Image, ocr: OCREngine, value: dict) -> bool:
    n = ocr.extract_number_after_label(image, value['label'])
    return n is not None and n <= value['value']


class RuleEngine:
    def __init__(self, ocr: OCREngine):
        self._ocr = ocr

    def evaluate(self, image: Image.Image, rules: list[dict]) -> Optional[dict]:
        for rule in rules:
            if self._matches(image, rule):
                return rule
        return None

    def _matches(self, image: Image.Image, rule: dict) -> bool:
        for condition in rule.get('conditions', []):
            for cond_type, cond_value in condition.items():
                handler = _REGISTRY.get(cond_type)
                if handler is None:
                    raise ValueError(f"Unknown condition type: '{cond_type}'")
                if not handler(image, self._ocr, cond_value):
                    return False
        return True
