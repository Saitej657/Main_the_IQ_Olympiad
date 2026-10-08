try:
    import cv2
except ImportError:
    cv2 = None
import numpy as np
from PIL import Image

class ImagePreprocessor:
    @staticmethod
    def preprocess_image(image_path: str, output_path: str = None) -> str:
        """
        Preprocesses a page image: checks deskew alignment gently.
        Preserves original clarity and color for Gemini Vision and diagram cropping.
        """
        if cv2 is None:
            return image_path

        img = cv2.imread(image_path, cv2.IMREAD_COLOR)
        if img is None:
            return image_path

        # Quick deskew check on downsampled grayscale
        try:
            h, w = img.shape[:2]
            small = cv2.resize(img, (w // 4, h // 4))
            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

            coords = np.column_stack(np.where(thresh > 0))
            if len(coords) > 100:
                angle = cv2.minAreaRect(coords)[-1]
                if angle < -45:
                    angle = -(90 + angle)
                else:
                    angle = -angle

                if abs(angle) > 1.5:  # Noticeable skew only
                    center = (w // 2, h // 2)
                    M = cv2.getRotationMatrix2D(center, angle, 1.0)
                    img = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                    save_path = output_path or image_path
                    cv2.imwrite(save_path, img)
                    return save_path
        except Exception:
            pass

        return image_path

    @staticmethod
    def detect_and_crop_figures(image_path: str, output_dir: str) -> list[str]:
        """
        Detects non-text image/diagram bounding boxes using OpenCV contours and crops them.
        """
        img = cv2.imread(image_path)
        if img is None:
            return []

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edged = cv2.Canny(blurred, 50, 150)

        # Dilate to merge close components
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (15, 15))
        dilated = cv2.dilate(edged, kernel, iterations=2)

        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cropped_figures = []
        img_h, img_w = img.shape[:2]

        for i, cnt in enumerate(contours):
            x, y, w, h = cv2.boundingRect(cnt)
            # Filter contours that look like diagrams (not tiny text, not full page)
            if w > 100 and h > 100 and (w * h) < (0.7 * img_w * img_h):
                crop = img[y:y+h, x:x+w]
                crop_path = f"{output_dir}/crop_fig_{x}_{y}.png"
                cv2.imwrite(crop_path, crop)
                cropped_figures.append(crop_path)

        return cropped_figures
