import numpy as np
import pydicom
from monai.transforms import MapTransform
from typing import Dict, Any, Union, Optional

from .dicom_utils import (
    load_dicom,
    deidentify_metadata,
    extract_pixel_array,
    update_dicom_pixels
)
from .ocr_engine import OCREngine
from .ner_classifier import NERClassifier

class DeidentifyDicom:
    def __init__(self, ocr_engine: Optional[OCREngine] = None, ner_classifier: Optional[NERClassifier] = None):
        """
        Main orchestrator class for de-identifying medical DICOM images.
        """
        self.ocr_engine = ocr_engine or OCREngine()
        self.ner_classifier = ner_classifier or NERClassifier()

    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        """
        Runs OCR and NER on a single 2D/3D image frame and redacts detected PHI.
        """
        # Create a mutable copy of the frame
        redacted_frame = np.copy(frame)
        
        # Detect text regions
        detections = self.ocr_engine.detect_text(frame)
        
        for det in detections:
            text = det["text"]
            xmin, ymin, xmax, ymax = det["bbox_xyxy"]
            
            # Check if this text block contains PHI
            if self.ner_classifier.is_phi(text):
                # Ensure coordinates are within image boundaries
                h, w = frame.shape[:2]
                x1 = max(0, xmin)
                y1 = max(0, ymin)
                x2 = min(w, xmax)
                y2 = min(h, ymax)
                
                # Black out the pixels in this bounding box
                if len(redacted_frame.shape) == 3:  # RGB/RGBA
                    redacted_frame[y1:y2, x1:x2, :] = 0
                else:  # Grayscale
                    redacted_frame[y1:y2, x1:x2] = 0
                    
        return redacted_frame

    def process_dataset(self, ds: pydicom.dataset.FileDataset) -> pydicom.dataset.FileDataset:
        """
        Full de-identification pipeline for a DICOM dataset:
        1. Anonymizes the metadata tags.
        2. Scans and redacts burned-in PHI in the pixel data.
        """
        # 1. De-identify metadata headers
        ds = deidentify_metadata(ds)
        
        # 2. Extract and redact pixels
        pixel_array, is_multi_frame = extract_pixel_array(ds)
        
        if is_multi_frame:
            # Multi-frame array is typically shaped [num_frames, H, W] or [num_frames, H, W, C]
            num_frames = pixel_array.shape[0]
            modified_frames = []
            
            for i in range(num_frames):
                frame = pixel_array[i]
                redacted_frame = self.process_frame(frame)
                modified_frames.append(redacted_frame)
                
            modified_pixels = np.stack(modified_frames, axis=0)
        else:
            # Single-frame array shaped [H, W] or [H, W, C]
            modified_pixels = self.process_frame(pixel_array)
            
        # 3. Update dataset with redacted pixel array
        update_dicom_pixels(ds, modified_pixels)
        
        return ds


class DeidentifyDicomd(MapTransform):
    def __init__(
        self, 
        keys: Union[str, list], 
        ocr_engine: Optional[OCREngine] = None, 
        ner_classifier: Optional[NERClassifier] = None, 
        allow_missing_keys: bool = False
    ):
        """
        MONAI MapTransform wrapper for integrating de-identification 
        directly into active deep learning dataset loaders.
        """
        super().__init__(keys, allow_missing_keys)
        self.deidentifier = DeidentifyDicom(ocr_engine=ocr_engine, ner_classifier=ner_classifier)

    def __call__(self, data: Dict[str, Any]) -> Dict[str, Any]:
        d = dict(data)
        for key in self.key_iterator(d):
            val = d[key]
            
            if isinstance(val, pydicom.dataset.FileDataset):
                # Process loaded DICOM dataset in place
                d[key] = self.deidentifier.process_dataset(val)
                
            elif isinstance(val, str):
                # If value is a file path, load, process, and return dataset object
                ds = load_dicom(val)
                d[key] = self.deidentifier.process_dataset(ds)
                
            else:
                raise TypeError(
                    f"Unsupported type for de-identification: {type(val)}. "
                    "Expected pydicom FileDataset or file path string."
                )
        return d
