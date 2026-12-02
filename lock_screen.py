"""
Lock screen window for FaceLock.
Full-screen, always-on-top window with camera preview and unlock functionality.
"""

import sys
import time
import cv2
import threading
import tkinter as tk
from tkinter import simpledialog, messagebox
from typing import Optional, Callable
import numpy as np
from PIL import Image, ImageTk
from datetime import datetime

try:
    import ctypes
    CTYPES_AVAILABLE = True
except ImportError:
    CTYPES_AVAILABLE = False
    print("Warning: ctypes not available, some features disabled")

from recognizer import FaceRecognizer, LivenessChallenge
from storage import SecureStorage


class LockScreen:
    """Full-screen lock window with face recognition."""
    
    def __init__(self, 
                 recognizer: FaceRecognizer,
                 storage: SecureStorage,
                 camera_index: int = 0,
                 on_unlock: Optional[Callable] = None,
                 lock_workstation: bool = False):
        """Initialize lock screen.
        
        Args:
            recognizer: FaceRecognizer instance with known encodings
            storage: SecureStorage instance
            camera_index: Camera device index
            on_unlock: Callback when successfully unlocked
            lock_workstation: Whether to also lock Windows workstation
        """
        self.recognizer = recognizer
        self.storage = storage
        self.camera_index = camera_index
        self.on_unlock = on_unlock
        self.lock_workstation_enabled = lock_workstation
        
        self.root: Optional[tk.Tk] = None
        self.video_label: Optional[tk.Label] = None
        self.status_label: Optional[tk.Label] = None
        self.info_label: Optional[tk.Label] = None
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.running = False
        self.unlocked = False
        
        # Liveness challenge
        self.liveness_enabled = storage.load_settings().get('liveness_check_enabled', True)
        self.liveness_challenge = LivenessChallenge()
        self.liveness_active = False
        
        # Intruder detection
        self.failed_face_attempts = 0
        self.last_intruder_photo_time = 0
        self.intruder_photo_cooldown = 10  # seconds
        
        # Frame processing
        self.frame_count = 0
        self.process_every_n_frames = 2
    
    def show(self):
        """Show the lock screen."""
        # Lock Windows workstation if enabled
        if self.lock_workstation_enabled and CTYPES_AVAILABLE:
            try:
                ctypes.windll.user32.LockWorkStation()
                print("Windows workstation locked")
            except Exception as e:
                print(f"Failed to lock workstation: {e}")
        
        # Create UI
        self.root = tk.Tk()
        self.root.title("FaceLock - Locked")
        
        # Make full-screen on all monitors
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-topmost', True)
        
        # Black background
        self.root.configure(bg='black')
        
        # Disable Alt+F4 and close button
        self.root.protocol("WM_DELETE_WINDOW", self._on_close_attempt)
        self.root.bind('<Alt-F4>', lambda e: 'break')
        
        # Create UI elements
        self._create_widgets()
        
        # Start camera
        self.running = True
        self.unlocked = False
        
        # Start video processing in separate thread
        self.video_thread = threading.Thread(target=self._process_video, daemon=True)
        self.video_thread.start()
        
        # Start UI update loop
        self._update_frame()
        
        # Start main loop
        self.root.mainloop()
    
    def _create_widgets(self):
        """Create UI widgets."""
        # Main container
        container = tk.Frame(self.root, bg='black')
        container.place(relx=0.5, rely=0.5, anchor='center')
        
        # Title
        title_label = tk.Label(
            container,
            text="🔒 FaceLock",
            font=('Arial', 48, 'bold'),
            fg='white',
            bg='black'
        )
        title_label.pack(pady=20)
        
        # Video feed
        self.video_label = tk.Label(container, bg='black')
        self.video_label.pack(pady=10)
        
        # Status text
        self.status_label = tk.Label(
            container,
            text="Scanning for owner...",
            font=('Arial', 18),
            fg='cyan',
            bg='black'
        )
        self.status_label.pack(pady=10)
        
        # Info text
        self.info_label = tk.Label(
            container,
            text="Look at the camera to unlock",
            font=('Arial', 12),
            fg='gray',
            bg='black'
        )
        self.info_label.pack(pady=5)
        
        # Buttons frame
        button_frame = tk.Frame(container, bg='black')
        button_frame.pack(pady=20)
        
        # PIN unlock button
        pin_btn = tk.Button(
            button_frame,
            text="Enter PIN",
            font=('Arial', 12),
            command=self._unlock_with_pin,
            bg='#333333',
            fg='white',
            padx=20,
            pady=10
        )
        pin_btn.pack()
        
        # Timestamp
        time_label = tk.Label(
            self.root,
            text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            font=('Arial', 10),
            fg='gray',
            bg='black'
        )
        time_label.place(relx=0.5, rely=0.95, anchor='center')
    
    def _process_video(self):
        """Process video in background thread."""
        self.cap = cv2.VideoCapture(self.camera_index)
        
        if not self.cap.isOpened():
            print(f"Error: Could not open camera {self.camera_index}")
            self._update_status("Camera error", "red")
            return
        
        # Set resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        while self.running and not self.unlocked:
            ret, frame = self.cap.read()
            self.frame_count += 1
            
            if not ret:
                continue
            
            # Store frame for display
            self.current_frame = frame.copy()
            
            # Process every Nth frame for efficiency
            if self.frame_count % self.process_every_n_frames != 0:
                continue
            
            # Process frame
            try:
                self._process_frame_for_unlock(frame)
            except Exception as e:
                print(f"Frame processing error: {e}")
        
        if self.cap:
            self.cap.release()
    
    def _process_frame_for_unlock(self, frame: np.ndarray):
        """Process a frame for face recognition and unlock."""
        # Run face recognition
        result = self.recognizer.process_frame(frame, check_liveness=False)
        
        # Check if locked out
        if result.get('locked_out', False):
            remaining = result.get('lockout_remaining', 0)
            self._update_status(f"Locked out - wait {remaining}s", "red")
            self._update_info("Too many failed attempts. Try PIN unlock.")
            return
        
        # Check for owner
        if result['owner_detected'] and len(result['face_locations']) > 0:
            face_location = result['face_locations'][0]
            
            # Perform liveness check if enabled
            if self.liveness_enabled:
                if not self.liveness_active:
                    # Start liveness challenge
                    challenge = self.liveness_challenge.start_random_challenge()
                    self.liveness_active = True
                    
                    challenge_text = {
                        LivenessChallenge.CHALLENGE_BLINK: "Blink your eyes",
                        LivenessChallenge.CHALLENGE_TURN_LEFT: "Turn your head left",
                        LivenessChallenge.CHALLENGE_TURN_RIGHT: "Turn your head right"
                    }
                    
                    self._update_status("Owner detected - Liveness check", "yellow")
                    self._update_info(f"Please: {challenge_text.get(challenge, 'Follow instructions')}")
                
                # Add frame to challenge
                self.liveness_challenge.add_frame(frame, face_location)
                
                # Check if challenge complete
                if len(self.liveness_challenge.challenge_frames) >= 10:
                    if self.liveness_challenge.evaluate_challenge():
                        # Liveness passed - unlock
                        self._unlock_success()
                    else:
                        # Liveness failed
                        self._update_status("Liveness check failed", "red")
                        self._update_info("Please try again")
                        self.liveness_challenge.reset()
                        self.liveness_active = False
                        self.recognizer.record_failed_attempt()
                        self.failed_face_attempts += 1
            else:
                # No liveness check - unlock immediately
                self._unlock_success()
        
        elif result['unknown_detected']:
            # Unknown face detected
            self._update_status("Unknown face detected", "red")
            self._update_info("Access denied")
            self.recognizer.record_failed_attempt()
            self.failed_face_attempts += 1
            
            # Save intruder photo
            if self.failed_face_attempts >= 3:
                self._save_intruder_photo(frame)
        
        else:
            # No face detected
            if not self.liveness_active:
                self._update_status("Scanning for owner...", "cyan")
                self._update_info("Look at the camera to unlock")
    
    def _update_frame(self):
        """Update the displayed video frame."""
        if not self.running or self.unlocked:
            return
        
        if hasattr(self, 'current_frame') and self.current_frame is not None:
            # Convert frame for display
            frame = cv2.cvtColor(self.current_frame, cv2.COLOR_BGR2RGB)
            frame = cv2.resize(frame, (640, 480))
            
            # Draw face rectangles if detected
            try:
                face_locations, _ = self.recognizer.detect_faces(self.current_frame, scale=0.5)
                for (top, right, bottom, left) in face_locations:
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
            except Exception:
                pass
            
            # Convert to PhotoImage
            image = Image.fromarray(frame)
            photo = ImageTk.PhotoImage(image=image)
            
            # Update label
            if self.video_label:
                self.video_label.configure(image=photo)
                self.video_label.image = photo  # Keep reference
        
        # Schedule next update
        if self.root and not self.unlocked:
            self.root.after(30, self._update_frame)
    
    def _update_status(self, text: str, color: str = "cyan"):
        """Update status label."""
        if self.status_label:
            self.status_label.configure(text=text, fg=color)
    
    def _update_info(self, text: str):
        """Update info label."""
        if self.info_label:
            self.info_label.configure(text=text)
    
    def _unlock_with_pin(self):
        """Unlock using PIN."""
        pin = simpledialog.askstring("PIN Unlock", "Enter your PIN:", show='*', parent=self.root)
        
        if not pin:
            return
        
        pin_hash = self.storage.load_pin_hash()
        if pin_hash and self.storage.verify_pin(pin, pin_hash):
            self._unlock_success()
        else:
            messagebox.showerror("Invalid PIN", "Incorrect PIN", parent=self.root)
            self.recognizer.record_failed_attempt()
    
    def _unlock_success(self):
        """Handle successful unlock."""
        self.unlocked = True
        self.running = False
        
        # Reset failed attempts
        self.recognizer.reset_failed_attempts()
        
        # Show success message briefly
        self._update_status("✓ Unlocked", "green")
        
        # Close after short delay
        if self.root:
            self.root.after(500, self._close)
    
    def _save_intruder_photo(self, frame: np.ndarray):
        """Save intruder photo if cooldown has passed."""
        current_time = time.time()
        if current_time - self.last_intruder_photo_time < self.intruder_photo_cooldown:
            return
        
        if not self.storage.load_settings().get('intruder_photo_enabled', True):
            return
        
        try:
            # Encode frame as JPEG
            _, buffer = cv2.imencode('.jpg', frame)
            image_data = buffer.tobytes()
            
            # Save with metadata
            metadata = {
                'failed_attempts': self.failed_face_attempts,
                'timestamp': datetime.now().isoformat()
            }
            
            self.storage.save_intruder_photo(image_data, metadata)
            print("Intruder photo saved")
            
            self.last_intruder_photo_time = current_time
        except Exception as e:
            print(f"Failed to save intruder photo: {e}")
    
    def _on_close_attempt(self):
        """Handle window close attempts (should be blocked)."""
        pass  # Do nothing - window cannot be closed
    
    def _close(self):
        """Close the lock screen."""
        self.running = False
        
        if self.cap:
            self.cap.release()
        
        if self.root:
            self.root.destroy()
        
        # Call unlock callback
        if self.on_unlock and self.unlocked:
            self.on_unlock()


def test_lock_screen():
    """Test the lock screen."""
    from storage import SecureStorage
    
    print("=== FaceLock Lock Screen Test ===\n")
    
    storage = SecureStorage()
    recognizer = FaceRecognizer()
    
    # Load enrollment
    encodings = storage.load_encodings()
    if not encodings:
        print("Error: No enrollment found. Run enroll.py first.")
        return
    
    recognizer.set_known_encodings(encodings)
    settings = storage.load_settings()
    recognizer.tolerance = settings['tolerance']
    
    print("Showing lock screen...")
    print("Use face recognition or PIN to unlock\n")
    
    def on_unlock():
        print("✓ Unlocked successfully!")
    
    lock = LockScreen(
        recognizer=recognizer,
        storage=storage,
        camera_index=settings['camera_index'],
        on_unlock=on_unlock,
        lock_workstation=False  # Don't actually lock Windows for testing
    )
    
    lock.show()


if __name__ == '__main__':
    test_lock_screen()
