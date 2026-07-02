import easyocr
import numpy as np
from typing import List, Dict, Any, Tuple

class OCREngine:
    def __init__(self, languages: List[str] = None, gpu: bool = True):
        """
        Initializes the EasyOCR reader.
        Args:
            languages: List of language codes, default is ['en'].
            gpu: If True, EasyOCR will use GPU if available.
        """
        if languages is None:
            languages = ['en']
        self.reader = easyocr.Reader(languages, gpu=gpu)

    def preprocess_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Preprocesses an image frame to improve OCR text detection.
        Performs basic NumPy contrast stretching.
        """
        # Ensure frame is 8-bit unsigned int
        if frame.dtype != np.uint8:
            # Normalize to 0-255 range
            f_min = frame.min()
            f_max = frame.max()
            if f_max > f_min:
                frame = ((frame - f_min) / (f_max - f_min) * 255.0).astype(np.uint8)
            else:
                frame = frame.astype(np.uint8)
        
        # If image is grayscale [H, W], convert to [H, W, 3] by copying channels
        # as EasyOCR works best with 3-channel input
        if len(frame.shape) == 2:
            frame = np.stack([frame] * 3, axis=-1)
            
        return frame

    def detect_text(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Runs text detection and recognition on an image frame.
        Returns a list of dicts:
            {
                "text": str,
                "box": list of 4 points [(x1, y1), (x2, y2), (x3, y3), (x4, y4)],
                "confidence": float,
                "bbox_xyxy": Tuple[int, int, int, int] (xmin, ymin, xmax, ymax)
            }
        """
        processed_frame = self.preprocess_frame(frame)
        
        # Run EasyOCR
        # readtext returns: [ ( [box_coords], text, confidence ) ]
        raw_results = self.reader.readtext(processed_frame)
        
        results = []
        for box, text, confidence in raw_results:
            # box coordinates are: [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
            xs = [point[0] for point in box]
            ys = [point[1] for point in box]
            xmin, xmax = int(min(xs)), int(max(xs))
            ymin, ymax = int(min(ys)), int(max(ys))
            
            results.append({
                "text": text,
                "box": box,
                "confidence": float(confidence),
                "bbox_xyxy": (xmin, ymin, xmax, ymax)
            })
            
        return results
