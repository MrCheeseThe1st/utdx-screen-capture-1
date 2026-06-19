import re
from dataclasses import dataclass
from typing import Optional
import pytesseract
from PIL import Image


@dataclass
class OCRWord:
    text: str
    confidence: float
    left: int
    top: int
    width: int
    height: int

    @property
    def center(self) -> tuple[int, int]:
        return (self.left + self.width // 2, self.top + self.height // 2)


class OCREngine:
    def __init__(
        self,
        tesseract_path: str,
        psm: int = 6,
        oem: int = 3,
        scale: int = 2,
        threshold: int = 128,
        confidence_min: float = 60.0,
    ):
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        self._psm = psm
        self._oem = oem
        self._scale = scale
        self._threshold = threshold
        self._confidence_min = confidence_min

    def _preprocess(self, image: Image.Image) -> Image.Image:
        img = image.convert('L')
        img = img.point(lambda px: 255 if px > self._threshold else 0)
        w, h = img.size
        return img.resize((w * self._scale, h * self._scale), Image.LANCZOS)

    def extract_words(self, image: Image.Image) -> list[OCRWord]:
        processed = self._preprocess(image)
        config = f'--psm {self._psm} --oem {self._oem}'
        data = pytesseract.image_to_data(
            processed, config=config, output_type=pytesseract.Output.DICT
        )
        words: list[OCRWord] = []
        for i in range(len(data['text'])):
            text = str(data['text'][i]).strip()
            conf = float(data['conf'][i])
            if text and conf >= self._confidence_min:
                words.append(OCRWord(
                    text=text,
                    confidence=conf,
                    left=data['left'][i] // self._scale,
                    top=data['top'][i] // self._scale,
                    width=data['width'][i] // self._scale,
                    height=data['height'][i] // self._scale,
                ))
        return words

    def full_text(self, image: Image.Image) -> str:
        return ' '.join(w.text for w in self.extract_words(image))

    def find_text_center(self, image: Image.Image, target: str) -> Optional[tuple[int, int]]:
        words = self.extract_words(image)
        target_tokens = target.lower().split()
        texts = [w.text.lower() for w in words]
        n = len(target_tokens)
        for i in range(len(texts) - n + 1):
            if texts[i:i + n] == target_tokens:
                span = words[i:i + n]
                left = min(w.left for w in span)
                top = min(w.top for w in span)
                right = max(w.left + w.width for w in span)
                bottom = max(w.top + w.height for w in span)
                return ((left + right) // 2, (top + bottom) // 2)
        return None

    def extract_number_after_label(self, image: Image.Image, label: str) -> Optional[float]:
        text = self.full_text(image)
        pattern = re.compile(
            re.escape(label) + r'\s*[:\-]?\s*(\d+(?:\.\d+)?)', re.IGNORECASE
        )
        m = pattern.search(text)
        return float(m.group(1)) if m else None
