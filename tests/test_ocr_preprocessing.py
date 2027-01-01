import io

import cv2
import numpy as np
from PIL import Image, ImageDraw

from app.pipeline.preprocessing import (
    preprocess_document_image,
    quality_gate,
)


def _png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_quality_gate_rejects_a_blurry_uniform_image():
    image = np.full((100, 160, 3), 220, dtype=np.uint8)
    blurred = cv2.GaussianBlur(image, (31, 31), 0)
    png = cv2.imencode(".png", blurred)[1].tobytes()

    quality = quality_gate(png)

    assert quality.status == "reject"
    assert quality.blur_score < 100.0
    assert "blurry" in quality.message.lower()


def test_quality_gate_accepts_sharp_document_like_image():
    image = Image.new("L", (160, 100), 255)
    draw = ImageDraw.Draw(image)
    for y in range(15, 85, 12):
        draw.rectangle((15, y, 145, y + 3), fill="black")
    png = _png_bytes(image)

    quality = quality_gate(png)

    assert quality.status == "ok"
    assert quality.blur_score >= 100.0


def test_preprocessing_returns_normalized_rgb_png():
    image = Image.new("RGB", (120, 80), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((10, 10, 110, 20), fill="black")
    draw.rectangle((10, 30, 110, 40), fill="black")

    result = preprocess_document_image(_png_bytes(image))

    assert result.image_png.startswith(b"\x89PNG")
    with Image.open(io.BytesIO(result.image_png)) as processed:
        assert processed.mode == "RGB"
        assert processed.size[0] > 0
        assert processed.size[1] > 0
    assert 0.0 <= result.quality.brightness_mean <= 255.0
