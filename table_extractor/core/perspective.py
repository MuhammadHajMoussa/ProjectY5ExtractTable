import cv2
import numpy as np

def resize_image(image, width=1500):
    """
    Resizes an image to a standard width while maintaining the aspect ratio.
    """
    if image is None or image.shape[0] == 0 or image.shape[1] == 0:
        return np.zeros((100, 100, 3), dtype=np.uint8)
    h, w = image.shape[:2]
    ratio = width / float(w)
    height = int(h * ratio)
    return cv2.resize(image, (width, height), interpolation=cv2.INTER_LANCZOS4)

def order_points(pts):
    """
    Sorts the four corner points into a consistent order:
    top-left, top-right, bottom-right, bottom-left.
    """
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect

def four_point_transform(image, pts):
    """
    Applies a perspective warp transformation to an image from the four given points.
    """
    rect = order_points(pts)
    (tl, tr, br, bl) = rect

    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    maxWidth = max(int(widthA), int(widthB))

    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    maxHeight = max(int(heightA), int(heightB))

    if maxWidth <= 0 or maxHeight <= 0:
        return image # Return original image if dimensions are invalid

    dst = np.array([
        [0, 0],
        [maxWidth - 1, 0],
        [maxWidth - 1, maxHeight - 1],
        [0, maxHeight - 1]], dtype="float32")

    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    return warped

def fix_perspective(image_path: str) -> np.ndarray | None:
    """
    Main function for perspective correction. It now uses adaptive thresholding
    to be more robust with colored images and varied lighting.
    """
    try:
        original_image = cv2.imread(image_path)
        if original_image is None:
            print(f"Error: Could not read image from {image_path}")
            return None
        
        image = resize_image(original_image.copy())
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # --- FIX FOR COLORED IMAGES ---
        # Use adaptive thresholding to create a binary image. This is far more
        # robust for images with color backgrounds or varied lighting than
        # the previous Canny edge detector. It turns lines/text into white pixels
        # on a black background, preserving structure regardless of color.
        binary = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
        )

        # Find contours on the robust binary image.
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            print("No contours found after adaptive thresholding. Returning original image.")
            return resize_image(original_image)

        # Find the largest contour with exactly four points, assuming it's the page/table.
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        screen_cnt = None
        for c in contours:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)
            if len(approx) == 4:
                screen_cnt = approx
                break
        
        if screen_cnt is None:
            print("Could not find a 4-point contour. Returning original image without perspective correction.")
            return resize_image(original_image)

        # Apply the perspective transform.
        # The scaling factor is crucial to map points from the resized image back to the original.
        scaling_factor = original_image.shape[1] / image.shape[1]
        warped = four_point_transform(original_image, screen_cnt.reshape(4, 2) * scaling_factor)
        
        return resize_image(warped)

    except Exception as e:
        print(f"Warning: A non-critical error occurred during perspective correction: {e}. Returning original image.")
        try:
            return resize_image(cv2.imread(image_path))
        except:
            return None