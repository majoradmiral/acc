"""Deterministic OpenCV image normalization and OCR quality gates."""
from __future__ import annotations

import io
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageOps

from app.config import (
    OCR_BLUR_REJECT_VARIANCE,
    OCR_BRIGHT_MEAN_THRESHOLD,
    OCR_DARK_MEAN_THRESHOLD,
)


@dataclass(frozen=True)
class ImageQuality:
    status: str
    blur_score: float
    brightness_mean: float
    message: str


@dataclass(frozen=True)
class PreprocessResult:
    image_png: bytes
    quality: ImageQuality
    deskew_angle: float


def quality_gate(image_data: bytes) -> ImageQuality:
    image = np.frombuffer(image_data, dtype=np.uint8)
    decoded = cv2.imdecode(image, cv2.IMREAD_COLOR)
    if decoded is None:
        return ImageQuality(
            "reject",
            0.0,
            0.0,
            "Image could not be decoded; please retake the document.",
        )

    gray = cv2.cvtColor(decoded, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness_mean = float(gray.mean())

    if blur_score < OCR_BLUR_REJECT_VARIANCE:
        return ImageQuality(
            "reject",
            blur_score,
            brightness_mean,
            "Image is too blurry to read; please retake it with the camera steady.",
        )
    if brightness_mean < OCR_DARK_MEAN_THRESHOLD:
        return ImageQuality(
            "reject",
            blur_score,
            brightness_mean,
            "Image is too dark to read; please retake it in brighter lighting.",
        )
    if brightness_mean > OCR_BRIGHT_MEAN_THRESHOLD:
        return ImageQuality(
            "review",
            blur_score,
            brightness_mean,
            "Image may be overexposed; review text visibility before OCR.",
        )
    return ImageQuality("ok", blur_score, brightness_mean, "")


def _order_points(points: np.ndarray) -> np.ndarray:
    result = np.zeros((4, 2), dtype=np.float32)
    sums = points.sum(axis=1)
    diffs = np.diff(points, axis=1).reshape(-1)
    result[0] = points[np.argmin(sums)]
    result[2] = points[np.argmax(sums)]
    result[1] = points[np.argmin(diffs)]
    result[3] = points[np.argmax(diffs)]
    return result


def _warp_document(image: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 40, 120)
    contours, _ = cv2.findContours(
        edged,
        cv2.RETR_LIST,
        cv2.CHAIN_APPROX_SIMPLE,
    )
    height, width = gray.shape
    image_area = width * height

    for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:10]:
        area = cv2.contourArea(contour)
        if area < image_area * 0.55:
            break
        perimeter = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
        if len(approx) == 4:
            ordered = _order_points(approx.reshape(4, 2))
            (top_left, top_right, bottom_right, bottom_left) = ordered
            target_width = max(
                int(np.linalg.norm(bottom_right - bottom_left)),
                int(np.linalg.norm(top_right - top_left)),
            )
            target_height = max(
                int(np.linalg.norm(top_right - bottom_right)),
                int(np.linalg.norm(top_left - bottom_left)),
            )
            if target_width < 10 or target_height < 10:
                break
            destination = np.array(
                [
                    [0, 0],
                    [target_width - 1, 0],
                    [target_width - 1, target_height - 1],
                    [0, target_height - 1],
                ],
                dtype=np.float32,
            )
            transform = cv2.getPerspectiveTransform(ordered, destination)
            return cv2.warpPerspective(
                image,
                transform,
                (target_width, target_height),
                flags=cv2.INTER_CUBIC,
            )
    return image


def _deskew(image: np.ndarray) -> tuple[np.ndarray, float]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(
        edges,
        1,
        np.pi / 180,
        threshold=80,
        minLineLength=max(20, gray.shape[1] // 8),
        maxLineGap=10,
    )
    if lines is None:
        return image, 0.0

    angles: list[float] = []
    for line in lines[:, 0]:
        x1, y1, x2, y2 = line
        if x2 == x1:
            continue
        angle = float(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
        if -45.0 <= angle <= 45.0:
            angles.append(angle)
    if not angles:
        return image, 0.0

    angle = float(np.median(angles))
    if abs(angle) < 0.25:
        return image, 0.0

    height, width = image.shape[:2]
    center = (width // 2, height // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        image,
        matrix,
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated, angle


def preprocess_document_image(image_data: bytes) -> PreprocessResult:
    with Image.open(io.BytesIO(image_data)) as source:
        normalized = ImageOps.exif_transpose(source).convert("RGB")
    image = cv2.cvtColor(np.asarray(normalized), cv2.COLOR_RGB2BGR)
    deskewed, deskew_angle = _deskew(image)
    image = _warp_document(deskewed)

    denoised = cv2.bilateralFilter(image, 7, 55, 55)
    lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
    lightness, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    lightness = clahe.apply(lightness)
    enhanced = cv2.cvtColor(cv2.merge((lightness, a, b)), cv2.COLOR_LAB2BGR)
    rgb = cv2.cvtColor(enhanced, cv2.COLOR_BGR2RGB)

    success, encoded = cv2.imencode(".png", rgb)
    if not success:
        raise ValueError("could not encode preprocessed image")
    image_png = encoded.tobytes()
    return PreprocessResult(
        image_png=image_png,
        quality=quality_gate(image_png),
        deskew_angle=deskew_angle,
    )
