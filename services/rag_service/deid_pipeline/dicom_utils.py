import pydicom
import numpy as np
import hashlib
from typing import Tuple, List

def load_dicom(file_path: str) -> pydicom.dataset.FileDataset:
    """Loads a DICOM file from disk."""
    return pydicom.dcmread(file_path)

def save_dicom(ds: pydicom.dataset.FileDataset, file_path: str):
    """Saves a DICOM dataset to disk."""
    ds.save_as(file_path)

def deidentify_metadata(ds: pydicom.dataset.FileDataset, replacement_name: str = "ANONYMIZED_PATIENT") -> pydicom.dataset.FileDataset:
    """
    Cleans metadata headers, replacing identifying tags (PatientName, PatientID) 
    and deleting sensitive dates/ages following DICOM PS3.15 Annex E guidelines.
    It also recursively deletes all manufacturer private tags.
    """
    # 1. Anonymize/Update Patient Identifiers
    if "PatientName" in ds:
        ds.PatientName = replacement_name
        
    if "PatientID" in ds and ds.PatientID:
        # Generate a deterministic patient ID based on the original ID hash
        original_id = str(ds.PatientID).strip()
        hasher = hashlib.sha256(original_id.encode('utf-8'))
        subj_hash = hasher.hexdigest()[:10].upper()
        ds.PatientID = f"SUBJ_{subj_hash}"
    else:
        ds.PatientID = "SUBJ_ANON"

    # 2. List of tags to delete or empty
    tags_to_delete = [
        (0x0010, 0x0030),  # PatientBirthDate
        (0x0010, 0x1010),  # PatientAge
        (0x0010, 0x1040),  # PatientAddress
        (0x0008, 0x0080),  # InstitutionName
        (0x0008, 0x0081),  # InstitutionAddress
        (0x0008, 0x1050),  # PerformingPhysicianName
        (0x0008, 0x0090),  # ReferringPhysicianName
        (0x0008, 0x0050),  # AccessionNumber
        (0x0008, 0x0020),  # StudyDate
        (0x0008, 0x0021),  # SeriesDate
        (0x0008, 0x0022),  # AcquisitionDate
        (0x0008, 0x0023),  # ContentDate
        (0x0008, 0x0030),  # StudyTime
        (0x0008, 0x0031),  # SeriesTime
        (0x0008, 0x0032),  # AcquisitionTime
        (0x0008, 0x0033),  # ContentTime
    ]

    for tag in tags_to_delete:
        if tag in ds:
            del ds[tag]

    # 3. Recursively remove private tags and clean sequences
    def clean_dataset_recursive(dataset):
        private_tags = []
        for element in dataset:
            if element.tag.is_private:
                private_tags.append(element.tag)
            elif element.VR == "SQ":
                for item in element.value:
                    clean_dataset_recursive(item)
        for tag in private_tags:
            del dataset[tag]

    clean_dataset_recursive(ds)
    return ds

def extract_pixel_array(ds: pydicom.dataset.FileDataset) -> Tuple[np.ndarray, bool]:
    """
    Extracts the pixel array from a DICOM dataset.
    Returns:
        (pixel_array, is_multi_frame)
    """
    if "PixelData" not in ds:
        raise ValueError("DICOM file does not contain pixel data.")
    
    pixel_array = ds.pixel_array
    
    # Multi-frame is typically determined by NumberOfFrames tag or length of shape
    is_multi_frame = False
    if "NumberOfFrames" in ds and int(ds.NumberOfFrames) > 1:
        is_multi_frame = True
    elif len(pixel_array.shape) > 3 or (len(pixel_array.shape) == 3 and pixel_array.shape[-1] not in (3, 4)):
        is_multi_frame = True
        
    return pixel_array, is_multi_frame

def update_dicom_pixels(ds: pydicom.dataset.FileDataset, modified_pixels: np.ndarray):
    """
    Overwrites the pixel data in the DICOM dataset with the redacted pixel array.
    """
    # Ensure correct data type match with the original DICOM
    original_dtype = ds.pixel_array.dtype
    if modified_pixels.dtype != original_dtype:
        modified_pixels = modified_pixels.astype(original_dtype)
        
    ds.PixelData = modified_pixels.tobytes()
    # Update height and width tags in case they were modified (should match original)
    if len(modified_pixels.shape) == 2:
        ds.Rows, ds.Columns = modified_pixels.shape
    elif len(modified_pixels.shape) == 3:
        if ds.pixel_array.shape[-1] in (3, 4):  # Single frame RGB/RGBA
            ds.Rows, ds.Columns = modified_pixels.shape[:2]
        else:  # Multi-frame Grayscale
            ds.NumberOfFrames = modified_pixels.shape[0]
            ds.Rows, ds.Columns = modified_pixels.shape[1:3]
    elif len(modified_pixels.shape) == 4:  # Multi-frame RGB/RGBA
        ds.NumberOfFrames = modified_pixels.shape[0]
        ds.Rows, ds.Columns = modified_pixels.shape[1:3]
