"""
Example client usage for the Nritya Video Analysis API
"""

import requests
import time
import os


class NrityaAPIClient:
    """Client for interacting with Nritya Video Analysis API"""
    
    def __init__(self, base_url='http://localhost:5000'):
        self.base_url = base_url
    
    def health_check(self):
        """Check if API is running"""
        response = requests.get(f'{self.base_url}/api/health')
        return response.json()
    
    def upload_video(self, video_path):
        """Upload a video file"""
        with open(video_path, 'rb') as f:
            files = {'video': f}
            response = requests.post(f'{self.base_url}/api/upload', files=files)
        return response.json()
    
    def process_video(self, job_id):
        """Start processing uploaded video"""
        response = requests.post(f'{self.base_url}/api/process/{job_id}')
        return response.json()
    
    def get_status(self, job_id):
        """Get processing status"""
        response = requests.get(f'{self.base_url}/api/status/{job_id}')
        return response.json()
    
    def download_video(self, job_id, output_path):
        """Download processed video"""
        response = requests.get(f'{self.base_url}/api/download/{job_id}')
        with open(output_path, 'wb') as f:
            f.write(response.content)
        return output_path
    
    def get_metadata(self, job_id):
        """Get processing metadata"""
        response = requests.get(f'{self.base_url}/api/metadata/{job_id}')
        return response.json()
    
    def get_mudra_info(self):
        """Get information about supported mudras"""
        response = requests.get(f'{self.base_url}/api/mudras')
        return response.json()
    
    def process_complete_workflow(self, video_path, output_path):
        """
        Complete workflow: upload, process, and download
        """
        print("🚀 Starting Nritya video analysis workflow...")
        print()
        
        # 1. Health check
        print("1️⃣ Checking API health...")
        health = self.health_check()
        print(f"   ✓ API Status: {health['status']}")
        print()
        
        # 2. Upload video
        print("2️⃣ Uploading video...")
        upload_result = self.upload_video(video_path)
        if not upload_result['success']:
            print(f"   ❌ Upload failed: {upload_result['error']}")
            return
        
        job_id = upload_result['job_id']
        print(f"   ✓ Video uploaded! Job ID: {job_id}")
        print()
        
        # 3. Process video
        print("3️⃣ Processing video...")
        process_result = self.process_video(job_id)
        if not process_result['success']:
            print(f"   ❌ Processing failed: {process_result['error']}")
            return
        
        print(f"   ✓ Processing complete!")
        print(f"   Stats: {process_result['stats']}")
        print()
        
        # 4. Get metadata
        print("4️⃣ Retrieving metadata...")
        metadata = self.get_metadata(job_id)
        print(f"   ✓ Metadata retrieved")
        print(f"   Mudras detected: {list(metadata['metadata']['mudra_statistics'].keys())}")
        print()
        
        # 5. Download result
        print("5️⃣ Downloading processed video...")
        self.download_video(job_id, output_path)
        print(f"   ✓ Video saved to: {output_path}")
        print()
        
        print("✅ Workflow completed successfully!")
        return {
            'job_id': job_id,
            'output_path': output_path,
            'metadata': metadata
        }


def main():
    """Example usage"""
    
    # Initialize client
    client = NrityaAPIClient('http://localhost:5000')
    
    # Example 1: Get mudra information
    print("=" * 70)
    print("Example 1: Get Supported Mudras")
    print("=" * 70)
    mudras = client.get_mudra_info()
    print(f"Total supported mudras: {mudras['total_supported']}")
    for mudra_name, info in list(mudras['mudras'].items())[:3]:
        print(f"  - {mudra_name}: {info['meaning']}")
    print()
    
    # Example 2: Complete workflow
    print("=" * 70)
    print("Example 2: Process a Video")
    print("=" * 70)
    
    input_video = 'Dancer_Video_Generation_Request.mp4'
    output_video = 'api_output.mp4'
    
    if os.path.exists(input_video):
        result = client.process_complete_workflow(input_video, output_video)
        print()
        print("🎉 All done! Check your output video.")
    else:
        print(f"❌ Video file not found: {input_video}")
        print("   Place a dance video in the current directory and try again.")
    
    print("=" * 70)


if __name__ == '__main__':
    print("\n⚠️  Make sure the API server is running!")
    print("   Run: python app.py")
    print()
    
    # Uncomment to run examples
    # main()
    
    print("✨ Example client ready. Uncomment main() to test.")
