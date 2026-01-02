"""
Debug script to visualize hand detection and mudra classification
"""
import cv2
import numpy as np
from mudra_detector import NrityaAnalyzer

def debug_video(video_path, max_frames=50):
    """Debug hand detection on video"""
    cap = cv2.VideoCapture(video_path)
    analyzer = NrityaAnalyzer()
    
    frame_count = 0
    detected_count = 0
    mudra_counts = {}
    
    print(f"\n{'='*70}")
    print(f"DEBUG: Analyzing {video_path}")
    print(f"{'='*70}\n")
    
    while cap.isOpened() and frame_count < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        
        frame_count += 1
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Detect hands
        hands = analyzer.detect_hands_opencv(frame_rgb)
        
        if hands:
            detected_count += 1
            print(f"Frame {frame_count}: {len(hands)} hand(s) detected")
            
            for i, hand in enumerate(hands):
                print(f"  Hand {i+1}:")
                print(f"    - Side: {hand.get('hand_side', 'unknown')}")
                print(f"    - BBox: {hand.get('bbox', 'N/A')}")
                print(f"    - Quality: {hand.get('quality', 0):.3f}")
                print(f"    - Area: {hand.get('area', 0):.0f} pixels")
                
                # Classify mudra
                if 'landmarks' in hand and hand['landmarks']:
                    mudra_name, confidence = analyzer.mudra_classifier.classify_mudra(hand['landmarks'])
                    print(f"    - Mudra: {mudra_name} (confidence: {confidence:.2f})")
                    
                    if mudra_name != 'Unknown':
                        mudra_counts[mudra_name] = mudra_counts.get(mudra_name, 0) + 1
                
                # Visualize on frame
                x, y, w, h = hand['bbox']
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                if 'landmarks' in hand and hand['landmarks']:
                    for lx, ly in hand['landmarks']:
                        cv2.circle(frame, (int(lx), int(ly)), 3, (255, 0, 0), -1)
        else:
            if frame_count % 10 == 0:
                print(f"Frame {frame_count}: No hands detected")
    
    cap.release()
    
    print(f"\n{'='*70}")
    print(f"SUMMARY")
    print(f"{'='*70}")
    print(f"Total frames analyzed: {frame_count}")
    print(f"Frames with hands detected: {detected_count} ({detected_count/frame_count*100:.1f}%)")
    print(f"\nMudra distribution:")
    for mudra, count in sorted(mudra_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {mudra}: {count} detections")
    print(f"{'='*70}\n")

if __name__ == "__main__":
    video_path = '/Users/anuragnarsingoju/Projects/faisal/Dancer_Video_Generation_Request.mp4'
    debug_video(video_path, max_frames=192)
