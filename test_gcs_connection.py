"""
Script to test the GCS connection and operations
"""
import os
from dotenv import load_dotenv
from utils.gcs_client import GCSClient

load_dotenv()

def test_gcs_connection():
    """Test basic GCS operations"""
    
    bucket_name = os.getenv("GCS_BUCKET_NAME")
    
    if not bucket_name:
        print("❌ GCS_BUCKET_NAME not set in .env")
        return
    
    print(f"🧪 Testing GCS connection to bucket: {bucket_name}")
    print("-" * 50)
    
    try:
        # Initialize client
        print("\n1️⃣ Initializing GCS client...")
        client = GCSClient(bucket_name=bucket_name)
        print("✅ Client initialized")
        
        # Check if bucket exists
        print("\n2️⃣ Checking if bucket exists...")
        if client.bucket_exists():
            print(f"✅ Bucket '{bucket_name}' exists")
        else:
            print(f"❌ Bucket '{bucket_name}' not found")
            print("\nCreate bucket with:")
            print(f"  gsutil mb -l US gs://{bucket_name}")
            return
        
        # Test upload
        print("\n3️⃣ Testing upload...")
        test_data = [
            {
                "track_id": "test123",
                "track_name": "Test Song",
                "artist_name": "Test Artist",
                "played_at": "2024-01-15T10:00:00Z"
            },
            {
                "track_id": "test456",
                "track_name": "Another Test",
                "artist_name": "Test Artist 2",
                "played_at": "2024-01-15T10:05:00Z"
            }
        ]
        
        gcs_uri = client.upload_json(test_data, prefix="test")
        print(f"✅ Uploaded test file to: {gcs_uri}")
        
        # Test metadata
        print("\n4️⃣ Getting file metadata...")
        metadata = client.get_file_metadata(gcs_uri)
        print(f"✅ File size: {metadata['size_mb']} MB")
        print(f"   Created: {metadata['created']}")
        print(f"   Content-Type: {metadata['content_type']}")
        
        # Test download
        print("\n5️⃣ Testing download...")
        downloaded_data = client.download_json(gcs_uri)
        print(f"✅ Downloaded {len(downloaded_data)} records")
        print(f"   First record: {downloaded_data[0]['track_name']}")
        
        # Test list files
        print("\n6️⃣ Listing files in 'test' prefix...")
        files = client.list_files(prefix="test", max_results=10)
        print(f"✅ Found {len(files)} files")
        for i, file in enumerate(files[:3], 1):
            print(f"   {i}. {file}")
        
        # Cleanup
        print("\n7️⃣ Cleaning up test file...")
        client.delete_file(gcs_uri)
        print(f"✅ Deleted test file")
        
        print("\n" + "=" * 50)
        print("🎉 All GCS tests passed!")
        print("=" * 50)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check GOOGLE_APPLICATION_CREDENTIALS in .env")
        print("2. Verify service account has Storage Admin role")
        print("3. Ensure bucket exists: gsutil ls gs://your-bucket-name")


if __name__ == "__main__":
    test_gcs_connection()
