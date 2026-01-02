"""
Demo script to test the Nritya Video Analysis System
"""

import os
from video_processor import process_video_file

def main():
    print("=" * 70)
    print(" " * 15 + "NRITYA VIDEO ANALYSIS DEMO")
    print("=" * 70)
    print()
    
    # Check if input video exists
    input_video = '/Users/anuragnarsingoju/Projects/faisal/Child_s_Nritya_Video_Generated.mp4'
    
    if not os.path.exists(input_video):
        print("❌ Error: Input video not found!")
        print(f"   Expected: {input_video}")
        print()
        print("Please place your dance video in the project folder.")
        return
    
    print(f"📹 Input Video: {os.path.basename(input_video)}")
    print()
    
    # Define output path
    output_video = '/Users/anuragnarsingoju/Projects/faisal/output_Child_s_Nritya_analyzed.mp4'
    
    print("🚀 Starting video analysis...")
    print("   - Detecting hand gestures (mudras)")
    print("   - Analyzing dance patterns")
    print("   - Adding professional captions")
    print()
    
    # Process the video
    result = process_video_file(input_video, output_video)
    
    print()
    
    if result['success']:
        print("✅ SUCCESS! Video analysis completed!")
        print()
        print("📊 Results:")
        print(f"   Output Video: {output_video}")
        
        if os.path.exists(output_video.replace('.mp4', '_metadata.json')):
            print(f"   Metadata: {output_video.replace('.mp4', '_metadata.json')}")
        
        print()
        print("🎬 You can now:")
        print(f"   1. Play the video: open '{output_video}'")
        print("   2. View metadata for detailed mudra timeline")
        print("   3. Use the Flask API for programmatic access")
        print()
        
    else:
        print("❌ FAILED! Error during processing:")
        print(f"   {result.get('error', 'Unknown error')}")
        print()
    
    print("=" * 70)
    print()
    print("💡 Next Steps:")
    print("   - Run 'python app.py' to start the REST API server")
    print("   - Check README.md for API documentation")
    print("   - Upload your own 15-second dance videos!")
    print()


if __name__ == "__main__":
    main()
