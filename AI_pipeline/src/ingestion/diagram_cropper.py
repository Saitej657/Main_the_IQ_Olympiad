import os
from pathlib import Path
from typing import List, Optional
from PIL import Image

class DiagramCropper:
    """
    Crops diagram and figure regions from high-resolution page images
    using normalized bounding boxes [ymin, xmin, ymax, xmax] (0-1000 scale).
    """

    @staticmethod
    def crop_diagram(
        page_image_path: str,
        bounding_box_norm: List[int],
        output_image_path: str,
        padding_percent: float = 0.02
    ) -> Optional[str]:
        """
        Crops a diagram from page_image_path and saves to output_image_path.
        Returns the resolved output_image_path on success, or None on failure.
        """
        if not bounding_box_norm or len(bounding_box_norm) != 4:
            return None

        ymin, xmin, ymax, xmax = bounding_box_norm

        # Validate bounding box values
        if ymax <= ymin or xmax <= xmin:
            return None
        if not (0 <= ymin <= 1000 and 0 <= ymax <= 1000 and 0 <= xmin <= 1000 and 0 <= xmax <= 1000):
            return None

        try:
            with Image.open(page_image_path) as img:
                img_w, img_h = img.size

                # Convert normalized (0-1000) coordinates to pixels
                top = int((ymin / 1000.0) * img_h)
                left = int((xmin / 1000.0) * img_w)
                bottom = int((ymax / 1000.0) * img_h)
                right = int((xmax / 1000.0) * img_w)

                # Add padding
                pad_w = int((right - left) * padding_percent)
                pad_h = int((bottom - top) * padding_percent)

                left = max(0, left - pad_w)
                top = max(0, top - pad_h)
                right = min(img_w, right + pad_w)
                bottom = min(img_h, bottom + pad_h)

                # Validate crop dimension
                if (right - left) < 20 or (bottom - top) < 20:
                    return None

                cropped = img.crop((left, top, right, bottom))

                out_p = Path(output_image_path)
                out_p.parent.mkdir(parents=True, exist_ok=True)
                cropped.save(str(out_p), format="PNG")

                return str(out_p)

        except Exception as e:
            print(f"Error cropping diagram from {page_image_path} with box {bounding_box_norm}: {e}")
            return None
