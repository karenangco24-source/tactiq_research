
from dataclasses import dataclass, field
from typing import List

import cv2
import numpy as np

TARGET_LONG_SIDE = 1800


@dataclass
class QualityReport:
    blur_score: float
    brightness: float
    contrast: float
    is_acceptable: bool
    warnings: List[str] = field(default_factory=list)


@dataclass
class PreprocessResult:
    resized: np.ndarray
    gray: np.ndarray
    enhanced: np.ndarray
    binary: np.ndarray
    scale: float
    quality: QualityReport


def resize_to_working(img):
    h, w = img.shape[:2]

    scale = TARGET_LONG_SIDE / max(h, w)

    interpolation = (
        cv2.INTER_AREA if scale < 1
        else cv2.INTER_CUBIC
    )

    resized = cv2.resize(
        img,
        None,
        fx=scale,
        fy=scale,
        interpolation=interpolation
    )

    return resized, scale


def to_grayscale(img):
    if img.ndim == 2:
        return img.copy()

    if img.shape[2] == 4:
        return cv2.cvtColor(
            img,
            cv2.COLOR_BGRA2GRAY
        )

    return cv2.cvtColor(
        img,
        cv2.COLOR_BGR2GRAY
    )


def assess_quality(gray):
    blur = float(
        cv2.Laplacian(
            gray,
            cv2.CV_64F
        ).var()
    )

    brightness = float(gray.mean())
    contrast = float(gray.std())

    warnings = []

    if blur < 60:
        warnings.append("Image may be blurry.")

    if brightness < 60:
        warnings.append("Image is dark.")

    elif brightness > 200:
        warnings.append("Image is bright or overexposed.")

    if contrast < 25:
        warnings.append("Image has low contrast.")

    acceptable = (
        blur >= 30
        and contrast >= 15
        and 30 <= brightness <= 230
    )

    return QualityReport(
        blur,
        brightness,
        contrast,
        acceptable,
        warnings
    )


def enhance(gray):
    denoised = cv2.bilateralFilter(
        gray,
        d=7,
        sigmaColor=45,
        sigmaSpace=45
    )

    clahe = cv2.createCLAHE(
        clipLimit=2.5,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(denoised)

    return enhanced


def binarize(enhanced):
    return cv2.adaptiveThreshold(
        enhanced,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        blockSize=31,
        C=7
    )


def preprocess(img):
    resized, scale = resize_to_working(img)

    gray = to_grayscale(resized)

    quality = assess_quality(gray)

    enhanced = enhance(gray)

    binary = binarize(enhanced)

    return PreprocessResult(
        resized=resized,
        gray=gray,
        enhanced=enhanced,
        binary=binary,
        scale=scale,
        quality=quality
    )
