"""
Face recognition and liveness detection module for FaceLock.
Handles face encodings, matching, and anti-spoofing measures.
"""

import time
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
import cv2
import face_recognition
from scipy.spatial import distance as dist


class FaceRecognizer:
    """Handles face detection, recognition, and liveness checks."""
    
    def __init__(self, tolerance: float = 0.5):
        """Initialize face recognizer.
        
        Args:
            tolerance: Face matching tolerance (lower = stricter, default 0.5)
        """
        self.tolerance = tolerance
        self.known_encodings: List[np.ndarray] = []
        self.failed_attempts = 0
        self.lockout_until = 0
        self.max_failed_attempts = 5
    
    def set_known_encodings(self, encodings: List[np.ndarray]):
        """Set the known face encodings for the enrolled user.
        
        Args:
            encodings: List of face encodings
        """
        self.known_encodings = encodings
    
    def detect_faces(self, frame: np.ndarray, scale: float = 0.25) -> Tuple[List, List]:
        """Detect faces in a frame.
        
        Args:
            frame: BGR image from OpenCV
            scale: Downscale factor for speed (default 0.25 = 25%)
            
        Returns:
            Tuple of (face_locations, face_encodings)
        """
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Downscale for faster processing
        small_frame = cv2.resize(rgb_frame, (0, 0), fx=scale, fy=scale)
        
        # Detect faces
        face_locations = face_recognition.face_locations(small_frame, model='hog')
        
        # Scale locations back up
        face_locations = [(int(top/scale), int(right/scale), int(bottom/scale), int(left/scale))
                         for (top, right, bottom, left) in face_locations]
        
        # Get encodings for detected faces
        face_encodings = []
        if face_locations:
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        
        return face_locations, face_encodings
    
    def recognize_face(self, face_encoding: np.ndarray) -> Tuple[bool, float]:
        """Compare a face encoding against known encodings.
        
        Args:
            face_encoding: Face encoding to check
            
        Returns:
            Tuple of (is_match, min_distance)
        """
        if not self.known_encodings:
            return False, 1.0
        
        # Compare against all known encodings
        distances = face_recognition.face_distance(self.known_encodings, face_encoding)
        min_distance = float(np.min(distances))
        
        # Match if any encoding is within tolerance
        is_match = min_distance <= self.tolerance
        
        return is_match, min_distance
    
    def process_frame(self, frame: np.ndarray, check_liveness: bool = False) -> Dict[str, Any]:
        """Process a frame for face recognition.
        
        Args:
            frame: BGR image from OpenCV
            check_liveness: Whether to perform liveness check
            
        Returns:
            Dict with 'owner_detected', 'unknown_detected', 'face_locations', 'distances', 'liveness_passed'
        """
        # Check lockout
        if self.is_locked_out():
            return {
                'owner_detected': False,
                'unknown_detected': False,
                'face_locations': [],
                'distances': [],
                'liveness_passed': False,
                'locked_out': True,
                'lockout_remaining': int(self.lockout_until - time.time())
            }
        
        # Detect faces
        face_locations, face_encodings = self.detect_faces(frame)
        
        result = {
            'owner_detected': False,
            'unknown_detected': False,
            'face_locations': face_locations,
            'distances': [],
            'liveness_passed': True,  # Default to True if not checking
            'locked_out': False
        }
        
        if not face_encodings:
            return result
        
        # Check each detected face
        for face_encoding in face_encodings:
            is_match, distance = self.recognize_face(face_encoding)
            result['distances'].append(distance)
            
            if is_match:
                result['owner_detected'] = True
            else:
                result['unknown_detected'] = True
        
        # Perform liveness check if requested and owner detected
        if check_liveness and result['owner_detected']:
            result['liveness_passed'] = self.check_liveness(frame, face_locations[0])
        
        return result
    
    def check_liveness(self, frame: np.ndarray, face_location: Tuple[int, int, int, int]) -> bool:
        """Perform basic liveness check using eye aspect ratio (blink detection).
        
        Args:
            frame: BGR image
            face_location: Face location tuple
            
        Returns:
            True if liveness check passed
        """
        try:
            # Convert to RGB
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Get facial landmarks
            face_landmarks_list = face_recognition.face_landmarks(rgb_frame, [face_location])
            
            if not face_landmarks_list:
                return False
            
            landmarks = face_landmarks_list[0]
            
            # Check if eyes are present
            if 'left_eye' not in landmarks or 'right_eye' not in landmarks:
                return False
            
            # Calculate eye aspect ratio
            left_ear = self._eye_aspect_ratio(landmarks['left_eye'])
            right_ear = self._eye_aspect_ratio(landmarks['right_eye'])
            avg_ear = (left_ear + right_ear) / 2.0
            
            # EAR threshold - eyes should be reasonably open
            # (A simple check; real blink detection requires temporal analysis)
            return avg_ear > 0.15
            
        except Exception as e:
            print(f"Liveness check error: {e}")
            return False
    
    def _eye_aspect_ratio(self, eye_points: List[Tuple[int, int]]) -> float:
        """Calculate eye aspect ratio for liveness detection.
        
        Args:
            eye_points: List of eye landmark points
            
        Returns:
            Eye aspect ratio (lower = more closed)
        """
        # Convert to numpy array
        eye = np.array(eye_points)
        
        # Compute distances
        A = dist.euclidean(eye[1], eye[5])
        B = dist.euclidean(eye[2], eye[4])
        C = dist.euclidean(eye[0], eye[3])
        
        # Eye aspect ratio
        ear = (A + B) / (2.0 * C)
        return ear
    
    def record_failed_attempt(self):
        """Record a failed recognition attempt and potentially trigger lockout."""
        self.failed_attempts += 1
        
        if self.failed_attempts >= self.max_failed_attempts:
            # Escalating lockout: 30s, 60s, 120s, 240s, etc.
            lockout_level = self.failed_attempts - self.max_failed_attempts + 1
            lockout_duration = min(30 * (2 ** (lockout_level - 1)), 600)  # Max 10 minutes
            self.lockout_until = time.time() + lockout_duration
            print(f"Lockout triggered for {lockout_duration} seconds")
    
    def reset_failed_attempts(self):
        """Reset failed attempt counter after successful authentication."""
        self.failed_attempts = 0
        self.lockout_until = 0
    
    def is_locked_out(self) -> bool:
        """Check if recognizer is currently in lockout state.
        
        Returns:
            True if locked out
        """
        return time.time() < self.lockout_until
    
    def get_lockout_remaining(self) -> int:
        """Get remaining lockout time in seconds.
        
        Returns:
            Seconds remaining, 0 if not locked out
        """
        if self.is_locked_out():
            return int(self.lockout_until - time.time())
        return 0


