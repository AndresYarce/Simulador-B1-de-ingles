"""
Storage Service Interface.
Define contrato para servicios de almacenamiento de archivos.
"""
from abc import ABC, abstractmethod
from typing import Optional, BinaryIO
from datetime import datetime


class StorageServiceInterface(ABC):
    """Interface para servicios de almacenamiento (S3, R2, etc.)"""
    
    @abstractmethod
    async def upload_file(
        self,
        file_data: bytes,
        file_name: str,
        content_type: str,
        folder: Optional[str] = None
    ) -> str:
        """
        Sube archivo y retorna URL.
        
        Args:
            file_data: Bytes del archivo
            file_name: Nombre del archivo
            content_type: MIME type (audio/ogg, audio/mpeg, etc.)
            folder: Carpeta opcional (ej: "audios/2024/01")
        
        Returns:
            URL del archivo subido
        """
        pass
    
    @abstractmethod
    async def download_file(self, file_url: str) -> bytes:
        """
        Descarga archivo desde URL.
        
        Args:
            file_url: URL del archivo
        
        Returns:
            Bytes del archivo
        """
        pass
    
    @abstractmethod
    async def delete_file(self, file_url: str) -> bool:
        """
        Elimina archivo.
        
        Args:
            file_url: URL del archivo
        
        Returns:
            True si se eliminó correctamente
        """
        pass
    
    @abstractmethod
    async def get_file_url(
        self,
        file_key: str,
        expires_in: int = 3600
    ) -> str:
        """
        Genera URL firmada temporal.
        
        Args:
            file_key: Key del archivo en storage
            expires_in: Segundos hasta expiración
        
        Returns:
            URL firmada temporal
        """
        pass
