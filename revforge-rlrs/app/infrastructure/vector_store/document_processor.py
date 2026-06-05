"""
Document Processor - Procesa diferentes tipos de archivos para RAG.
Soporta: txt, md, pdf, docx, json, csv
"""
import json
import csv
from pathlib import Path
from typing import List, Dict
from io import BytesIO

# Para PDFs
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

# Para DOCX
try:
    from docx import Document
except ImportError:
    Document = None

from app.utils.logger import log


class DocumentProcessor:
    """Procesa documentos de diferentes formatos para RAG"""
    
    SUPPORTED_EXTENSIONS = ['.txt', '.md', '.pdf', '.docx', '.json', '.csv']
    
    @staticmethod
    def is_supported(filename: str) -> bool:
        """Verifica si el archivo es soportado"""
        ext = Path(filename).suffix.lower()
        return ext in DocumentProcessor.SUPPORTED_EXTENSIONS
    
    @staticmethod
    async def process_file(
        file_content: bytes,
        filename: str,
        metadata: Dict = None
    ) -> List[Dict]:
        """
        Procesa archivo y retorna chunks de texto.
        
        Args:
            file_content: Contenido del archivo en bytes
            filename: Nombre del archivo (para detectar extensión)
            metadata: Metadata adicional para cada chunk
        
        Returns:
            Lista de {text, metadata}
        """
        ext = Path(filename).suffix.lower()
        metadata = metadata or {}
        
        if ext == '.txt' or ext == '.md':
            return DocumentProcessor._process_text(file_content, metadata)
        
        elif ext == '.pdf':
            return DocumentProcessor._process_pdf(file_content, metadata)
        
        elif ext == '.docx':
            return DocumentProcessor._process_docx(file_content, metadata)
        
        elif ext == '.json':
            return DocumentProcessor._process_json(file_content, metadata)
        
        elif ext == '.csv':
            return DocumentProcessor._process_csv(file_content, metadata)
        
        else:
            raise ValueError(f"Unsupported file extension: {ext}")
    
    @staticmethod
    def _process_text(content: bytes, metadata: Dict) -> List[Dict]:
        """Procesa archivos de texto (.txt, .md)"""
        text = content.decode('utf-8')
        
        # Dividir en chunks de ~500 caracteres
        chunks = DocumentProcessor._chunk_text(text, chunk_size=500)
        
        return [
            {
                "text": chunk,
                "metadata": {**metadata, "chunk_index": i}
            }
            for i, chunk in enumerate(chunks)
        ]
    
    @staticmethod
    def _process_pdf(content: bytes, metadata: Dict) -> List[Dict]:
        """Procesa archivos PDF"""
        if not PyPDF2:
            raise ImportError("PyPDF2 not installed. Run: pip install PyPDF2")
        
        pdf_file = BytesIO(content)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        
        chunks = []
        for page_num, page in enumerate(pdf_reader.pages):
            text = page.extract_text()
            if text.strip():
                # Dividir página en chunks
                page_chunks = DocumentProcessor._chunk_text(text, chunk_size=500)
                for i, chunk in enumerate(page_chunks):
                    chunks.append({
                        "text": chunk,
                        "metadata": {
                            **metadata,
                            "page": page_num + 1,
                            "chunk_index": i
                        }
                    })
        
        return chunks
    
    @staticmethod
    def _process_docx(content: bytes, metadata: Dict) -> List[Dict]:
        """Procesa archivos Word (.docx)"""
        if not Document:
            raise ImportError("python-docx not installed. Run: pip install python-docx")
        
        docx_file = BytesIO(content)
        doc = Document(docx_file)
        
        # Extraer texto de todos los párrafos
        text = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
        
        chunks = DocumentProcessor._chunk_text(text, chunk_size=500)
        
        return [
            {
                "text": chunk,
                "metadata": {**metadata, "chunk_index": i}
            }
            for i, chunk in enumerate(chunks)
        ]
    
    @staticmethod
    def _process_json(content: bytes, metadata: Dict) -> List[Dict]:
        """Procesa archivos JSON (propiedades estructuradas)"""
        data = json.loads(content.decode('utf-8'))
        
        # Si es lista de propiedades
        if isinstance(data, list):
            chunks = []
            for i, item in enumerate(data):
                text = DocumentProcessor._dict_to_text(item)
                chunks.append({
                    "text": text,
                    "metadata": {**metadata, **item, "index": i}
                })
            return chunks
        
        # Si es objeto único
        else:
            text = DocumentProcessor._dict_to_text(data)
            return [{
                "text": text,
                "metadata": {**metadata, **data}
            }]
    
    @staticmethod
    def _process_csv(content: bytes, metadata: Dict) -> List[Dict]:
        """Procesa archivos CSV (listados de propiedades)"""
        text = content.decode('utf-8')
        csv_reader = csv.DictReader(text.splitlines())
        
        chunks = []
        for i, row in enumerate(csv_reader):
            text = DocumentProcessor._dict_to_text(row)
            chunks.append({
                "text": text,
                "metadata": {**metadata, **row, "row_index": i}
            })
        
        return chunks
    
    @staticmethod
    def _chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        """Divide texto en chunks con overlap"""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Intentar cortar en espacio o punto
            if end < len(text):
                # Buscar último espacio o punto en los últimos 50 chars
                search_text = text[max(start, end-50):end]
                last_space = search_text.rfind(' ')
                last_period = search_text.rfind('.')
                
                if last_period != -1:
                    end = max(start, end-50) + last_period + 1
                elif last_space != -1:
                    end = max(start, end-50) + last_space
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
        
        return chunks
    
    @staticmethod
    def _dict_to_text(data: Dict) -> str:
        """Convierte diccionario a texto legible"""
        lines = []
        for key, value in data.items():
            # Formatear key (snake_case -> Title Case)
            formatted_key = key.replace('_', ' ').title()
            lines.append(f"{formatted_key}: {value}")
        
        return "\n".join(lines)
