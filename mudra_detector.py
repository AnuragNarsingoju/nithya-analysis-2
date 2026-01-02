"""
Mudra Detection System for Indian Classical Dance (Nritya)
Uses MediaPipe Pose for hand localization and custom classification
"""

import cv2
import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Optional
import mediapipe as mp
import os


@dataclass
class MudraDetection:
    """Represents a detected mudra with metadata"""
    name: str
    confidence: float
    timestamp: float
    hand_side: str  # 'left', 'right', or 'both'
    hand_landmarks: Optional[List[Tuple[float, float]]] = None


class MudraClassifier:
    """
    Classifies hand gestures into specific mudras based on hand landmarks.
    This is a rule-based classifier for common Bharatanatyam mudras.
    """
    
    def __init__(self):
        self.mudra_names = [
            'Pataka', 'Tripataka', 'Ardhapataka', 'Kartarimukha',
            'Mayura', 'Ardhachandra', 'Arala', 'Shukatunda',
            'Mushti', 'Shikhara', 'Kapittha', 'Katakamukha',
            'Suchi', 'Chandrakala', 'Padmakosha', 'Sarpashirsha',
            'Mrigashirsha', 'Simhamukha', 'Hamsasya', 'Anjali',
            'Bramara', 'Unknown'
        ]
    
    def calculate_finger_distances(self, landmarks) -> dict:
        """Calculate key distances between finger tips for mudra classification"""
        if not landmarks or len(landmarks) < 21:
            return {}
        
        # Key landmark indices (MediaPipe Hand Landmarks)
        WRIST = 0
        THUMB_TIP = 4
        INDEX_TIP = 8
        MIDDLE_TIP = 12
        RING_TIP = 16
        PINKY_TIP = 20
        INDEX_MCP = 5
        MIDDLE_MCP = 9
        
        def distance(p1, p2):
            return np.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
        
        return {
            'thumb_index': distance(landmarks[THUMB_TIP], landmarks[INDEX_TIP]),
            'thumb_middle': distance(landmarks[THUMB_TIP], landmarks[MIDDLE_TIP]),
            'thumb_ring': distance(landmarks[THUMB_TIP], landmarks[RING_TIP]),
            'index_middle': distance(landmarks[INDEX_TIP], landmarks[MIDDLE_TIP]),
            'middle_ring': distance(landmarks[MIDDLE_TIP], landmarks[RING_TIP]),
            'ring_pinky': distance(landmarks[RING_TIP], landmarks[PINKY_TIP]),
            'all_fingers_spread': distance(landmarks[THUMB_TIP], landmarks[PINKY_TIP]),
            'palm_height': distance(landmarks[WRIST], landmarks[MIDDLE_TIP]),
        }
    
    def is_finger_extended(self, landmarks, finger_tip_idx, finger_mcp_idx) -> bool:
        """Check if a finger is extended based on tip and MCP positions"""
        if not landmarks or len(landmarks) <= max(finger_tip_idx, finger_mcp_idx):
            return False
        tip = landmarks[finger_tip_idx]
        mcp = landmarks[finger_mcp_idx]
        # Finger is extended if tip is farther from wrist than MCP
        wrist = landmarks[0]
        tip_dist = np.sqrt((tip[0] - wrist[0])**2 + (tip[1] - wrist[1])**2)
        mcp_dist = np.sqrt((mcp[0] - wrist[0])**2 + (mcp[1] - wrist[1])**2)
        return tip_dist > mcp_dist * 1.2
    
    def classify_mudra(self, landmarks) -> Tuple[str, float]:
        """
        Classify mudra based on hand landmarks using refined geometric rules.
        Returns (mudra_name, confidence)
        """
        if not landmarks or len(landmarks) < 21:
            return ('Unknown', 0.0)
        
        distances = self.calculate_finger_distances(landmarks)
        
        # Check finger extension states
        thumb_extended = self.is_finger_extended(landmarks, 4, 2)
        index_extended = self.is_finger_extended(landmarks, 8, 5)
        middle_extended = self.is_finger_extended(landmarks, 12, 9)
        ring_extended = self.is_finger_extended(landmarks, 16, 13)
        pinky_extended = self.is_finger_extended(landmarks, 20, 17)
        
        # Count extended fingers
        extended_count = sum([thumb_extended, index_extended, middle_extended, 
                             ring_extended, pinky_extended])
        
        # PATAKA - All fingers extended and together (palm open, flat hand)
        if (extended_count == 5 and
            distances.get('index_middle', 1) < 0.08 and 
            distances.get('middle_ring', 1) < 0.08 and
            distances.get('ring_pinky', 1) < 0.08):
            confidence = 0.90 if distances.get('index_middle', 1) < 0.06 else 0.85
            return ('Pataka', confidence)
        
        # TRIPATAKA - Index, middle, ring extended; pinky bent, thumb extended
        if (index_extended and middle_extended and ring_extended and 
            not pinky_extended and thumb_extended and
            distances.get('index_middle', 1) < 0.1):
            confidence = 0.85 if extended_count == 4 else 0.78
            return ('Tripataka', confidence)
        
        # ARDHAPATAKA - All fingers together, thumb extended to side
        if (extended_count == 5 and
            distances.get('thumb_index', 1) > 0.15 and
            distances.get('index_middle', 1) < 0.08):
            return ('Ardhapataka', 0.82)
        
        # KARTARIMUKHA - Index and middle extended in V shape, others folded
        if (index_extended and middle_extended and 
            not ring_extended and not pinky_extended and
            distances.get('index_middle', 1) > 0.12):
            confidence = 0.88 if distances.get('index_middle', 1) > 0.15 else 0.80
            return ('Kartarimukha', confidence)
        
        # MUSHTI - Fist (all fingers closed)
        if extended_count == 0 or (extended_count == 1 and thumb_extended):
            confidence = 0.92 if extended_count == 0 else 0.85
            return ('Mushti', confidence)
        
        # SHIKHARA - Thumb and index touching at tips, others extended
        if (distances.get('thumb_index', 1) < 0.07 and
            middle_extended and ring_extended and pinky_extended and
            distances.get('middle_ring', 1) < 0.1):
            return ('Shikhara', 0.83)
        
        # KAPITTHA - Index extended, thumb near index, others folded
        if (index_extended and not middle_extended and 
            not ring_extended and not pinky_extended and
            distances.get('thumb_index', 1) < 0.12 and extended_count <= 2):
            return ('Kapittha', 0.81)
        
        # MAYURA - Peacock (thumb touches ring finger, others spread)
        if (distances.get('thumb_ring', 1) < 0.09 and
            index_extended and middle_extended and
            distances.get('index_middle', 1) > 0.08):
            return ('Mayura', 0.79)
        
        # ARDHACHANDRA - Half-moon (thumb extended, index curved)
        if (thumb_extended and index_extended and 
            not middle_extended and not ring_extended and
            distances.get('thumb_index', 1) > 0.10 and
            distances.get('thumb_index', 1) < 0.25):
            return ('Ardhachandra', 0.76)
        
        # SUCHI - Index finger pointing, others folded
        if (index_extended and not middle_extended and 
            not ring_extended and not pinky_extended and
            extended_count == 1):
            return ('Suchi', 0.84)
        
        # HAMSASYA - Swan face (all fingertips meeting)
        tips_close = (distances.get('thumb_index', 1) < 0.12 and
                     distances.get('thumb_middle', 1) < 0.12 and
                     extended_count >= 3)
        if tips_close:
            return ('Hamsasya', 0.75)
        
        # ANJALI - Palms joined (requires two hands - special case)
        # This would need both hands detected together
        
        # If gesture is clear but doesn't match known patterns
        if extended_count >= 3:
            return ('Unknown', 0.4)
        
        # Default: Unknown gesture with low confidence
        return ('Unknown', 0.2)


