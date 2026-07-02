import re
import asyncio
from pathlib import Path
from typing import List
from loguru import logger
import pandas as pd
from langchain_core.documents import Document
from langchain_community.document_loaders import (
    WebBaseLoader,
    Docx2txtLoader, 
    TextLoader,
    PyMuPDFLoader
)
from bs4 import BeautifulSoup

def clean_ocr_text(text: str) -> str:
    """Remove common social media noise, footers, and normalize whitespace."""
    # List of common boilerplate snippets to remove
    noise_patterns = [
        r"(?i)follow\s+us\s+on\s+social\s+media",
        r"(?i)repost\s+to\s+help\s+others",
        r"(?i)comment\s+below",
        r"(?i)like\s+and\s+share",
        r"(?i)link\s+in\s+bio",
        r"(?i)follow\s+[a-zA-Z0-9_]+\s+for\s+more",
        r"(?i)\|\s+mowka\.in",           # Specific footer noise
        r"(?i)Presented\s+By:?\s+Shubham\s+Kansal", # Specific header noise
        r"(?i)Founder\s+\|\s+Mouka",     # Specific bio noise
    ]

    for pattern in noise_patterns:
        text = re.sub(pattern, "", text)

    # Normalize common OCR artifacts
    text = re.sub(r'\|+', ' ', text)     # Remove stray pipes
    text = re.sub(r'\.\.+', '.', text)   # Normalize multiple dots
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text



from .splitters import get_text_splitter, get_semantic_text_splitter
from .config import DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP
from .models import get_embedding_context_length

def _ocr_pdf_with_rapidocr(path: Path) -> List[Document]:
    try:
        logger.info(f"[_ocr_pdf_with_rapidocr] Starting OCR for {path}")
        
        # Force add site-packages if import fails
        # [MODERN OCR] RapidOCR used as secondary fallback
        from rapidocr_onnxruntime import RapidOCR

        import fitz  # PyMuPDF
        
        logger.info("[_ocr_pdf_with_rapidocr] Imports successful, initializing RapidOCR")
        ocr = RapidOCR()
        logger.info("[_ocr_pdf_with_rapidocr] Opening PDF with PyMuPDF")
        doc = fitz.open(path)
        full_text = []
        
        # [MODERN OCR] Increase resolution to 4x (approx 300-350 DPI) for absolute accuracy
        mat = fitz.Matrix(4, 4) 
        
        pixel_count = 0
        logger.info(f"[_ocr_pdf_with_rapidocr] Processing {len(doc)} pages at 3x resolution")
        for page_num, page in enumerate(doc):
            # Get high-res image from page
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            pixel_count += (pix.width * pix.height)
            
            # Run OCR
            result, _ = ocr(img_data)
            
            if result:
                # result is a list of [box, text, score]
                # Sort by Y (top) then X (left) to maintain natural reading order
                result.sort(key=lambda x: (x[0][0][1], x[0][0][0]))
                page_text = "  ".join([line[1] for line in result])
                
                # Add individual document per page for better granularity
                doc_metadata = {
                    "source": str(path),
                    "page": page_num + 1,
                    "total_pages": len(doc),
                    "ocr": True
                }
                full_text.append(Document(page_content=page_text, metadata=doc_metadata))
                logger.info(f"[_ocr_pdf_with_rapidocr] Page {page_num+1}: Extracted {len(result)} blocks, {len(page_text)} chars")
            else:
                logger.warning(f"[_ocr_pdf_with_rapidocr] Page {page_num+1}: No text detected")
                
        if not full_text:
            logger.warning("[_ocr_pdf_with_rapidocr] No text extracted from any page")
            return []
        
        # CLEANUP & SPLIT: The caller will still split these documents further
        for d in full_text:
            d.page_content = clean_ocr_text(d.page_content)
            
        logger.info(f"[_ocr_pdf_with_rapidocr] Final count: {len(full_text)} pages extracted. Total pixels processed: {pixel_count:,}")
        return full_text
    except ImportError as e:
        logger.error(f"[_ocr_pdf_with_rapidocr] Import error: {e}")
        return []
    except Exception as e:
        logger.error(f"[_ocr_pdf_with_rapidocr] CRITICAL ERROR: {e}", exc_info=True)
        return []

