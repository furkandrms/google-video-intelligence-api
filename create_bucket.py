#!/usr/bin/env python3
"""
Google Cloud Storage bucket creation script
Run this script to create the required bucket for video analysis
"""
import os
from google.cloud import storage
from google.api_core.exceptions import Conflict

def create_bucket():
    """Create Google Cloud Storage bucket"""
    
    # Configuration
    service_account_file = "eastern-robot-472517-m1-feb480d65b72.json"
    bucket_name = os.getenv("GCS_BUCKET_NAME", "video-intelligence-bucket-temp")
    
    try:
        # Initialize client
        client = storage.Client.from_service_account_json(service_account_file)
        
        # Create bucket
        bucket = client.create_bucket(bucket_name, location="us-central1")
        
        print(f"✅ Bucket '{bucket_name}' created successfully!")
        print(f"📍 Location: {bucket.location}")
        print(f"🔗 URL: gs://{bucket_name}")
        
        # Set bucket to be publicly readable (optional)
        bucket.make_public()
        print("🌐 Bucket is now publicly accessible")
        
    except Conflict:
        print(f"⚠️  Bucket '{bucket_name}' already exists!")
        print("✅ You can proceed with the application")
        
    except Exception as e:
        print(f"❌ Error creating bucket: {str(e)}")
        print("\n💡 Possible solutions:")
        print("1. Check your Google Cloud credentials")
        print("2. Ensure you have Storage Admin permissions")
        print("3. Try a different bucket name")
        print("4. Check if the project ID is correct")

if __name__ == "__main__":
    create_bucket()