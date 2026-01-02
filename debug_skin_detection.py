"""
Debug skin detection to see what's being found
"""
import cv2
import numpy as np

def debug_skin_detection(video_path, frame_num=50):
    """Debug skin detection on a specific frame"""
    cap = cv2.VideoCapture(video_path)
    
    # Jump to specific frame
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        print("Failed to read frame")
        return
    
    height, width = frame.shape[:2]
    print(f"Frame size: {width}x{height}")
    
    # Convert to different color spaces
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    frame_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    frame_ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
    
    # Apply skin detection
    lower_skin1 = np.array([0, 20, 70], dtype=np.uint8)
    upper_skin1 = np.array([20, 255, 255], dtype=np.uint8)
    mask1 = cv2.inRange(frame_hsv, lower_skin1, upper_skin1)
    
    lower_skin2 = np.array([0, 10, 60], dtype=np.uint8)
    upper_skin2 = np.array([25, 180, 255], dtype=np.uint8)
    mask2 = cv2.inRange(frame_hsv, lower_skin2, upper_skin2)
    
    lower_ycrcb = np.array([0, 133, 77], dtype=np.uint8)
    upper_ycrcb = np.array([255, 173, 127], dtype=np.uint8)
    mask3 = cv2.inRange(frame_ycrcb, lower_ycrcb, upper_ycrcb)
    
    skin_mask = cv2.bitwise_or(mask1, mask2)
    skin_mask = cv2.bitwise_or(skin_mask, mask3)
    
    # Focus on upper 75% of frame
    upper_region_height = int(height * 0.75)
    skin_mask_upper = skin_mask.copy()
    skin_mask_upper[upper_region_height:, :] = 0
    
    # Apply morphological operations
    kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    skin_mask_clean = cv2.morphologyEx(skin_mask_upper, cv2.MORPH_OPEN, kernel_small)
    skin_mask_clean = cv2.morphologyEx(skin_mask_clean, cv2.MORPH_CLOSE, kernel)
    
    # Find contours
    contours, _ = cv2.findContours(skin_mask_clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    print(f"\n{'='*70}")
    print(f"SKIN DETECTION ANALYSIS - Frame {frame_num}")
    print(f"{'='*70}")
    print(f"Total contours found: {len(contours)}")
    
    min_area = width * height * 0.01
    max_area = width * height * 0.15
    
    print(f"\nSize filters:")
    print(f"  Min area: {min_area:.0f} pixels ({0.01*100:.1f}% of frame)")
    print(f"  Max area: {max_area:.0f} pixels ({0.15*100:.1f}% of frame)")
    
    print(f"\nContour analysis:")
    for i, contour in enumerate(contours[:10]):  # Top 10 contours
        area = cv2.contourArea(contour)
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = float(w) / h if h > 0 else 0
        
        hull = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull)
        solidity = area / hull_area if hull_area > 0 else 0
        
        y_position = y / height
        
        passed_size = min_area <= area <= max_area
        passed_aspect = 0.2 <= aspect_ratio <= 4.0
        passed_solidity = solidity >= 0.4
        
        print(f"\nContour {i+1}:")
        print(f"  Area: {area:.0f} pixels ({area/(width*height)*100:.2f}% of frame) {'✓' if passed_size else '✗ FAILED'}")
        print(f"  BBox: ({x}, {y}, {w}, {h})")
        print(f"  Y-position: {y_position:.2f} (0=top, 1=bottom)")
        print(f"  Aspect ratio: {aspect_ratio:.2f} {'✓' if passed_aspect else '✗ FAILED'}")
        print(f"  Solidity: {solidity:.2f} {'✓' if passed_solidity else '✗ FAILED'}")
        print(f"  Overall: {'✓ PASS' if all([passed_size, passed_aspect, passed_solidity]) else '✗ FAIL'}")
    
    print(f"\n{'='*70}\n")

if __name__ == "__main__":
    video_path = '/Users/anuragnarsingoju/Projects/faisal/Dancer_Video_Generation_Request.mp4'
    # Check multiple frames
    for frame_num in [30, 60, 90, 120, 150]:
        debug_skin_detection(video_path, frame_num)
