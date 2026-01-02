"""
Video Content Validator for Nritya Analysis
Validates if uploaded video is suitable for dance/mudra analysis
"""

import cv2
import numpy as np
from typing import Tuple, Dict


class VideoContentValidator:
    """
    Validates video content to ensure it's suitable for dance analysis.
    Checks for human presence, motion patterns, and relevance.
    """
    
    def __init__(self):
        self.min_motion_score = 0.15
        self.min_skin_percentage = 2.0
        self.min_quality_score = 0.3
    
    def validate_video_content(self, video_path: str) -> Tuple[bool, str, Dict]:
        """
        Comprehensive video validation to detect if it's dance-related.
        
        Returns:
            (is_valid, message, metrics)
        """
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            return False, "Cannot open video file", {}
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Sample frames for analysis
        sample_rate = max(1, int(fps / 2))  # Sample 2 frames per second
        sample_indices = list(range(0, frame_count, sample_rate))[:30]  # Max 30 samples
        
        metrics = {
            'has_humans': False,
            'motion_score': 0.0,
            'skin_percentage': 0.0,
            'frame_quality': 0.0,
            'hand_presence': 0.0,
            'upper_body_activity': 0.0
        }
        
        prev_frame_gray = None
        motion_scores = []
        skin_percentages = []
        hand_detections = []
        upper_body_activity = []
        
        for frame_idx in sample_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            
            if not ret:
                continue
            
            height, width = frame.shape[:2]
            
            # 1. Motion Analysis (optical flow)
            frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            if prev_frame_gray is not None:
                flow = cv2.calcOpticalFlowFarneback(
                    prev_frame_gray, frame_gray, None,
                    0.5, 3, 15, 3, 5, 1.2, 0
                )
                
                magnitude, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
                motion_score = np.mean(magnitude)
                motion_scores.append(motion_score)
                
                # Upper body activity (top 60% of frame)
                upper_region = magnitude[:int(height * 0.6), :]
                upper_activity = np.mean(upper_region)
                upper_body_activity.append(upper_activity)
            
            prev_frame_gray = frame_gray
            
            # 2. Skin Detection (human presence)
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
            
            # Multiple skin ranges
            lower_skin1 = np.array([0, 20, 70], dtype=np.uint8)
            upper_skin1 = np.array([20, 255, 255], dtype=np.uint8)
            mask1 = cv2.inRange(hsv, lower_skin1, upper_skin1)
            
            lower_ycrcb = np.array([0, 133, 77], dtype=np.uint8)
            upper_ycrcb = np.array([255, 173, 127], dtype=np.uint8)
            mask2 = cv2.inRange(ycrcb, lower_ycrcb, upper_ycrcb)
            
            skin_mask = cv2.bitwise_or(mask1, mask2)
            skin_percentage = (np.sum(skin_mask > 0) / (width * height)) * 100
            skin_percentages.append(skin_percentage)
            
            # 3. Hand/Arm Detection (look for elongated skin regions in upper frame)
            upper_frame = skin_mask[:int(height * 0.7), :]
            contours, _ = cv2.findContours(upper_frame, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            hand_count = 0
            for contour in contours:
                area = cv2.contourArea(contour)
                if area > 500 and area < width * height * 0.2:
                    x, y, w, h = cv2.boundingRect(contour)
                    aspect_ratio = float(w) / h if h > 0 else 0
                    if 0.3 < aspect_ratio < 3.0:  # Hand-like shapes
                        hand_count += 1
            
            hand_detections.append(min(hand_count / 2.0, 1.0))  # Normalize to [0, 1]
        
        cap.release()
        
        # Calculate metrics
        if motion_scores:
            metrics['motion_score'] = float(np.mean(motion_scores))
        
        if skin_percentages:
            metrics['skin_percentage'] = float(np.mean(skin_percentages))
            metrics['has_humans'] = metrics['skin_percentage'] > self.min_skin_percentage
        
        if hand_detections:
            metrics['hand_presence'] = float(np.mean(hand_detections))
        
        if upper_body_activity:
            metrics['upper_body_activity'] = float(np.mean(upper_body_activity))
        
        # Overall quality score
        quality_score = (
            min(metrics['motion_score'] / 2.0, 1.0) * 0.25 +
            min(metrics['skin_percentage'] / 15.0, 1.0) * 0.30 +
            metrics['hand_presence'] * 0.25 +
            min(metrics['upper_body_activity'] / 1.5, 1.0) * 0.20
        )
        metrics['frame_quality'] = quality_score
        
        # Validation logic
        is_valid = True
        message = "Video is suitable for dance analysis"
        
        if not metrics['has_humans']:
            is_valid = False
            message = "No human detected in video. Please upload a video with people."
        elif metrics['motion_score'] < self.min_motion_score:
            is_valid = False
            message = "Video has insufficient motion. Please upload an active dance video."
        elif quality_score < self.min_quality_score:
            is_valid = False
            message = "Video quality insufficient for dance analysis. Ensure good lighting and clear visibility."
        elif metrics['hand_presence'] < 0.1:
            is_valid = False
            message = "Hands/arms not clearly visible. Please ensure hands are in frame for mudra detection."
        
        # Add recommendations if valid but borderline
        if is_valid and quality_score < 0.5:
            message += " (Note: Video quality is acceptable but could be improved with better lighting and closer framing.)"
        
        return is_valid, message, metrics
    
    def get_validation_report(self, metrics: Dict) -> str:
        """Generate a detailed validation report"""
        report = "\n" + "="*60 + "\n"
        report += "VIDEO CONTENT VALIDATION REPORT\n"
        report += "="*60 + "\n"
        
        report += f"✓ Human Presence: {'YES' if metrics['has_humans'] else 'NO'}\n"
        report += f"  Skin Detection: {metrics['skin_percentage']:.1f}% of frame\n\n"
        
        report += f"✓ Motion Analysis: {metrics['motion_score']:.3f}\n"
        report += f"  Upper Body Activity: {metrics['upper_body_activity']:.3f}\n\n"
        
        report += f"✓ Hand/Arm Visibility: {metrics['hand_presence']:.1%}\n\n"
        
        report += f"Overall Quality Score: {metrics['frame_quality']:.2f}/1.00\n"
        
        if metrics['frame_quality'] >= 0.7:
            report += "Rating: ⭐⭐⭐⭐⭐ EXCELLENT\n"
        elif metrics['frame_quality'] >= 0.5:
            report += "Rating: ⭐⭐⭐⭐ GOOD\n"
        elif metrics['frame_quality'] >= 0.3:
            report += "Rating: ⭐⭐⭐ ACCEPTABLE\n"
        else:
            report += "Rating: ⭐⭐ POOR\n"
        
        report += "="*60 + "\n"
        
        return report


if __name__ == "__main__":
    validator = VideoContentValidator()
    test_video = "/Users/anuragnarsingoju/Projects/faisal/Dancer_Video_Generation_Request.mp4"
    
    is_valid, message, metrics = validator.validate_video_content(test_video)
    print(f"\nValidation Result: {'✅ VALID' if is_valid else '❌ INVALID'}")
    print(f"Message: {message}")
    print(validator.get_validation_report(metrics))
