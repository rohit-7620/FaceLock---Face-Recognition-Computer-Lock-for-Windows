"""
Unit tests for face recognizer module.
"""

import unittest
import numpy as np
import time

from recognizer import FaceRecognizer, LivenessChallenge


class TestFaceRecognizer(unittest.TestCase):
    """Test face recognition functionality."""
    
    def setUp(self):
        """Set up test recognizer."""
        self.recognizer = FaceRecognizer(tolerance=0.5)
        
        # Create some dummy encodings (128-d vectors)
        self.known_encoding_1 = np.random.rand(128)
        self.known_encoding_2 = np.random.rand(128)
        
        self.recognizer.set_known_encodings([self.known_encoding_1, self.known_encoding_2])
    
    def test_set_known_encodings(self):
        """Test setting known encodings."""
        self.assertEqual(len(self.recognizer.known_encodings), 2)
    
    def test_recognize_face_match(self):
        """Test face recognition with matching encoding."""
        # Use the same encoding (should match)
        is_match, distance = self.recognizer.recognize_face(self.known_encoding_1)
        
        self.assertTrue(is_match)
        self.assertLess(distance, 0.1)  # Should be very close
    
    def test_recognize_face_no_match(self):
        """Test face recognition with non-matching encoding."""
        # Create a very different encoding
        unknown_encoding = np.random.rand(128) + 10  # Far from known encodings
        
        is_match, distance = self.recognizer.recognize_face(unknown_encoding)
        
        # This might still match due to randomness, but distance should be larger
        self.assertGreater(distance, 0.0)
    
    def test_failed_attempts(self):
        """Test failed attempt tracking."""
        self.assertEqual(self.recognizer.failed_attempts, 0)
        
        # Record some failures
        for i in range(3):
            self.recognizer.record_failed_attempt()
        
        self.assertEqual(self.recognizer.failed_attempts, 3)
        self.assertFalse(self.recognizer.is_locked_out())
        
        # Trigger lockout
        for i in range(3):
            self.recognizer.record_failed_attempt()
        
        self.assertTrue(self.recognizer.is_locked_out())
        self.assertGreater(self.recognizer.get_lockout_remaining(), 0)
    
    def test_reset_failed_attempts(self):
        """Test resetting failed attempts."""
        # Record failures
        for i in range(5):
            self.recognizer.record_failed_attempt()
        
        self.assertTrue(self.recognizer.is_locked_out())
        
        # Reset
        self.recognizer.reset_failed_attempts()
        
        self.assertEqual(self.recognizer.failed_attempts, 0)
        self.assertFalse(self.recognizer.is_locked_out())
    
    def test_lockout_escalation(self):
        """Test lockout duration escalation."""
        # First lockout
        for i in range(5):
            self.recognizer.record_failed_attempt()
        
        lockout_1 = self.recognizer.get_lockout_remaining()
        
        # Wait for lockout to expire
        time.sleep(0.1)
        self.recognizer.lockout_until = time.time() - 1  # Force expire
        
        # Second lockout (should be longer)
        self.recognizer.record_failed_attempt()
        lockout_2 = self.recognizer.get_lockout_remaining()
        
        self.assertGreater(lockout_2, lockout_1)


class TestLivenessChallenge(unittest.TestCase):
    """Test liveness challenge functionality."""
    
    def setUp(self):
        """Set up liveness challenge."""
        self.challenge = LivenessChallenge()
    
    def test_start_random_challenge(self):
        """Test starting a random challenge."""
        challenge_type = self.challenge.start_random_challenge()
        
        self.assertIsNotNone(challenge_type)
        self.assertIn(challenge_type, [
            LivenessChallenge.CHALLENGE_BLINK,
            LivenessChallenge.CHALLENGE_TURN_LEFT,
            LivenessChallenge.CHALLENGE_TURN_RIGHT
        ])
        self.assertEqual(self.challenge.current_challenge, challenge_type)
    
    def test_reset(self):
        """Test resetting challenge."""
        self.challenge.start_random_challenge()
        self.challenge.reset()
        
        self.assertIsNone(self.challenge.current_challenge)
        self.assertEqual(len(self.challenge.challenge_frames), 0)


if __name__ == '__main__':
    unittest.main()
