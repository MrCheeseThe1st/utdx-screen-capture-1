import sys
sys.path.insert(0, 'src')
from PIL import Image, ImageDraw, ImageFont

def _make_text_image(text: str, size=(400, 100)) -> Image.Image:
    img = Image.new('RGB', size, color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((10, 30), text, fill=(0, 0, 0))
    return img

def _make_engine():
    from core.ocr import OCREngine
    return OCREngine(
        tesseract_path=r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        psm=7,
        oem=3,
        scale=2,
        threshold=128,
        confidence_min=0.0,
    )

def test_full_text_detects_simple_string():
    engine = _make_engine()
    img = _make_text_image("Hello World")
    text = engine.full_text(img)
    assert "Hello" in text or "World" in text

def test_extract_words_returns_list():
    engine = _make_engine()
    img = _make_text_image("Speed Boost")
    words = engine.extract_words(img)
    assert isinstance(words, list)

def test_ocr_word_has_center():
    engine = _make_engine()
    img = _make_text_image("Click Me")
    words = engine.extract_words(img)
    for w in words:
        cx, cy = w.center
        assert cx >= 0
        assert cy >= 0

def test_extract_number_after_label():
    engine = _make_engine()
    img = _make_text_image("Wave 15")
    result = engine.extract_number_after_label(img, "Wave")
    assert result == 15.0

def test_find_text_center_returns_coords():
    engine = _make_engine()
    img = _make_text_image("Speed Boost")
    center = engine.find_text_center(img, "Speed")
    if center is not None:
        assert len(center) == 2
        assert center[0] >= 0
        assert center[1] >= 0

def test_find_text_center_missing_returns_none():
    engine = _make_engine()
    img = _make_text_image("Speed Boost")
    result = engine.find_text_center(img, "XYZNOTHERE")
    assert result is None