def _load_excel_as_markdown(path: Path) -> List[Document]:
    """Load Excel file and convert sheets to Markdown tables."""
    docs = []
    try:
        # engine='openpyxl' is the most reliable for .xlsx
        dfs = pd.read_excel(path, sheet_name=None, engine='openpyxl')
        for sheet_name, df in dfs.items():
            # Format DataFrame as a Markdown table manually to avoid tabulate dependency
            cols = [str(c) for c in df.columns]
            header_line = "| " + " | ".join(cols) + " |"
            separator_line = "| " + " | ".join(["---"] * len(cols)) + " |"
            row_lines = []
            for _, row in df.iterrows():
                row_str = "| " + " | ".join([str(val) if pd.notna(val) else "" for val in row]) + " |"
                row_lines.append(row_str)
            md_text = "\n".join([header_line, separator_line] + row_lines)
            
            content = f"File: {path.name}\nSheet: {sheet_name}\n\n{md_text}"
            docs.append(Document(
                page_content=content,
                metadata={
                    "source": str(path),
                    "sheet": sheet_name,
                    "type": "excel_table"
                }
            ))
        return docs
    except Exception as e:
        logger.error(f"[_load_excel_as_markdown] Error reading excel {path}: {e}")
        return []

def split_markdown_table(content: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[str]:
    """
    Split a document page content containing a markdown table into chunks,
    such that each chunk contains the sheet/file metadata prefix, the table header/separator,
    and a subset of table data rows. Keeps rows aligned and never split mid-row.
    Supports row-level overlap based on chunk_overlap parameter.
    """
    lines = content.split("\n")
    metadata_lines = []
    header_lines = []
    data_lines = []
    
    in_table = False
    
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|"):
            in_table = True
            if len(header_lines) < 2:
                header_lines.append(line)
            else:
                data_lines.append(line)
        else:
            if not in_table:
                metadata_lines.append(line)
            else:
                if stripped:
                    data_lines.append(line)
                    
    if not header_lines or not data_lines:
        return [content]
        
    prefix = "\n".join(metadata_lines).strip()
    headers = "\n".join(header_lines).strip()
    
    prefix_and_headers = f"{prefix}\n\n{headers}" if prefix else headers
    
    chunks = []
    current_chunk_rows = []
    current_length = len(prefix_and_headers) + 10
    
    row_index = 0
    while row_index < len(data_lines):
        row = data_lines[row_index]
        row_len = len(row) + 1
        
        if current_chunk_rows and (current_length + row_len > chunk_size):
            chunk_content = f"{prefix_and_headers}\n" + "\n".join(current_chunk_rows)
            chunks.append(chunk_content)
            
            # Row-level backtracking for overlap
            overlap_chars = 0
            backtrack_count = 0
            for r in reversed(current_chunk_rows):
                if overlap_chars + len(r) + 1 > chunk_overlap or backtrack_count >= len(current_chunk_rows) // 2:
                    break
                overlap_chars += len(r) + 1
                backtrack_count += 1
                
            if backtrack_count > 0:
                row_index = row_index - backtrack_count
                
            current_chunk_rows = []
            current_length = len(prefix_and_headers) + 10
        else:
            current_chunk_rows.append(row)
            current_length += row_len
            row_index += 1
            
    if current_chunk_rows:
        chunk_content = f"{prefix_and_headers}\n" + "\n".join(current_chunk_rows)
        chunks.append(chunk_content)
        
    return chunks

def _load_dicom_for_rag(path: Path) -> List[Document]:
    """
    Loads an anonymized DICOM file, extracts clinical metadata tags
    and OCR text from pixel arrays to index as a Document.
    """
    try:
        import pydicom
        from deid_pipeline.ocr_engine import OCREngine
        from deid_pipeline.dicom_utils import extract_pixel_array
        
        ds = pydicom.dcmread(str(path))
        
        # 1. Gather clinical metadata
        metadata_lines = []
        modality = ds.get("Modality", "Unknown")
        body_part = ds.get("BodyPartExamined", "Unknown")
        study_desc = ds.get("StudyDescription", "Unknown")
        series_desc = ds.get("SeriesDescription", "Unknown")
        
        metadata_lines.append(f"Modality: {modality}")
        metadata_lines.append(f"Body Part Examined: {body_part}")
        metadata_lines.append(f"Study Description: {study_desc}")
        metadata_lines.append(f"Series Description: {series_desc}")
        
        # 2. Run OCR on pixel arrays to capture clinical annotations (like "APICAL VIEW")
        ocr_text_list = []
        try:
            pixel_array, is_multi_frame = extract_pixel_array(ds)
            ocr_engine = OCREngine(gpu=False)  # CPU-based for worker stability
            
            if is_multi_frame:
                # Run OCR only on a subset of frames to preserve resources
                num_frames = pixel_array.shape[0]
                frames_to_ocr = [0]
                if num_frames > 1:
                    frames_to_ocr.append(num_frames // 2)
                for f_idx in set(frames_to_ocr):
                    frame = pixel_array[f_idx]
                    detections = ocr_engine.detect_text(frame)
                    for det in detections:
                        ocr_text_list.append(det["text"])
            else:
                detections = ocr_engine.detect_text(pixel_array)
                for det in detections:
                    ocr_text_list.append(det["text"])
        except Exception as err:
            logger.warning(f"[_load_dicom_for_rag] Pixel extraction or OCR failed: {err}")
            
        unique_ocr_text = "  ".join(list(set(ocr_text_list)))
        if unique_ocr_text:
            metadata_lines.append(f"Extracted Image Text: {unique_ocr_text}")
            
        content = "\n".join(metadata_lines)
        
        return [Document(
            page_content=content,
            metadata={
                "source": path.name,
                "modality": modality,
                "body_part": body_part,
                "type": "dicom_scan"
            }
        )]
    except Exception as e:
        logger.error(f"[_load_dicom_for_rag] Error reading DICOM {path}: {e}")
        return []

def _load_image_for_rag(path: Path) -> List[Document]:
    """
    Loads an image file, extracts text from it using OCR to index as a Document.
    """
    try:
        from PIL import Image
        import numpy as np
        from deid_pipeline.ocr_engine import OCREngine
        
        img = Image.open(path)
        img_arr = np.array(img)
        
        ocr_engine = OCREngine(gpu=False)  # CPU-based for worker stability
        detections = ocr_engine.detect_text(img_arr)
        
        ocr_text_list = [det["text"] for det in detections]
        unique_ocr_text = "  ".join(list(set(ocr_text_list)))
        
        content = f"Extracted Image Text: {unique_ocr_text}" if unique_ocr_text else ""
        if not content:
            return []
            
        return [Document(
            page_content=content,
            metadata={
                "source": path.name,
                "type": "image_scan"
            }
        )]
    except Exception as e:
        logger.error(f"[_load_image_for_rag] Error reading image {path}: {e}")
        return []

def text_segments_from_file(path: Path, chunk_size: int = DEFAULT_CHUNK_SIZE, chunk_overlap: int = DEFAULT_CHUNK_OVERLAP, config: dict = None) -> List[Document]:
    """Load and split documents from file."""
    ext = path.suffix.lower()
    docs = []
    
    # 1. Load Phase
    try:
        if ext == ".pdf":
            # Phase 15: PDF Table Rescue with pdfplumber
            try:
                import pdfplumber
                logger.info(f"[loaders] Using pdfplumber for {path}")
                with pdfplumber.open(path) as pdf:
                    for i, page in enumerate(pdf.pages):
                        raw_text = page.extract_text()
                        text = raw_text if raw_text is not None else ""
                        
                        tables = page.extract_tables()
                        table_text = ""
                        if tables:
                            for table in tables:
                                if table:
                                    clean_table = [[str(cell) if cell is not None else "" for cell in row] for row in table]
                                    if len(clean_table) > 0:
                                        header = "| " + " | ".join(clean_table[0]) + " |"
                                        separator = "| " + " | ".join(["---"] * len(clean_table[0])) + " |"
                                        rows = ["| " + " | ".join(row) + " |" for row in clean_table[1:]]
                                        table_text += f"\n\n{header}\n{separator}\n" + "\n".join(rows) + "\n"
                        
                        content = f"{text}\n{table_text}" if table_text else text
                        if content and content.strip():
                            docs.append(Document(page_content=content, metadata={"source": str(path), "page": i+1}))
            except (ImportError, Exception) as e:
                logger.warning(f"[loaders] pdfplumber failed ({e}), falling back to PyMuPDF")
                loader = PyMuPDFLoader(str(path))
                docs = loader.load()

            # [PROACTIVE OCR] Check for PDF OCR fallback
            try:
                import fitz
                with fitz.open(path) as pdf_doc:
                    total_pages_file = pdf_doc.page_count
                
                total_chars = sum(len(d.page_content.strip()) for d in docs)
                avg_chars = total_chars / total_pages_file if total_pages_file > 0 else 0
                
                if not docs or avg_chars < 400:
                    logger.info(f"[loaders] PROACTIVE OCR TRIGGERED for {path}. Density: {avg_chars:.1f} chars/pg.")
                    ocr_docs = _ocr_pdf_with_rapidocr(path)
                    if ocr_docs:
                        docs = ocr_docs
            except Exception as ocr_err:
                 logger.error(f"[loaders] OCR check/extraction failed: {ocr_err}")

        elif ext in (".docx", ".doc"):
            loader = Docx2txtLoader(str(path))
            docs = loader.load()
        elif ext in (".html", ".htm"):
            loader = WebBaseLoader(str(path))
            docs = loader.load()
        elif ext in (".txt", ".md", ".csv"):
            loader = TextLoader(str(path), encoding="utf-8")
            docs = loader.load()
        elif ext in (".xlsx", ".xls"):
            docs = _load_excel_as_markdown(path)
        elif ext in (".dcm", ".dicom"):
            docs = _load_dicom_for_rag(path)
        elif ext in (".png", ".jpg", ".jpeg"):
            docs = _load_image_for_rag(path)
        else:
            raise ValueError(f"Unsupported file type '{ext}'.")


    except Exception as e:
        logger.error(f"[loaders] Primary loading failed for {path}: {e}")
        # Final Text Fallback
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
                docs = [Document(page_content=text, metadata={"source": str(path)})]
        except:
            return []

    if not docs:
        return []

    # 2. Process & Clean Phase
    for d in docs:
        if d.metadata.get("type") != "excel_table":
            d.page_content = clean_ocr_text(d.page_content)
        
    # Separate Excel table docs from standard text docs to apply specialized table splitting
    excel_docs = [d for d in docs if d.metadata.get("type") == "excel_table"]
    other_docs = [d for d in docs if d.metadata.get("type") != "excel_table"]
    
    final_docs = []
    
    # Process Excel documents row-by-row keeping headers intact
    for d in excel_docs:
        table_chunks = split_markdown_table(d.page_content, chunk_size, chunk_overlap)
        for chunk_text in table_chunks:
            final_docs.append(Document(page_content=chunk_text, metadata=d.metadata.copy()))
            
    # Process standard text docs with semantic or recursive splitter
    if other_docs:
        use_semantic = config.get("use_semantic", False) if config else False
        if use_semantic:
            logger.info(f"[loaders] Using Semantic Chunking for {path}")
            # Allow threshold overrides from config
            th_type = config.get("semantic_threshold_type", "percentile")
            th_amount = config.get("semantic_threshold_amount", 80.0)
            semantic_splitter = get_semantic_text_splitter(th_type, th_amount)
            semantic_docs = semantic_splitter.split_documents(other_docs)
            
            safe_limit = get_embedding_context_length()
            safety_splitter = get_text_splitter(chunk_size=safe_limit, chunk_overlap=200)
            for d in semantic_docs:
                if len(d.page_content) > safe_limit:
                    final_docs.extend(safety_splitter.split_documents([d]))
                else:
                    final_docs.append(d)
        else:
            text_splitter = get_text_splitter(chunk_size, chunk_overlap)
            final_docs.extend(text_splitter.split_documents(other_docs))
            
    return final_docs

async def segments_from_dynamic_url(url: str, config: dict = None) -> List[Document]:
    """Load and split documents from URL using Playwright for dynamic content."""
    try:
        from playwright.async_api import async_playwright
        logger.info(f"[loaders] Loading dynamic URL: {url}")
        
        async with async_playwright() as p:
            # Launch headless browser
            browser = await p.chromium.launch(headless=True)
            context_page = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
            )
            page = await context_page.new_page()
            
            # Navigate and wait for content
            await page.goto(url, wait_until="networkidle", timeout=30000)
            
            # Get rendered HTML
            html = await page.content()
            await browser.close()
            
            # Reuse the bs4_extractor logic (defined below)
            # Find the extractor inside the segments_from_url scope or move it
            # For simplicity, I'll copy the core cleaning logic here or move bs4_extractor out
            
            from bs4 import BeautifulSoup
            def bs4_extractor_local(html_content: str) -> (str, str):
                soup = BeautifulSoup(html_content, "html.parser")
                title = soup.title.string.strip() if soup.title else ""
                for element in soup.find_all(['nav', 'header', 'footer', 'aside', 'script', 'style', 'form']):
                    element.decompose()
                main_content = soup.find('main') or soup.find('article') or soup.find('div', class_='content') or soup.find('body')
                text = ""
                if main_content:
                    text = main_content.get_text(separator='\n', strip=True)
                else:
                    text = soup.get_text(separator='\n', strip=True)
                return text, title

            cleaned_text, page_title = bs4_extractor_local(html)
            
            doc = Document(page_content=cleaned_text, metadata={"source": url, "loader": "playwright", "title": page_title})
            
            chunk_size = config.get("chunk_size", DEFAULT_CHUNK_SIZE) if config else DEFAULT_CHUNK_SIZE
            chunk_overlap = config.get("chunk_overlap", DEFAULT_CHUNK_OVERLAP) if config else DEFAULT_CHUNK_OVERLAP
            
            # Simple recursive splitting for now
            text_splitter = get_text_splitter(chunk_size, chunk_overlap)
            return text_splitter.split_documents([doc])
            
    except Exception as e:
        logger.error(f"[loaders] Playwright error for {url}: {e}")
        return []

def segments_from_url(url: str, config: dict = None, force_dynamic: bool = False) -> List[Document]:
    """Load and split documents from URL with content cleaning and smart fallback."""
    try:
        logger.info(f"[loaders] Loading URL: {url}")
        
        def run_async(coro):
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    import nest_asyncio
                    nest_asyncio.apply()
                return loop.run_until_complete(coro)
            except RuntimeError:
                return asyncio.run(coro)

        if force_dynamic:
            logger.info(f"[loaders] Force dynamic enabled for {url}")
            return run_async(segments_from_dynamic_url(url, config))
        
        # Use WebBaseLoader with custom bs4 parsing
        
        def bs4_extractor(html: str) -> (str, str):
            """Extract main content and remove navigation/footer elements."""
            soup = BeautifulSoup(html, "html.parser")
            title = soup.title.string.strip() if soup.title else ""
            
            # Remove common noise elements
            for element in soup.find_all(['nav', 'header', 'footer', 'aside', 'script', 'style', 'form']):
                element.decompose()
            
            # Try to find main content area
            main_content = soup.find('main') or soup.find('article') or soup.find('div', class_='content') or soup.find('body')
            
            text = ""
            if main_content:
                text = main_content.get_text(separator='\n', strip=True)
            else:
                text = soup.get_text(separator='\n', strip=True)
            return text, title
        
        loader = WebBaseLoader(url, bs_kwargs={"parse_only": None}, bs_get_text_kwargs={"separator": "\n", "strip": True})
        loader.default_parser = "html.parser"
        
        # Override the extraction
        docs = loader.load()
        
        # Apply custom cleaning
        page_title = ""
        for doc in docs:
            if hasattr(doc, 'page_content'):
                doc.page_content, title = bs4_extractor(doc.page_content)
                if title: page_title = title
                doc.metadata["title"] = title
        
        chunk_size = config.get("chunk_size", DEFAULT_CHUNK_SIZE) if config else DEFAULT_CHUNK_SIZE
        chunk_overlap = config.get("chunk_overlap", DEFAULT_CHUNK_OVERLAP) if config else DEFAULT_CHUNK_OVERLAP
        use_semantic = config.get("use_semantic", False) if config else False
        
        if use_semantic:
            logger.info(f"[loaders] Using Semantic Chunking for {url}...")
            semantic_splitter = get_semantic_text_splitter()
            semantic_docs = semantic_splitter.split_documents(docs)
            
            # [SAFETY VALVE] Enforce hard limit on semantic chunks
            # Semantic chunks can sometimes be massive (e.g. Terms & Conditions)
            # We re-split any chunk > safe_limit to fit into embedding context
            safe_limit = get_embedding_context_length()
            safety_splitter = get_text_splitter(chunk_size=safe_limit, chunk_overlap=200)
            final_docs = []
            for d in semantic_docs:
                if len(d.page_content) > safe_limit:
                    final_docs.extend(safety_splitter.split_documents([d]))
                else:
                    final_docs.append(d)
            docs = final_docs
        else:
            text_splitter = get_text_splitter(chunk_size, chunk_overlap)
            docs = text_splitter.split_documents(docs)

        # [SMART FALLBACK] If content is extremely low, it might be a JS-heavy site (like Zapier)
        total_text = "".join([d.page_content for d in docs]).strip()
        if len(total_text) < 500:
            logger.info(f"[loaders] Low content density detected ({len(total_text)} chars). Triggering Smart Fallback to Dynamic Loader for {url}")
            dynamic_docs = run_async(segments_from_dynamic_url(url, config))
            if dynamic_docs:
                logger.info(f"[loaders] Dynamic loader successfully retrieved {len(dynamic_docs)} chunks for {url}")
                return dynamic_docs
            else:
                logger.warning(f"[loaders] Dynamic fallback failed to improve content for {url}")
        
        return docs

    except Exception as e:
        logger.error(f"[loaders] Error loading URL: {e}")
        return []
