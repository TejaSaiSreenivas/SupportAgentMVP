'''
Document parsing module for extracting text from various file formats.
Supported formats: PDF, TXT, DOCX, XLSX, CSV.
'''

from typing import Optional, List
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# ============ Text Extractors by File Type =============

def extract_text_from_txt(file_path: str) -> str:
    '''
    Extract text from plain text file.
    
    Args:
        file_path: Path to .txt file
    
    Returns:
        Extracted text content
    '''
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f'Error while reading TXT file {file_path}: {e}')
        raise

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from PDF file.
    
    Args:
        file_path: Path to .pdf file
    
    Returns:
        Extracted text content
    """
    import io
    from pypdf import PdfReader
    from PIL import Image
    import pytesseract

    full_text = []

    try:
        reader = PdfReader(file_path)

        for i, page in enumerate(reader.pages):
            page_content = []
            
            text = page.extract_text()
            if text:
                page_content.append(text)

            if len(page.images) > 0:
                for image_file in page.images:
                    try:
                        image_bytes = image_file.data
                        image = Image.open(io.BytesIO(image_bytes))

                        # Apply OCR
                        ocr_text = pytesseract.image_to_string(image, config='--psm 6')

                        if ocr_text.strip():
                            page_content.append(f"[Image Text]:\n{ocr_text}")

                    except Exception as img_error:
                        logging.warning(f"Failed to OCR an image on page {i}: {img_error}")

            full_text.append("\n".join(page_content))

        return "\n\n".join(full_text)
    
    except Exception as e:
        logging.error(f"Error processing PDF {file_path}: {e}")
        raise

def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text from DOCX file.
    
    Args:
        file_path: Path to .docx file
    
    Returns:
        Extracted text content
    """
    try:
        from docx import Document
        
        doc = Document(file_path)
        text = []
        
        for para in doc.paragraphs:
            if para.text.strip():
                text.append(para.text)
        
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text.append(cell.text)
        
        return "\n".join(text)
    except Exception as e:
        logger.error(f"Error reading DOCX file {file_path}: {e}")
        raise

def extract_text_from_xlsx(file_path: str) -> str:
    """
    Extract text from XLSX (Excel) file.
    
    Args:
        file_path: Path to .xlsx file
    
    Returns:
        Extracted text content (CSV-like format)
    """
    try:
        import pandas as pd
        
        # Read all sheets and combine
        xls = pd.ExcelFile(file_path)
        text = []
        
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            text.append(f"Sheet: {sheet_name}")
            text.append(df.to_string())
        
        return "\n".join(text)
    except Exception as e:
        logger.error(f"Error reading XLSX file {file_path}: {e}")
        raise

def extract_text_from_csv(file_path: str) -> str:
    """
    Extract text from CSV file.
    
    Args:
        file_path: Path to .csv file
    
    Returns:
        Extracted text content
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Error reading CSV file {file_path}: {e}")
        raise

# ============ Main extraction function =============

def extract_text(file_path: str) -> str:
    """
    Extract text from file based on extension.
    
    Supports: .txt, .pdf, .docx, .xlsx, .csv
    
    Args:
        file_path: Path to file to extract from
    
    Returns:
        Extracted text content
    
    Raises:
        ValueError: If file format not supported
    """
    file_ext = Path(file_path).suffix.lower()
    
    extractors = {
        '.txt': extract_text_from_txt,
        '.pdf': extract_text_from_pdf,
        '.docx': extract_text_from_docx,
        '.xlsx': extract_text_from_xlsx,
        '.csv': extract_text_from_csv,
    }
    
    if file_ext not in extractors:
        raise ValueError(f"Unsupported file format: {file_ext}")
    
    logger.info(f"Extracting text from {file_ext} file: {file_path}")
    return extractors[file_ext](file_path)

# ============ Text Chunking ==============
def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 100
) -> List[str]:
    """
    Split text into overlapping chunks for embedding.
    
    Args:
        text: Input text to chunk
        chunk_size: Number of characters per chunk
        overlap: Number of overlapping characters between chunks
    
    Returns:
        List of text chunks
    """
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        
        if chunk:
            chunks.append(chunk)
        
        start += chunk_size - overlap
    
    logger.info(f"Created {len(chunks)} chunks from text")
    return chunks

def validate_file_extension(filename: str, allowed_extensions: Optional[List[str]] = None) -> bool:
    """
    Validate that file has an allowed extension.
    
    Args:
        filename: Name of file
        allowed_extensions: List of allowed extensions (e.g., ['.txt', '.pdf']).
                          If None, uses default allowed extensions.
    
    Returns:
        True if extension is allowed, False otherwise
    """
    if allowed_extensions is None:
        allowed_extensions = ['.txt', '.pdf', '.docx', '.xlsx', '.csv']
    
    file_ext = Path(filename).suffix.lower()
    return file_ext in allowed_extensions