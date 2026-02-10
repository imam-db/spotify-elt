"""Google Cloud Storage operations"""
from google.cloud import storage
import json
from datetime import datetime
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class GCSClient:
    """Wrapper untuk GCS operations"""
    
    def __init__(self, bucket_name: str):
        self.client = storage.Client()
        self.bucket = self.client.bucket(bucket_name)
    
    def upload_json(self, data: list, prefix: str = "raw") -> str:
        """
        Upload JSONL (newline-delimited JSON) data ke GCS dengan partisi tanggal
        Format JSONL diperlukan untuk BigQuery external tables
        
        Args:
            data: List of dicts untuk di-upload
            prefix: Folder prefix di GCS
            
        Returns:
            GCS URI dari uploaded file
        """
        try:
            # Generate filename dengan timestamp
            timestamp = datetime.utcnow()
            date_partition = timestamp.strftime("%Y/%m/%d")
            filename = f"{prefix}/{date_partition}/spotify_tracks_{timestamp.strftime('%Y%m%d_%H%M%S')}.jsonl"
            
            # Convert to JSONL format (newline-delimited JSON)
            # Setiap record jadi satu line, tanpa indentation
            jsonl_content = '\n'.join([json.dumps(record) for record in data])
            
            # Upload ke GCS
            blob = self.bucket.blob(filename)
            blob.upload_from_string(
                jsonl_content,
                content_type='application/x-ndjson'
            )
            
            gcs_uri = f"gs://{self.bucket.name}/{filename}"
            logger.info(f"Successfully uploaded {len(data)} records to {gcs_uri}")
            return gcs_uri
            
        except Exception as e:
            logger.error(f"Error uploading to GCS: {e}")
            raise
    
    def list_files(self, prefix: str = "raw", max_results: int = 100) -> List[str]:
        """
        List files di GCS bucket
        
        Args:
            prefix: Folder prefix untuk filter
            max_results: Maximum number of results
            
        Returns:
            List of GCS URIs
        """
        try:
            blobs = self.client.list_blobs(
                self.bucket.name,
                prefix=prefix,
                max_results=max_results
            )
            
            files = [f"gs://{self.bucket.name}/{blob.name}" for blob in blobs]
            logger.info(f"Found {len(files)} files with prefix '{prefix}'")
            return files
            
        except Exception as e:
            logger.error(f"Error listing files: {e}")
            raise
    
    def download_json(self, gcs_uri: str) -> List[Dict]:
        """
        Download JSONL file dari GCS
        
        Args:
            gcs_uri: GCS URI (gs://bucket/path/file.jsonl)
            
        Returns:
            List of dicts
        """
        try:
            # Extract blob name from URI
            blob_name = gcs_uri.replace(f"gs://{self.bucket.name}/", "")
            blob = self.bucket.blob(blob_name)
            
            # Download content
            content = blob.download_as_text()
            
            # Parse JSONL
            data = [json.loads(line) for line in content.strip().split('\n') if line]
            
            logger.info(f"Downloaded {len(data)} records from {gcs_uri}")
            return data
            
        except Exception as e:
            logger.error(f"Error downloading from GCS: {e}")
            raise
    
    def delete_file(self, gcs_uri: str) -> bool:
        """
        Delete file dari GCS
        
        Args:
            gcs_uri: GCS URI (gs://bucket/path/file.jsonl)
            
        Returns:
            True if successful
        """
        try:
            blob_name = gcs_uri.replace(f"gs://{self.bucket.name}/", "")
            blob = self.bucket.blob(blob_name)
            blob.delete()
            
            logger.info(f"Deleted {gcs_uri}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting file: {e}")
            raise
    
    def get_file_metadata(self, gcs_uri: str) -> Dict:
        """
        Get metadata dari file di GCS
        
        Args:
            gcs_uri: GCS URI
            
        Returns:
            Dict dengan metadata (size, created, updated, dll)
        """
        try:
            blob_name = gcs_uri.replace(f"gs://{self.bucket.name}/", "")
            blob = self.bucket.blob(blob_name)
            blob.reload()
            
            metadata = {
                'name': blob.name,
                'size_bytes': blob.size,
                'size_mb': round(blob.size / (1024 * 1024), 2),
                'content_type': blob.content_type,
                'created': blob.time_created.isoformat() if blob.time_created else None,
                'updated': blob.updated.isoformat() if blob.updated else None,
                'md5_hash': blob.md5_hash,
                'gcs_uri': gcs_uri
            }
            
            logger.info(f"Retrieved metadata for {gcs_uri}")
            return metadata
            
        except Exception as e:
            logger.error(f"Error getting metadata: {e}")
            raise
    
    def bucket_exists(self) -> bool:
        """Check if bucket exists"""
        try:
            self.bucket.reload()
            return True
        except Exception:
            return False
