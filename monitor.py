"""
Background monitoring module for FaceLock.
Monitors camera for owner's face and triggers auto-lock when owner leaves.
"""

import time
import threading
import cv2
from typing import Callable, Optional
from recognizer import FaceRecognizer
from storage import SecureStorage


class FaceLockMonitor:
    """Background thread that monitors for the owner's face and triggers auto-lock."""
    
    def __init__(self, 
                 recognizer: FaceRecognizer,
                 camera_index: int = 0,
                 timeout: int = 10,
                 on_lock_triggered: Optional[Callable] = None):
        """Initialize face lock monitor.
        
        Args:
            recognizer: FaceRecognizer instance with known encodings loaded
            camera_index: Camera device index
            timeout: Seconds without owner face before triggering lock
            on_lock_triggered: Callback function when lock is triggered
        """
        self.recognizer = recognizer
        self.camera_index = camera_index
        self.timeout = timeout
        self.on_lock_triggered = on_lock_triggered
        
        self._running = False
        self._enabled = False
        self._thread: Optional[threading.Thread] = None
        self._last_owner_seen = time.time()
        self._check_interval = 2  # Check every 2 seconds
        self._frame_skip = 2  # Process every Nth frame for efficiency
    
    def start(self):
        """Start the monitoring thread."""
        if self._running:
            return
        
        self._running = True
        self._enabled = True
        self._last_owner_seen = time.time()
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        print("FaceLock monitor started")
    
    def stop(self):
        """Stop the monitoring thread."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None
        print("FaceLock monitor stopped")
    
    def enable(self):
        """Enable monitoring (but thread must be started)."""
        self._enabled = True
        self._last_owner_seen = time.time()
        print("FaceLock monitor enabled")
    
    def disable(self):
        """Temporarily disable monitoring without stopping thread."""
        self._enabled = False
        print("FaceLock monitor disabled")
    
    def is_enabled(self) -> bool:
        """Check if monitoring is enabled.
        
        Returns:
            True if enabled
        """
        return self._enabled
    
    def reset_timer(self):
        """Reset the auto-lock timer (call when owner is confirmed present)."""
        self._last_owner_seen = time.time()
    
    def _monitor_loop(self):
        """Main monitoring loop (runs in background thread)."""
        cap = None
        frame_count = 0
        
        try:
            cap = cv2.VideoCapture(self.camera_index)
            if not cap.isOpened():
                print(f"Error: Could not open camera {self.camera_index} for monitoring")
                return
            
            # Set low resolution for efficiency
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)
            
            while self._running:
                if not self._enabled:
                    # Monitoring disabled, just wait
                    time.sleep(1)
                    self._last_owner_seen = time.time()
                    continue
                
                # Read frame
                ret, frame = cap.read()
                frame_count += 1
                
                if not ret:
                    time.sleep(0.1)
                    continue
                
                # Process only every Nth frame
                if frame_count % self._frame_skip != 0:
                    continue
                
                # Process frame
                try:
                    result = self.recognizer.process_frame(frame, check_liveness=False)
                    
                    if result['owner_detected']:
                        # Owner is present, reset timer
                        self._last_owner_seen = time.time()
                    
                    elif result['unknown_detected']:
                        # Unknown person detected - trigger immediate lock
                        print("Unknown face detected - triggering lock")
                        self._trigger_lock()
                    
                    else:
                        # No face or owner not detected - check timeout
                        elapsed = time.time() - self._last_owner_seen
                        if elapsed >= self.timeout:
                            print(f"Owner absent for {self.timeout}s - triggering lock")
                            self._trigger_lock()
                
                except Exception as e:
                    print(f"Monitor processing error: {e}")
                
                # Sleep to maintain check interval
                time.sleep(self._check_interval)
        
        except Exception as e:
            print(f"Monitor loop error: {e}")
        
        finally:
            if cap:
                cap.release()
    
    def _trigger_lock(self):
        """Trigger the lock screen."""
        # Temporarily disable monitoring to prevent repeated triggers
        self._enabled = False
        
        # Call the callback
        if self.on_lock_triggered:
            try:
                self.on_lock_triggered()
            except Exception as e:
                print(f"Lock callback error: {e}")
        
        # Reset timer
        self._last_owner_seen = time.time()


def test_monitor():
    """Test the monitor functionality."""
    from storage import SecureStorage
    
    print("=== FaceLock Monitor Test ===\n")
    
    # Initialize
    storage = SecureStorage()
    recognizer = FaceRecognizer()
    
    # Load encodings
    encodings = storage.load_encodings()
    if not encodings:
        print("Error: No enrollment found. Run enroll.py first.")
        return
    
    recognizer.set_known_encodings(encodings)
    print(f"Loaded {len(encodings)} face encodings")
    
    # Load settings
    settings = storage.load_settings()
    recognizer.tolerance = settings['tolerance']
    
    def lock_callback():
        print("\n!!! LOCK TRIGGERED !!!\n")
    
    # Create monitor with short timeout for testing
    monitor = FaceLockMonitor(
        recognizer=recognizer,
        camera_index=settings['camera_index'],
        timeout=5,  # 5 seconds for testing
        on_lock_triggered=lock_callback
    )
    
    print("Starting monitor (5 second timeout)...")
    print("Look away from the camera or leave to trigger auto-lock")
    print("Press Ctrl+C to stop\n")
    
    monitor.start()
    
    try:
        # Keep main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping monitor...")
        monitor.stop()
        print("Monitor test complete")


if __name__ == '__main__':
    test_monitor()
