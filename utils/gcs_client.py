"""Google Cloud Storage operations"""
import os
from google.cloud import storage
import json
from datetime import datetime
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class GCSClient:
    """Wrapper untuk GCS operations"""
    
    def __init__(self, bucket_name: str, project: Optional[str] = None):
        if not bucket_name:
            raise RuntimeError("GCS_BUCKET_NAME is not set")
        # Application Default Credentials: no key file needed.
        self.client = storage.Client(project=project or os.getenv("GCP_PROJECT_ID"))
        self.bucket = self.client.bucket(bucket_name)
    
    def upload_json(self, data, prefix: str = "raw", filename: str = None) -> str:
        """
        Upload JSON/JSONL data ke GCS dengan partisi tanggal
        
        Args:
            data: List of dicts (untuk JSONL) atau Dict (untuk JSON)
            prefix: Folder prefix di GCS
            filename: Optional custom filename (untuk state files)
            
        Returns:
            GCS URI dari uploaded file
        """
        try:
            # Generate filename
            if filename:
                # Custom filename (untuk state files)
                full_path = f"{prefix}/{filename}" if prefix else filename
            else:
                # Auto-generated dengan timestamp (untuk data files)
                timestamp = datetime.utcnow()
                date_partition = timestamp.strftime("%Y/%m/%d")
                filename = f"spotify_tracks_{timestamp.strftime('%Y%m%d_%H%M%S')}.jsonl"
                full_path = f"{prefix}/{date_partition}/{filename}"
            
            # Convert to appropriate format
            if isinstance(data, list):
                # JSONL format (newline-delimited JSON)
                content = '\n'.join([json.dumps(record) for record in data])
                content_type = 'application/x-ndjson'
            else:
                # Regular JSON (untuk state files)
                content = json.dumps(data, indent=2)
                content_type = 'application/json'
            
            # Upload ke GCS
            blob = self.bucket.blob(full_path)
            blob.upload_from_string(content, content_type=content_type)
            
            gcs_uri = f"gs://{self.bucket.name}/{full_path}"
            record_count = len(data) if isinstance(data, list) else 1
            logger.info(f"Successfully uploaded {record_count} record(s) to {gcs_uri}")
            return gcs_uri
            
        except Exception as e:
            logger.error(f"Error uploading to GCS: {e}")
            raise
    
    def upload_jsonl(self, records: List[Dict], path: str) -> str:
        """Write records as newline-delimited JSON to an exact path. Never overwrites."""
        content = "\n".join(json.dumps(r) for r in records) + "\n"
        blob = self.bucket.blob(path)
        # if_generation_match=0: fail instead of overwriting (raw zone is immutable)
        blob.upload_from_string(content, content_type="application/x-ndjson", if_generation_match=0)
        uri = f"gs://{self.bucket.name}/{path}"
        logger.info(f"Uploaded {len(records)} record(s) to {uri}")
        return uri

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
    
    def download_json(self, blob_path: str) -> Dict:
        """
        Download JSON file dari GCS (support both JSONL and regular JSON)
        
        Args:
            blob_path: Path di GCS (tanpa gs://bucket/)
            
        Returns:
            Dict atau List of dicts
        """
        try:
            blob = self.bucket.blob(blob_path)
            
            # Download content
            content = blob.download_as_text()
            
            # Try parse as regular JSON first (for state files)
            try:
                data = json.loads(content)
                logger.info(f"Downloaded JSON from {blob_path}")
                return data
            except json.JSONDecodeError:
                # Parse as JSONL
                data = [json.loads(line) for line in content.strip().split('\n') if line]
                logger.info(f"Downloaded {len(data)} records from {blob_path}")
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
