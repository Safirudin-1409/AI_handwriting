"""
Image preprocessing pipeline using OpenCV.
Prepares handwritten answer sheet images for OCR extraction.
"""

import cv2
import numpy as np
from pathlib import Path


def load_image(image_path: str | Path) -> np.ndarray:
    """Load an image from disk."""
    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"Could not load image: {image_path}")
    return img


def to_grayscale(image: np.ndarray) -> np.ndarray:
    """Convert image to grayscale."""
    if len(image.shape) == 3:
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image


def denoise(image: np.ndarray) -> np.ndarray:
    """Apply non-local means denoising."""
    return cv2.fastNlMeansDenoising(image, h=10, templateWindowSize=7, searchWindowSize=21)


def adaptive_threshold(image: np.ndarray) -> np.ndarray:
    """Apply adaptive thresholding for better text contrast."""
    return cv2.adaptiveThreshold(
        image,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        blockSize=15,
        C=11,
    )


def deskew(image: np.ndarray) -> np.ndarray:
    """Correct slight rotation/skew in the image."""
    coords = np.column_stack(np.where(image > 0))
    if len(coords) < 5:
        return image
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    # Only correct if the skew is small (< 15 degrees)
    if abs(angle) > 15:
        return image
    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        image, rotation_matrix, (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated


def resize_if_large(image: np.ndarray, max_dimension: int = 2000) -> np.ndarray:
    """Resize image if it's too large (keeps aspect ratio)."""
    h, w = image.shape[:2]
    if max(h, w) <= max_dimension:
        return image
    scale = max_dimension / max(h, w)
    new_w, new_h = int(w * scale), int(h * scale)
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


def preprocess_image(image_path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """
    Full preprocessing pipeline.

    Returns:
        (original_image, processed_image) — processed image is optimised for OCR.
    """
    original = load_image(image_path)
    image = resize_if_large(original.copy())

    gray = to_grayscale(image)
    denoised = denoise(gray)

    # We return the denoised grayscale (not thresholded) for EasyOCR
    # because EasyOCR works better on grayscale than binarised images
    processed = denoised

    return resize_if_large(original), processed
