"""
Video Processor for Nritya Analysis
Processes dance videos to detect and caption mudras and facial expressions
"""

import cv2
import numpy as np
from typing import Optional, List, Tuple
import os
import json
from datetime import datetime
from mudra_detector import NrityaAnalyzer, add_caption_overlay, MudraDetection
from video_validator import VideoContentValidator


class VideoProcessor:
    """
    Main video processing pipeline for nritya analysis.
    Handles video input, frame-by-frame analysis, and output generation.
    """
    
    def __init__(self, max_duration: int = 15):
        """
        Initialize video processor.
        
        Args:
            max_duration: Maximum video duration in seconds (default 15)
        """
        self.max_duration = max_duration
        self.analyzer = NrityaAnalyzer()
        self.validator = VideoContentValidator()
        self.processing_stats = {
            'total_frames': 0,
            'frames_processed': 0,
            'mudras_detected': {},
            'processing_time': 0,
            'fps': 0,
            'validation_metrics': {}
        }
    
    def validate_video(self, video_path: str) -> Tuple[bool, str]:
        """
        Validate input video file.
        
        Returns:
            (is_valid, message)
        """
        if not os.path.exists(video_path):
            return False, f"Video file not found: {video_path}"
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return False, "Could not open video file. Format may be unsupported."
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        cap.release()
        
        if duration > self.max_duration:
            return False, f"Video duration ({duration:.1f}s) exceeds maximum ({self.max_duration}s)"
        
        if duration < 1:
            return False, "Video duration too short (minimum 1 second)"
        
        return True, f"Video validated: {duration:.1f}s, {fps:.1f} fps"
    
    def process_video(self, input_path: str, output_path: str, 
                     generate_metadata: bool = True) -> dict:
        """
        Process video to detect and caption mudras.
        
        Args:
            input_path: Path to input video file
            output_path: Path for output video with captions
            generate_metadata: Whether to generate JSON metadata file
        
        Returns:
            Dictionary with processing results and statistics
        """
        # Validate input
        is_valid, message = self.validate_video(input_path)
        if not is_valid:
            return {
                'success': False,
                'error': message
            }
        
        print(f"✓ {message}")
        
        # Validate content (check if it's actually a dance video)
        print("🔍 Analyzing video content...")
        content_valid, content_message, validation_metrics = self.validator.validate_video_content(input_path)
        
        if not content_valid:
            print(f"❌ Content Validation Failed: {content_message}")
            return {
                'success': False,
                'error': content_message,
                'validation_metrics': validation_metrics
            }
        
        print(f"✓ {content_message}")
        print(self.validator.get_validation_report(validation_metrics))
        
        self.processing_stats['validation_metrics'] = validation_metrics
        
        print(f"Processing video: {input_path}")
        
        # Open video
        cap = cv2.VideoCapture(input_path)
        
        # Get video properties
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        self.processing_stats['total_frames'] = total_frames
        self.processing_stats['fps'] = fps
        
        # Setup video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        if not writer.isOpened():
            return {
                'success': False,
                'error': 'Could not create output video file'
            }
        
        # Processing variables
        frame_number = 0
        mudra_timeline = []
        current_mudra = "Initializing..."
        start_time = datetime.now()
        
        print(f"📹 Processing {total_frames} frames at {fps:.1f} fps...")
        print("=" * 60)
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_number += 1
            timestamp = frame_number / fps
            
            # Analyze frame for mudras
            detections = self.analyzer.process_frame(frame, timestamp)
            
            # Get hand data for visualization
            image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            hand_data = self.analyzer.extract_hand_landmarks(image_rgb)
            
            # Smooth detection across frames
            mudra_name = self.analyzer.smooth_detections(detections)
            
            # Update statistics
            if mudra_name not in self.processing_stats['mudras_detected']:
                self.processing_stats['mudras_detected'][mudra_name] = 0
            self.processing_stats['mudras_detected'][mudra_name] += 1
            
            # Track mudra changes for timeline
            if mudra_name != current_mudra:
                mudra_timeline.append({
                    'mudra': mudra_name,
                    'start_time': timestamp,
                    'frame': frame_number
                })
                current_mudra = mudra_name
            
            # Add caption overlay with hand tracking
            additional_info = f"Sanskrit: {self._get_sanskrit_name(mudra_name)}"
            captioned_frame = add_caption_overlay(
                frame, 
                mudra_name, 
                timestamp, 
                frame_number,
                additional_info,
                hand_data
            )
            
            # Write frame
            writer.write(captioned_frame)
            self.processing_stats['frames_processed'] = frame_number
            
            # Progress indicator
            if frame_number % 30 == 0:
                progress = (frame_number / total_frames) * 100
                print(f"⏳ Progress: {progress:.1f}% | Current Mudra: {mudra_name}")
        
        # Cleanup
        cap.release()
        writer.release()
        
        processing_time = (datetime.now() - start_time).total_seconds()
        self.processing_stats['processing_time'] = processing_time
        
        print("=" * 60)
        print(f"✓ Processing complete in {processing_time:.2f} seconds")
        print(f"✓ Output saved to: {output_path}")
        
        # Generate metadata
        metadata = None
        if generate_metadata:
            metadata = self._generate_metadata(
                input_path, 
                output_path, 
                mudra_timeline,
                fps,
                total_frames
            )
            metadata_path = output_path.replace('.mp4', '_metadata.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            print(f"✓ Metadata saved to: {metadata_path}")
        
        return {
            'success': True,
            'output_path': output_path,
            'metadata': metadata,
            'stats': self.processing_stats
        }
    
    def _get_sanskrit_name(self, mudra_name: str) -> str:
        """Get Sanskrit/Hindi name for mudra"""
        sanskrit_names = {
            'Pataka': 'पताक (Flag)',
            'Tripataka': 'त्रिपताक (Three-parts)',
            'Ardhapataka': 'अर्धपताक (Half-flag)',
            'Kartarimukha': 'कर्तरीमुख (Scissors)',
            'Mayura': 'मयूर (Peacock)',
            'Ardhachandra': 'अर्धचन्द्र (Half-moon)',
            'Mushti': 'मुष्टि (Fist)',
            'Shikhara': 'शिखर (Peak)',
            'Kapittha': 'कपित्थ (Wood-apple)',
            'Anjali': 'अञ्जलि (Offering)',
            'Unknown': 'विश्लेषण...'
        }
        return sanskrit_names.get(mudra_name, mudra_name)
    
    def _generate_metadata(self, input_path: str, output_path: str, 
                          mudra_timeline: List[dict], fps: float,
                          total_frames: int) -> dict:
        """Generate comprehensive metadata for the processed video"""
        duration = total_frames / fps
        
        metadata = {
            'input_file': os.path.basename(input_path),
            'output_file': os.path.basename(output_path),
            'processing_date': datetime.now().isoformat(),
            'video_info': {
                'duration_seconds': duration,
                'fps': fps,
                'total_frames': total_frames,
                'frames_processed': self.processing_stats['frames_processed']
            },
            'mudra_timeline': mudra_timeline,
            'mudra_statistics': self.processing_stats['mudras_detected'],
            'performance_metrics': {
                'processing_time_seconds': self.processing_stats['processing_time'],
                'frames_per_second': self.processing_stats['frames_processed'] / 
                                    max(self.processing_stats['processing_time'], 0.001)
            }
        }
        
        return metadata
    
    def get_summary(self) -> str:
        """Get human-readable summary of processing results"""
        stats = self.processing_stats
        total = stats['frames_processed']
        
        summary = f"\n{'='*60}\n"
        summary += "NRITYA ANALYSIS SUMMARY\n"
        summary += f"{'='*60}\n"
        summary += f"Total Frames Processed: {total}\n"
        summary += f"Processing Time: {stats['processing_time']:.2f}s\n"
        summary += f"Processing Speed: {stats['frames_processed']/max(stats['processing_time'], 0.001):.1f} fps\n\n"
        summary += "Detected Mudras:\n"
        summary += "-" * 60 + "\n"
        
        for mudra, count in sorted(stats['mudras_detected'].items(), 
                                   key=lambda x: x[1], reverse=True):
            percentage = (count / total * 100) if total > 0 else 0
            bar = "█" * int(percentage / 5)
            summary += f"{mudra:20s} | {bar:20s} {percentage:5.1f}%\n"
        
        summary += "=" * 60 + "\n"
        
        return summary


def process_video_file(input_path: str, output_path: str = None) -> dict:
    """
    Convenience function to process a video file.
    
    Args:
        input_path: Path to input video
        output_path: Path for output (auto-generated if None)
    
    Returns:
        Processing results dictionary
    """
    if output_path is None:
        base, ext = os.path.splitext(input_path)
        output_path = f"{base}_analyzed{ext}"
    
    processor = VideoProcessor(max_duration=15)
    result = processor.process_video(input_path, output_path)
    
    if result['success']:
        print(processor.get_summary())
    
    return result


if __name__ == "__main__":
    # Test with the video file
    input_video = '/Users/anuragnarsingoju/Projects/faisal/Child_s_Nritya_Video_Generated.mp4'
    output_video = '/Users/anuragnarsingoju/Projects/faisal/output_Child_analyzed.mp4'
    
    result = process_video_file(input_video, output_video)
    
    if result['success']:
        print("\n✅ Video processing completed successfully!")
    else:
        print(f"\n❌ Error: {result.get('error')}")
