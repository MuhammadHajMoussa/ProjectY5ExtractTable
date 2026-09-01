"""Ingestion preprocessing: deskew and denoise before detection/OCR.

The output of this stage is still a natural RGB image, not a binarized one -
the detection/structure/OCR models downstream (TATR, EasyOCR) are trained on
natural document images, and hard-binarizing before handing them the image
tends to hurt accuracy rather than help it. Binarization is only used locally,
inside the classical line-detection pass in table_detection.py.
"""
import cv2
import numpy as np

from .perspective import fix_perspective


def deskew(image: np.ndarray) -> np.ndarray:
    """Corrects small rotation (a few degrees) typical of scanned/photographed pages.

    Uses cv2.minAreaRect over a thresholded ink mask to estimate the skew angle,
    then rotates the full image to compensate. Large angles are ignored (this is
    a *deskew*, not the full four-point perspective correction in perspective.py).
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)

    coords = cv2.findNonZero(thresh)
    if coords is None or len(coords) < 20:
        return image

    angle = cv2.minAreaRect(coords)[-1]
    # cv2.minAreaRect returns an angle in [-90, 0); normalize to a signed small rotation.
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    # A "deskew" only makes sense for small tilts; anything larger is more likely
    # a mis-detected angle than real page rotation, so leave the image untouched.
    if abs(angle) < 0.1 or abs(angle) > 15:
        return image

    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(
        image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
    )


def denoise(image: np.ndarray) -> np.ndarray:
    """Mild denoising - strong enough to help OCR on noisy scans, gentle enough
    not to blur thin table ruling lines away."""
    return cv2.bilateralFilter(image, d=5, sigmaColor=40, sigmaSpace=40)


def correct_perspective_if_needed(image_path: str, enabled: bool = False) -> np.ndarray | None:
    """Opt-in four-point perspective correction for photographed/heavily skewed
    documents. Off by default - phone-photo robustness is explicit stretch-goal
    territory in the project plan, not part of the default pipeline."""
    if not enabled:
        return None
    return fix_perspective(image_path)


def preprocess(image: np.ndarray) -> np.ndarray:
    """The default preprocessing pipeline applied to every page: deskew then denoise."""
    return denoise(deskew(image))