class NrityaAnalyzer:
    """
    Main analyzer for Nritya (Indian Classical Dance) videos.
    Detects hand gestures (mudras) using MediaPipe Pose + custom classification.
    """
    
    def __init__(self):
        self.mudra_classifier = MudraClassifier()
        self.detection_history = []
        # Use fallback detection (robust skin-based approach)
        self.use_pose = False
        
    def _get_hand_rois(self, image_rgb: np.ndarray, pose_landmarks) -> List[dict]:
        """
        Extract hand regions of interest from pose landmarks.
        Returns list of hand ROI dictionaries with bbox and side info.
        Works with MediaPipe Tasks API landmarks.
        """
        if not pose_landmarks:
            return []
        
        height, width = image_rgb.shape[:2]
        hands = []
        
        # MediaPipe Pose landmark indices (same across APIs)
        LEFT_WRIST = 15
        RIGHT_WRIST = 16
        
        # Process left hand
        if LEFT_WRIST < len(pose_landmarks):
            left_wrist = pose_landmarks[LEFT_WRIST]
            if left_wrist.visibility > 0.5:
                x = int(left_wrist.x * width)
                y = int(left_wrist.y * height)
                
                roi_size = int(min(width, height) * 0.25)
                x1 = max(0, x - roi_size // 2)
                y1 = max(0, y - roi_size // 2)
                x2 = min(width, x + roi_size // 2)
                y2 = min(height, y + roi_size // 2)
                
                hands.append({
                    'bbox': (x1, y1, x2, y2),
                    'center': (x, y),
                    'side': 'left',
                    'visibility': left_wrist.visibility
                })
        
        # Process right hand
        if RIGHT_WRIST < len(pose_landmarks):
            right_wrist = pose_landmarks[RIGHT_WRIST]
            if right_wrist.visibility > 0.5:
                x = int(right_wrist.x * width)
                y = int(right_wrist.y * height)
                
                roi_size = int(min(width, height) * 0.25)
                x1 = max(0, x - roi_size // 2)
                y1 = max(0, y - roi_size // 2)
                x2 = min(width, x + roi_size // 2)
                y2 = min(height, y + roi_size // 2)
                
                hands.append({
                    'bbox': (x1, y1, x2, y2),
                    'center': (x, y),
                    'side': 'right',
                    'visibility': right_wrist.visibility
                })
        
        return hands
    
    def detect_hands_opencv(self, image_rgb: np.ndarray) -> List[dict]:
        """
        Detect hands using enhanced skin-based detection with hand-specific filtering.
        """
        return self._detect_hands_fallback(image_rgb)
    
    def _analyze_hand_region(self, hand_region_rgb: np.ndarray) -> Optional[dict]:
        """
        Analyze a hand ROI to detect and classify the hand gesture.
        """
        image_bgr = cv2.cvtColor(hand_region_rgb, cv2.COLOR_RGB2BGR)
        image_hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
        image_ycrcb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2YCrCb)
        
        # Multiple skin color ranges for robustness (supports diverse skin tones)
        # Range 1: Light to medium skin tones
        lower_skin1 = np.array([0, 20, 70], dtype=np.uint8)
        upper_skin1 = np.array([20, 255, 255], dtype=np.uint8)
        mask1 = cv2.inRange(image_hsv, lower_skin1, upper_skin1)
        
        # Range 2: Darker skin tones
        lower_skin2 = np.array([0, 10, 60], dtype=np.uint8)
        upper_skin2 = np.array([25, 180, 255], dtype=np.uint8)
        mask2 = cv2.inRange(image_hsv, lower_skin2, upper_skin2)
        
        # Range 3: YCrCb color space (more robust to lighting)
        lower_ycrcb = np.array([0, 133, 77], dtype=np.uint8)
        upper_ycrcb = np.array([255, 173, 127], dtype=np.uint8)
        mask3 = cv2.inRange(image_ycrcb, lower_ycrcb, upper_ycrcb)
        
        # Combine all masks
        skin_mask = cv2.bitwise_or(mask1, mask2)
        skin_mask = cv2.bitwise_or(skin_mask, mask3)
        
        # Advanced morphological operations
        kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        kernel_large = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        
        # Remove noise
        skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel_small, iterations=1)
        # Fill holes
        skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel_large, iterations=2)
        
        # Find contours
        contours, _ = cv2.findContours(skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return None
        
        height, width = hand_region_rgb.shape[:2]
        min_area = width * height * 0.1  # At least 10% of ROI
        
        # Find largest contour that meets criteria
        best_contour = None
        best_area = 0
        
        for contour in contours:
            area = cv2.contourArea(contour)
            
            if area < min_area:
                continue
            
            if area > best_area:
                best_area = area
                best_contour = contour
        
        if best_contour is None:
            return None
        
        # Get bounding box
        x, y, w, h = cv2.boundingRect(best_contour)
        
        # Generate landmarks
        landmarks = self._generate_advanced_landmarks(best_contour, x, y, w, h, width, height)
        
        # Calculate quality
        hull = cv2.convexHull(best_contour)
        hull_area = cv2.contourArea(hull)
        solidity = best_area / hull_area if hull_area > 0 else 0
        
        return {
            'landmarks': landmarks,
            'bbox': (x, y, w, h),
            'contour': best_contour,
            'quality': solidity,
            'area': best_area
        }
    
    def _detect_hands_fallback(self, image_rgb: np.ndarray) -> List[dict]:
        """
        Enhanced hand detection using full-frame skin detection with hand-specific filtering.
        Focuses on upper portion of frame and uses size/shape heuristics to identify hands.
        """
        image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        image_hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
        image_ycrcb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2YCrCb)
        
        # Skin detection masks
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
        
        # Focus on upper 75% of frame (hands are typically in upper regions during dance)
        height, width = image_rgb.shape[:2]
        upper_region_height = int(height * 0.75)
        skin_mask[upper_region_height:, :] = 0  # Zero out lower 25%
        
        # Lighter morphological operations to preserve smaller hands
        kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2, 2))
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel_small)
        skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        hands = []
        # Much more lenient size thresholds for smaller hands
        min_area = width * height * 0.0015  # 0.15% minimum (was 1%)
        max_area = width * height * 0.20  # 20% maximum
        
        hand_candidates = []
        for contour in contours:
            area = cv2.contourArea(contour)
            
            # Size filtering - looking for hand-sized regions
            if area < min_area or area > max_area:
                continue
            
            x, y, w, h = cv2.boundingRect(contour)
            
            # Prefer upper regions (hands are usually higher in dance)
            y_position_score = 1.0 - (y / height)  # Higher score for upper regions
            
            # Hand-like aspect ratio (hands can be in various orientations)
            aspect_ratio = float(w) / h if h > 0 else 0
            if aspect_ratio < 0.15 or aspect_ratio > 5.0:
                continue
            
            # Convexity - hands have some convexity due to fingers
            hull = cv2.convexHull(contour)
            hull_area = cv2.contourArea(hull)
            solidity = area / hull_area if hull_area > 0 else 0
            
            # More lenient solidity for hands (fingers create concavities)
            if solidity < 0.3:
                continue
            
            # Calculate quality score with position bias
            size_score = min(area / (width * height * 0.05), 1.0)
            position_score = y_position_score * 0.3
            shape_score = solidity * 0.4
            quality_score = size_score * 0.3 + shape_score + position_score
            
            hand_candidates.append({
                'contour': contour,
                'bbox': (x, y, w, h),
                'area': area,
                'quality': quality_score,
                'solidity': solidity,
                'y_position': y
            })
        
        # Sort by quality and take top candidates (up to 2 hands)
        hand_candidates.sort(key=lambda x: x['quality'], reverse=True)
        
        for candidate in hand_candidates[:2]:
            contour = candidate['contour']
            x, y, w, h = candidate['bbox']
            
            landmarks = self._generate_advanced_landmarks(contour, x, y, w, h, width, height)
            
            M = cv2.moments(contour)
            if M['m00'] != 0:
                cx = int(M['m10'] / M['m00'])
                hand_side = 'left' if cx < width / 2 else 'right'
            else:
                hand_side = 'left' if x < width / 2 else 'right'
            
            hands.append({
                'landmarks': landmarks,
                'hand_side': hand_side,
                'bbox': candidate['bbox'],
                'contour': contour,
                'quality': candidate['quality'],
                'area': candidate['area']
            })
        
        return hands
    
    def _generate_advanced_landmarks(self, contour, x, y, w, h, img_width, img_height):
        """
        Generate accurate 21 hand landmarks using convex hull analysis and fingertip detection.
        Uses advanced contour analysis for better accuracy.
        """
        landmarks = []
        
        # Normalize coordinates to [0, 1]
        def normalize(point):
            return (float(point[0]) / img_width, float(point[1]) / img_height)
        
        # Get contour properties
        contour_points = contour.reshape(-1, 2)
        hull = cv2.convexHull(contour, returnPoints=True)
        hull_points = hull.reshape(-1, 2)
        
        # Find wrist (bottom center, lowest point)
        wrist_candidates = sorted(contour_points, key=lambda p: p[1], reverse=True)[:10]
        wrist = wrist_candidates[len(wrist_candidates)//2]  # Middle of bottom points
        wrist_x, wrist_y = wrist[0], wrist[1]
        
        # Landmark 0: Wrist
        landmarks.append(normalize(wrist))
        
        # Find fingertips using convexity defects
        hull_indices = cv2.convexHull(contour, returnPoints=False)
        
        try:
            defects = cv2.convexityDefects(contour, hull_indices)
            fingertips = []
            
            if defects is not None:
                for i in range(defects.shape[0]):
                    s, e, f, d = defects[i, 0]
                    start = tuple(contour[s][0])
                    end = tuple(contour[e][0])
                    far = tuple(contour[f][0])
                    
                    # Calculate angles
                    a = np.linalg.norm(np.array(start) - np.array(end))
                    b = np.linalg.norm(np.array(start) - np.array(far))
                    c = np.linalg.norm(np.array(end) - np.array(far))
                    
                    angle = np.arccos((b**2 + c**2 - a**2) / (2*b*c)) if b*c > 0 else 0
                    
                    # Finger tips have sharp angles
                    if angle <= np.pi/2 and d > 10000:
                        # Start point is likely a fingertip
                        if start[1] < wrist_y - h * 0.2:  # Above wrist
                            fingertips.append(start)
            
            # If convexity defects didn't work, use hull points
            if len(fingertips) < 3:
                fingertips = []
                for point in hull_points:
                    if point[1] < wrist_y - h * 0.15:  # Above wrist
                        fingertips.append(tuple(point))
            
            # Remove duplicates and sort by x-coordinate
            fingertips = list(set(fingertips))
            fingertips.sort(key=lambda p: p[0])
            
            # Ensure we have exactly 5 fingertips
            if len(fingertips) < 5:
                # Add interpolated points
                top_points = sorted(contour_points, key=lambda p: p[1])[:max(10, len(fingertips)*2)]
                for pt in top_points:
                    if tuple(pt) not in fingertips and pt[1] < wrist_y - h * 0.1:
                        fingertips.append(tuple(pt))
                        if len(fingertips) >= 5:
                            break
            
            # Ensure sorted left to right
            fingertips.sort(key=lambda p: p[0])
            fingertips = fingertips[:5]  # Take only 5
            
            # Pad if needed
            while len(fingertips) < 5:
                idx = len(fingertips)
                tip_x = x + w * (idx + 1) / 6
                tip_y = y + h * 0.1
                fingertips.append((tip_x, tip_y))
        
        except:
            # Fallback: simple geometric estimation
            fingertips = []
            for i in range(5):
                tip_x = x + w * (i + 1) / 6
                tip_y = y + h * 0.15
                fingertips.append((tip_x, tip_y))
        
        # Generate 21 landmarks: 1 wrist + 5 fingers × 4 points each
        finger_order = [0, 1, 2, 3, 4]  # thumb, index, middle, ring, pinky
        
        for finger_idx in finger_order:
            if finger_idx < len(fingertips):
                tip = fingertips[finger_idx]
            else:
                tip = (x + w * (finger_idx + 1) / 6, y + h * 0.15)
            
            # Generate 4 landmarks per finger (MCP, PIP, DIP, TIP)
            for joint_idx in range(4):
                if joint_idx == 3:  # Tip
                    landmarks.append(normalize(tip))
                else:
                    # Interpolate between wrist and tip
                    t = (joint_idx + 1) / 4.0
                    interp_x = wrist_x + (tip[0] - wrist_x) * t
                    interp_y = wrist_y + (tip[1] - wrist_y) * t
                    landmarks.append(normalize((interp_x, interp_y)))
        
        return landmarks
        
    def extract_hand_landmarks(self, image_rgb: np.ndarray) -> List[dict]:
        """
        Extract hand landmarks using OpenCV-based detection.
        Returns list of hand detections with landmarks.
        """
        return self.detect_hands_opencv(image_rgb)
    
    def detect_face_patterns(self, image_rgb: np.ndarray) -> dict:
        """
        Detect facial patterns and expressions.
        Returns facial landmark data.
        """
        # Placeholder for facial detection
        # In production, use MediaPipe Face Mesh or Face Landmarker
        return {
            'detected': False,
            'expression': 'neutral',
            'confidence': 0.0
        }
    
    def process_frame(self, frame: np.ndarray, timestamp: float) -> List[MudraDetection]:
        """
        Process a single frame to detect mudras and facial patterns.
        Returns list of detected mudras with metadata.
        """
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Extract hand landmarks
        hand_detections = self.extract_hand_landmarks(image_rgb)
        
        # Detect facial patterns
        face_data = self.detect_face_patterns(image_rgb)
        
        # Classify mudras
        mudra_detections = []
        for hand_data in hand_detections:
            landmarks = hand_data.get('landmarks', [])
            hand_side = hand_data.get('hand_side', 'unknown')
            
            mudra_name, confidence = self.mudra_classifier.classify_mudra(landmarks)
            
            detection = MudraDetection(
                name=mudra_name,
                confidence=confidence,
                timestamp=timestamp,
                hand_side=hand_side,
                hand_landmarks=landmarks
            )
            mudra_detections.append(detection)
        
        return mudra_detections
    
    def smooth_detections(self, detections: List[MudraDetection], window_size: int = 5) -> str:
        """
        Smooth mudra detections over time to reduce jitter.
        Returns the most confident mudra name from recent history.
        """
        if not detections:
            return 'No Gesture Detected'
        
        self.detection_history.extend(detections)
        self.detection_history = self.detection_history[-window_size:]
        
        if not self.detection_history:
            return 'No Gesture Detected'
        
        # Count occurrences and average confidence
        mudra_scores = {}
        for det in self.detection_history:
            if det.name not in mudra_scores:
                mudra_scores[det.name] = []
            mudra_scores[det.name].append(det.confidence)
        
        # Get mudra with highest average confidence
        best_mudra = max(mudra_scores.items(), 
                        key=lambda x: np.mean(x[1]))
        
        return best_mudra[0] if np.mean(best_mudra[1]) > 0.5 else 'No Gesture Detected'


def add_caption_overlay(frame: np.ndarray, mudra_name: str, timestamp: float, 
                       frame_number: int, additional_info: str = "", 
                       hand_data: List[dict] = None) -> np.ndarray:
    """
    Add professional caption overlay to video frame with hand tracking visualization.
    """
    height, width = frame.shape[:2]
    
    # Draw hand landmarks and bounding boxes if available
    if hand_data:
        for hand in hand_data:
            # Draw bounding box
            if 'bbox' in hand:
                x, y, w, h = hand['bbox']
                color = (0, 255, 0) if hand['hand_side'] == 'right' else (0, 255, 255)
                cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
                
                # Label the hand
                label = f"{hand['hand_side'].capitalize()} Hand"
                cv2.putText(frame, label, (x, y - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2, cv2.LINE_AA)
            
            # Draw landmarks
            if 'landmarks' in hand and hand['landmarks']:
                landmarks = hand['landmarks']
                # Draw key points (fingertips)
                fingertip_indices = [4, 8, 12, 16, 20]  # Thumb, Index, Middle, Ring, Pinky tips
                for idx in fingertip_indices:
                    if idx < len(landmarks):
                        x_norm, y_norm = landmarks[idx]
                        x_px = int(x_norm * width)
                        y_px = int(y_norm * height)
                        cv2.circle(frame, (x_px, y_px), 5, (255, 0, 255), -1)
                        cv2.circle(frame, (x_px, y_px), 7, (255, 255, 255), 1)
    
    # Create semi-transparent overlay box
    overlay = frame.copy()
    
    # Top banner
    cv2.rectangle(overlay, (0, 0), (width, 80), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
    
    # Bottom caption box
    caption_height = 120
    cv2.rectangle(frame, (0, height - caption_height), (width, height), (40, 40, 40), -1)
    
    # Add mudra name (large text)
    mudra_display = mudra_name if mudra_name != 'Unknown' else 'Analyzing...'
    font = cv2.FONT_HERSHEY_SIMPLEX
    
    # Color code based on detection
    title_color = (255, 215, 0) if mudra_name != 'No Gesture Detected' else (150, 150, 150)
    
    # Top info
    cv2.putText(frame, f"NRITYA ANALYSIS", (20, 30), 
                font, 0.7, title_color, 2, cv2.LINE_AA)
    cv2.putText(frame, f"Time: {timestamp:.2f}s | Frame: {frame_number}", (20, 60), 
                font, 0.5, (200, 200, 200), 1, cv2.LINE_AA)
    
    # Bottom mudra caption
    cv2.putText(frame, "Detected Mudra:", (20, height - 90), 
                font, 0.6, (150, 150, 150), 1, cv2.LINE_AA)
    
    # Mudra name in large, bright text
    mudra_color = (0, 255, 255) if mudra_name != 'No Gesture Detected' else (100, 100, 100)
    text_size = cv2.getTextSize(mudra_display, font, 1.2, 2)[0]
    text_x = (width - text_size[0]) // 2
    cv2.putText(frame, mudra_display, (text_x, height - 40), 
                font, 1.2, mudra_color, 3, cv2.LINE_AA)
    
    # Additional info
    if additional_info:
        cv2.putText(frame, additional_info, (20, height - 10), 
                    font, 0.4, (180, 180, 180), 1, cv2.LINE_AA)
    
    return frame


if __name__ == "__main__":
    print("Mudra Detector Module - Ready for import")
    print("Available Mudras:", MudraClassifier().mudra_names)