class LivenessChallenge:
    """Advanced liveness check with random challenges."""
    
    CHALLENGE_BLINK = "blink"
    CHALLENGE_TURN_LEFT = "turn_left"
    CHALLENGE_TURN_RIGHT = "turn_right"
    CHALLENGE_NOD = "nod"
    
    def __init__(self):
        """Initialize liveness challenge."""
        self.current_challenge: Optional[str] = None
        self.challenge_frames: List[Dict[str, Any]] = []
        self.max_frames = 30  # 1 second at 30fps
    
    def start_random_challenge(self) -> str:
        """Start a random liveness challenge.
        
        Returns:
            Challenge type
        """
        import random
        challenges = [self.CHALLENGE_BLINK, self.CHALLENGE_TURN_LEFT, self.CHALLENGE_TURN_RIGHT]
        self.current_challenge = random.choice(challenges)
        self.challenge_frames = []
        return self.current_challenge
    
    def add_frame(self, frame: np.ndarray, face_location: Tuple[int, int, int, int]):
        """Add a frame for challenge analysis.
        
        Args:
            frame: BGR image
            face_location: Face location tuple
        """
        if len(self.challenge_frames) >= self.max_frames:
            return
        
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            landmarks = face_recognition.face_landmarks(rgb_frame, [face_location])
            
            if landmarks:
                frame_data = {
                    'landmarks': landmarks[0],
                    'timestamp': time.time()
                }
                self.challenge_frames.append(frame_data)
        except Exception as e:
            print(f"Challenge frame error: {e}")
    
    def evaluate_challenge(self) -> bool:
        """Evaluate if the challenge was completed successfully.
        
        Returns:
            True if challenge passed
        """
        if not self.challenge_frames or len(self.challenge_frames) < 10:
            return False
        
        try:
            if self.current_challenge == self.CHALLENGE_BLINK:
                return self._evaluate_blink()
            elif self.current_challenge == self.CHALLENGE_TURN_LEFT:
                return self._evaluate_turn('left')
            elif self.current_challenge == self.CHALLENGE_TURN_RIGHT:
                return self._evaluate_turn('right')
        except Exception as e:
            print(f"Challenge evaluation error: {e}")
        
        return False
    
    def _evaluate_blink(self) -> bool:
        """Evaluate blink challenge."""
        ear_values = []
        
        for frame_data in self.challenge_frames:
            landmarks = frame_data['landmarks']
            if 'left_eye' in landmarks and 'right_eye' in landmarks:
                left_ear = self._eye_aspect_ratio(landmarks['left_eye'])
                right_ear = self._eye_aspect_ratio(landmarks['right_eye'])
                ear_values.append((left_ear + right_ear) / 2.0)
        
        if len(ear_values) < 10:
            return False
        
        # Detect a blink: EAR should drop below threshold then rise above it
        min_ear = min(ear_values)
        max_ear = max(ear_values)
        
        # Blink detected if we see both eyes closed (low EAR) and open (high EAR)
        return min_ear < 0.2 and max_ear > 0.25
    
    def _evaluate_turn(self, direction: str) -> bool:
        """Evaluate head turn challenge."""
        nose_positions = []
        
        for frame_data in self.challenge_frames:
            landmarks = frame_data['landmarks']
            if 'nose_tip' in landmarks:
                # Get horizontal position of nose tip
                nose_x = landmarks['nose_tip'][2][0]  # Middle point of nose tip
                nose_positions.append(nose_x)
        
        if len(nose_positions) < 10:
            return False
        
        # Calculate horizontal movement
        start_avg = np.mean(nose_positions[:5])
        end_avg = np.mean(nose_positions[-5:])
        movement = end_avg - start_avg
        
        # Check if movement is in the correct direction and significant
        threshold = 20  # pixels
        if direction == 'left':
            return movement < -threshold
        else:  # right
            return movement > threshold
    
    def _eye_aspect_ratio(self, eye_points: List[Tuple[int, int]]) -> float:
        """Calculate eye aspect ratio."""
        eye = np.array(eye_points)
        A = dist.euclidean(eye[1], eye[5])
        B = dist.euclidean(eye[2], eye[4])
        C = dist.euclidean(eye[0], eye[3])
        ear = (A + B) / (2.0 * C)
        return ear
    
    def reset(self):
        """Reset challenge state."""
        self.current_challenge = None
        self.challenge_frames = []


if __name__ == '__main__':
    # Test recognizer
    print("Testing FaceRecognizer...")
    
    recognizer = FaceRecognizer(tolerance=0.5)
    
    # Test failed attempts and lockout
    print("\n1. Testing failed attempts and lockout...")
    for i in range(7):
        recognizer.record_failed_attempt()
        print(f"   Attempt {i+1}: Locked out = {recognizer.is_locked_out()}, "
              f"Remaining = {recognizer.get_lockout_remaining()}s")
    
    recognizer.reset_failed_attempts()
    print(f"   After reset: Locked out = {recognizer.is_locked_out()}")
    
    print("\nRecognizer tests complete!")
    print("Note: Full face recognition tests require a camera and enrolled face.")
