"""Debug script to visualize what the detector sees"""
import cv2
import numpy as np

# Load one frame from the video
cap = cv2.VideoCapture('/Users/anuragnarsingoju/Projects/faisal/Dancer_Video_Generation_Request.mp4')
cap.set(cv2.CAP_PROP_POS_FRAMES, 30)  # Frame 30
ret, frame = cap.read()
cap.release()

if ret:
    height, width = frame.shape[:2]
    print(f"Frame size: {width}x{height}")
    
    image_hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    image_ycrcb = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
    
    # Multiple skin ranges
    lower_skin1 = np.array([0, 20, 70], dtype=np.uint8)
    upper_skin1 = np.array([20, 255, 255], dtype=np.uint8)
    mask1 = cv2.inRange(image_hsv, lower_skin1, upper_skin1)
    
    lower_skin2 = np.array([0, 10, 60], dtype=np.uint8)
    upper_skin2 = np.array([25, 180, 255], dtype=np.uint8)
    mask2 = cv2.inRange(image_hsv, lower_skin2, upper_skin2)
    
    lower_ycrcb = np.array([0, 133, 77], dtype=np.uint8)
    upper_ycrcb = np.array([255, 173, 127], dtype=np.uint8)
    mask3 = cv2.inRange(image_ycrcb, lower_ycrcb, upper_ycrcb)
    
    skin_mask = cv2.bitwise_or(mask1, mask2)
    skin_mask = cv2.bitwise_or(skin_mask, mask3)
    
    # Morphology
    kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    kernel_large = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel_small, iterations=2)
    skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel_large, iterations=3)
    skin_mask = cv2.GaussianBlur(skin_mask, (7, 7), 0)
    
    # Find contours
    contours, _ = cv2.findContours(skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    print(f"\nTotal contours found: {len(contours)}")
    
    min_area = width * height * 0.005
    max_area = width * height * 0.40
    print(f"Area range: {min_area} to {max_area}")
    
    valid_contours = []
    for i, contour in enumerate(contours):
        area = cv2.contourArea(contour)
        if area < min_area or area > max_area:
            continue
        
        x, y, w, h = cv2.boundingRect(contour)
        aspect_ratio = float(w) / h if h > 0 else 0
        
        hull = cv2.convexHull(contour)
        hull_area = cv2.contourArea(hull)
        solidity = area / hull_area if hull_area > 0 else 0
        
        print(f"Contour {i}: area={area:.0f}, bbox=({x},{y},{w},{h}), AR={aspect_ratio:.2f}, solidity={solidity:.2f}")
        
        if aspect_ratio < 0.2 or aspect_ratio > 5.0:
            print(f"  -> Rejected: aspect ratio")
            continue
        
        if solidity < 0.3:
            print(f"  -> Rejected: solidity")
            continue
        
        print(f"  -> ACCEPTED")
        valid_contours.append(contour)
        cv2.drawContours(frame, [contour], -1, (0, 255, 0), 2)
        cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
    
    print(f"\nValid contours: {len(valid_contours)}")
    
    cv2.imwrite('/Users/anuragnarsingoju/Projects/faisal/debug_frame.jpg', frame)
    cv2.imwrite('/Users/anuragnarsingoju/Projects/faisal/debug_mask.jpg', skin_mask)
    print("\nDebug images saved")
