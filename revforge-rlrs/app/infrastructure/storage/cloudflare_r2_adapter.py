"""
Cloudflare R2 Storage Adapter.
Implementación de StorageServiceInterface usando Cloudflare R2 (compatible S3).
"""
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from typing import Optional
from datetime import datetime
import uuid

from app.domain.interfaces.storage_service import StorageServiceInterface
from app.core.exceptions import StorageError
from app.utils.logger import log


class CloudflareR2Adapter(StorageServiceInterface):
    """
    Implementación de Storage usando Cloudflare R2.
    Compatible con API S3.
    """
    
    def __init__(
        self,
        access_key_id: str,
        secret_access_key: str,
        endpoint_url: str,
        bucket_name: str,
        account_id: str,
        public_url: Optional[str] = None
    ):
        """
        Inicializa cliente R2.
        
        Args:
            access_key_id: R2 Access Key ID
            secret_access_key: R2 Secret Access Key
            endpoint_url: R2 Endpoint URL
            bucket_name: Nombre del bucket
            account_id: Cloudflare Account ID
            public_url: URL pública opcional (si bucket es público)
        """
        self.bucket_name = bucket_name
        self.account_id = account_id
        self.public_url = public_url
        
        # Cliente S3 configurado para R2
        self.s3_client = boto3.client(
            's3',
            endpoint_url=endpoint_url,
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            config=Config(signature_version='s3v4'),
            region_name='auto'  # R2 usa 'auto'
        )
        
        log.info(f"☁️  Cloudflare R2 Storage initialized - Bucket: {bucket_name}")
    
    async def upload_file(
        self,
        file_data: bytes,
        file_name: str,
        content_type: str,
        folder: Optional[str] = None
    ) -> str:
        """
        Sube archivo a R2 y retorna URL.
        
        Structure: {folder}/{year}/{month}/{uuid}_{filename}
        Example: audios/2024/01/abc123_voice.ogg
        """
        try:
            # Generar key única
            now = datetime.utcnow()
            year = now.strftime("%Y")
            month = now.strftime("%m")
            unique_id = str(uuid.uuid4())[:8]
            
            # Construir path
            if folder:
                file_key = f"{folder}/{year}/{month}/{unique_id}_{file_name}"
            else:
                file_key = f"{year}/{month}/{unique_id}_{file_name}"
            
            # Upload a R2
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=file_key,
                Body=file_data,
                ContentType=content_type,
                Metadata={
                    'uploaded_at': now.isoformat(),
                    'original_name': file_name
                }
            )
            
            # Generar URL
            if self.public_url:
                # Si el bucket es público
                file_url = f"{self.public_url}/{file_key}"
            else:
                # URL privada (requiere firma)
                file_url = f"{self.bucket_name}/{file_key}"
            
            log.info(f"📤 File uploaded to R2: {file_key}")
            
            return file_url
        
        except ClientError as e:
            log.error(f"R2 upload error: {e}")
            raise StorageError(
                message=f"Failed to upload file: {str(e)}",
                provider="cloudflare_r2"
            )
        except Exception as e:
            log.error(f"Unexpected storage error: {e}")
            raise StorageError(
                message=str(e),
                provider="cloudflare_r2"
            )
    
    async def download_file(self, file_url: str) -> bytes:
        """
        Descarga archivo desde R2.
        
        Args:
            file_url: URL o key del archivo
        
        Returns:
            Bytes del archivo
        """
        try:
            # Extraer key del URL
            file_key = file_url.split(f"{self.bucket_name}/")[-1]
            
            # Download desde R2
            response = self.s3_client.get_object(
                Bucket=self.bucket_name,
                Key=file_key
            )
            
            file_data = response['Body'].read()
            
            log.info(f"📥 File downloaded from R2: {file_key}")
            
            return file_data
        
        except ClientError as e:
            log.error(f"R2 download error: {e}")
            raise StorageError(
                message=f"Failed to download file: {str(e)}",
                provider="cloudflare_r2"
            )
    
    async def delete_file(self, file_url: str) -> bool:
        """
        Elimina archivo de R2.
        
        Args:
            file_url: URL o key del archivo
        
        Returns:
            True si se eliminó correctamente
        """
        try:
            # Extraer key del URL
            file_key = file_url.split(f"{self.bucket_name}/")[-1]
            
            # Delete desde R2
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=file_key
            )
            
            log.info(f"🗑️  File deleted from R2: {file_key}")
            
            return True
        
        except ClientError as e:
            log.error(f"R2 delete error: {e}")
            return False
    
    async def get_file_url(
        self,
        file_key: str,
        expires_in: int = 3600
    ) -> str:
        """
        Genera URL firmada temporal para acceso privado.
        
        Args:
            file_key: Key del archivo en R2
            expires_in: Segundos hasta expiración (default 1 hora)
        
        Returns:
            URL firmada temporal
        """
        try:
            # Generar presigned URL
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': self.bucket_name,
                    'Key': file_key
                },
                ExpiresIn=expires_in
            )
            
            log.debug(f"🔐 Generated presigned URL for: {file_key}")
            
            return url
        
        except ClientError as e:
            log.error(f"R2 presigned URL error: {e}")
            raise StorageError(
                message=f"Failed to generate URL: {str(e)}",
                provider="cloudflare_r2"
            )
    
    def get_bucket_info(self) -> dict:
        """Retorna info del bucket"""
        return {
            "provider": "cloudflare_r2",
            "bucket": self.bucket_name,
            "account_id": self.account_id,
            "public": self.public_url is not None
        }
