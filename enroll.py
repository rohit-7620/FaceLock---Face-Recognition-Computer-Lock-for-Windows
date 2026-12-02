"""
Enrollment module for FaceLock.
Captures face samples and sets up fallback PIN.
"""

import sys
import time
import cv2
import numpy as np
from typing import List, Optional, Tuple
import tkinter as tk
from tkinter import messagebox, simpledialog

from storage import SecureStorage
from recognizer import FaceRecognizer


class EnrollmentCapture:
    """Handles face capture during enrollment."""
    
    # Capture prompts for different angles
    PROMPTS = [
        "Look straight at the camera",
        "Turn slightly to the left",
        "Turn slightly to the right",
        "Look up slightly",
        "Look down slightly",
        "Look straight again",
        "Tilt head to the left",
        "Tilt head to the right",
        "Look straight (almost done)",
        "Final capture - look straight"
    ]
    
    def __init__(self, camera_index: int = 0, num_samples: int = 10):
        """Initialize enrollment capture.
        
        Args:
            camera_index: Camera device index
            num_samples: Number of samples to capture
        """
        self.camera_index = camera_index
        self.num_samples = min(num_samples, len(self.PROMPTS))
        self.captured_encodings: List[np.ndarray] = []
        self.recognizer = FaceRecognizer()
    
    def capture_samples(self) -> List[np.ndarray]:
        """Capture face samples with on-screen prompts.
        
        Returns:
            List of face encodings, empty list if failed
        """
        cap = cv2.VideoCapture(self.camera_index)
        
        if not cap.isOpened():
            print(f"Error: Could not open camera {self.camera_index}")
            return []
        
        # Set resolution
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        current_sample = 0
        countdown = 0
        countdown_started = False
        last_capture_time = 0
        
        print("\n=== FaceLock Enrollment ===")
        print("Position your face in the frame and follow the on-screen instructions.")
        print("Press ESC to cancel.\n")
        
        while current_sample < self.num_samples:
            ret, frame = cap.read()
            if not ret:
                print("Error: Failed to read frame")
                break
            
            # Create a copy for display
            display_frame = frame.copy()
            height, width = display_frame.shape[:2]
            
            # Detect face
            face_locations, face_encodings = self.recognizer.detect_faces(frame, scale=0.5)
            
            # Draw face rectangles
            for (top, right, bottom, left) in face_locations:
                cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)
            
            # Status text
            prompt = self.PROMPTS[current_sample]
            status_text = f"Sample {current_sample + 1}/{self.num_samples}: {prompt}"
            
            # Draw semi-transparent overlay for text
            overlay = display_frame.copy()
            cv2.rectangle(overlay, (0, 0), (width, 100), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.6, display_frame, 0.4, 0, display_frame)
            
            # Draw status text
            cv2.putText(display_frame, status_text, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Check if face is detected
            if len(face_locations) == 1 and len(face_encodings) == 1:
                # One face detected - good
                cv2.putText(display_frame, "Face detected - Hold steady", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                
                # Start countdown
                if not countdown_started:
                    countdown_started = True
                    countdown = 3
                    last_capture_time = time.time()
                
                # Update countdown
                if countdown_started:
                    if time.time() - last_capture_time >= 1.0:
                        countdown -= 1
                        last_capture_time = time.time()
                        
                        if countdown == 0:
                            # Capture this sample
                            self.captured_encodings.append(face_encodings[0])
                            current_sample += 1
                            countdown_started = False
                            print(f"✓ Captured sample {current_sample}/{self.num_samples}")
                            
                            # Brief pause
                            time.sleep(0.5)
                    
                    # Draw countdown
                    if countdown > 0:
                        cv2.putText(display_frame, str(countdown), (width // 2 - 50, height // 2),
                                   cv2.FONT_HERSHEY_SIMPLEX, 3, (0, 255, 255), 5)
            
            elif len(face_locations) == 0:
                cv2.putText(display_frame, "No face detected", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                countdown_started = False
            
            else:
                cv2.putText(display_frame, "Multiple faces detected - only one person allowed", (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                countdown_started = False
            
            # Show help text
            cv2.putText(display_frame, "Press ESC to cancel", (10, height - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
            
            # Display
            cv2.imshow('FaceLock Enrollment', display_frame)
            
            # Check for ESC key
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                print("\nEnrollment cancelled by user")
                cap.release()
                cv2.destroyAllWindows()
                return []
        
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"\n✓ Successfully captured {len(self.captured_encodings)} face samples")
        return self.captured_encodings


def enroll_user(camera_index: int = 0, num_samples: int = 10) -> bool:
    """Complete enrollment process: capture face samples and set PIN.
    
    Args:
        camera_index: Camera device index
        num_samples: Number of face samples to capture
        
    Returns:
        True if enrollment successful
    """
    storage = SecureStorage()
    
    # Check if already enrolled
    if storage.is_enrolled():
        response = messagebox.askyesno(
            "Already Enrolled",
            "You are already enrolled. Do you want to re-enroll?\n\n"
            "This will delete your current enrollment and require a new PIN."
        )
        if not response:
            return False
        
        # Verify before wiping
        root = tk.Tk()
        root.withdraw()
        pin = simpledialog.askstring("Verify PIN", "Enter your current PIN to continue:", show='*')
        root.destroy()
        
        if not pin:
            return False
        
        pin_hash = storage.load_pin_hash()
        if not pin_hash or not storage.verify_pin(pin, pin_hash):
            messagebox.showerror("Error", "Incorrect PIN. Re-enrollment cancelled.")
            return False
        
        # Wipe existing data
        storage.wipe_all_data()
        print("Previous enrollment data wiped")
    
    # Show consent message
    root = tk.Tk()
    root.withdraw()
    
    consent = messagebox.askyesno(
        "FaceLock Privacy & Consent",
        "FaceLock Privacy Notice:\n\n"
        "• Your face data is processed and stored locally on your computer\n"
        "• Face images are converted to mathematical encodings and NOT stored as photos\n"
        "• All data is encrypted using Windows security features\n"
        "• No data is sent to any external servers or third parties\n"
        "• Failed unlock attempts may be logged with photos for security\n"
        "• You can delete all data at any time through Settings\n\n"
        "Do you consent to enroll in FaceLock?"
    )
    
    if not consent:
        root.destroy()
        print("Enrollment cancelled - consent not given")
        return False
    
    root.destroy()
    
    # Capture face samples
    print("\n=== Step 1: Face Capture ===")
    capture = EnrollmentCapture(camera_index, num_samples)
    encodings = capture.capture_samples()
    
    if not encodings:
        messagebox.showerror("Enrollment Failed", "Failed to capture face samples.")
        return False
    
    # Set PIN
    print("\n=== Step 2: Set Fallback PIN ===")
    pin = None
    pin_confirm = None
    
    while True:
        root = tk.Tk()
        root.withdraw()
        
        pin = simpledialog.askstring(
            "Set PIN",
            "Set a fallback PIN (6-12 digits):\n\n"
            "This PIN will be required if face recognition fails\n"
            "or after multiple failed attempts.",
            show='*'
        )
        
        if not pin:
            root.destroy()
            messagebox.showwarning("Cancelled", "Enrollment cancelled. PIN is required.")
            return False
        
        # Validate PIN
        if not pin.isdigit():
            messagebox.showerror("Invalid PIN", "PIN must contain only digits")
            root.destroy()
            continue
        
        if len(pin) < 6 or len(pin) > 12:
            messagebox.showerror("Invalid PIN", "PIN must be 6-12 digits long")
            root.destroy()
            continue
        
        # Confirm PIN
        pin_confirm = simpledialog.askstring("Confirm PIN", "Re-enter your PIN:", show='*')
        root.destroy()
        
        if pin != pin_confirm:
            messagebox.showerror("PIN Mismatch", "PINs do not match. Please try again.")
            continue
        
        break
    
    # Save enrollment data
    print("\n=== Step 3: Saving Enrollment Data ===")
    
    if not storage.save_encodings(encodings):
        messagebox.showerror("Error", "Failed to save face encodings")
        return False
    
    if not storage.save_pin(pin):
        messagebox.showerror("Error", "Failed to save PIN")
        return False
    
    print("✓ Face encodings saved")
    print("✓ PIN saved")
    
    messagebox.showinfo(
        "Enrollment Complete",
        f"Enrollment successful!\n\n"
        f"• {len(encodings)} face samples captured\n"
        f"• PIN configured\n"
        f"• Data encrypted and stored securely\n\n"
        f"FaceLock is now ready to protect your computer."
    )
    
    return True


def main():
    """Main enrollment entry point."""
    # Initialize tkinter
    root = tk.Tk()
    root.withdraw()
    
    # Get camera index
    camera_index = 0
    if len(sys.argv) > 1:
        try:
            camera_index = int(sys.argv[1])
        except ValueError:
            print(f"Invalid camera index: {sys.argv[1]}, using default (0)")
    
    # Run enrollment
    success = enroll_user(camera_index=camera_index, num_samples=10)
    
    if success:
        print("\n✓ Enrollment completed successfully!")
        sys.exit(0)
    else:
        print("\n✗ Enrollment failed or was cancelled")
        sys.exit(1)


if __name__ == '__main__':
    main()
