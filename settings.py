"""
Settings window for FaceLock.
Allows configuration of tolerance, timeout, camera, PIN, etc.
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from typing import Optional, TYPE_CHECKING

from storage import SecureStorage

if TYPE_CHECKING:
    from main import FaceLockApp


class SettingsWindow:
    """Settings configuration window."""
    
    def __init__(self, storage: SecureStorage, app: 'FaceLockApp'):
        """Initialize settings window.
        
        Args:
            storage: SecureStorage instance
            app: FaceLockApp instance for callbacks
        """
        self.storage = storage
        self.app = app
        self.root: Optional[tk.Tk] = None
        self.settings = storage.load_settings()
    
    def show(self):
        """Show the settings window."""
        self.root = tk.Tk()
        self.root.title("FaceLock Settings")
        self.root.geometry("500x600")
        self.root.resizable(False, False)
        
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame,
            text="FaceLock Settings",
            font=('Arial', 16, 'bold')
        )
        title_label.pack(pady=(0, 20))
        
        # Create settings sections
        self._create_recognition_settings(main_frame)
        self._create_monitoring_settings(main_frame)
        self._create_camera_settings(main_frame)
        self._create_security_settings(main_frame)
        self._create_startup_settings(main_frame)
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=(20, 0), fill=tk.X)
        
        ttk.Button(button_frame, text="Save", command=self._save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.root.destroy).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Wipe All Data", command=self._wipe_data).pack(side=tk.RIGHT, padx=5)
        
        self.root.mainloop()
    
    def _create_recognition_settings(self, parent):
        """Create face recognition settings section."""
        frame = ttk.LabelFrame(parent, text="Face Recognition", padding="10")
        frame.pack(fill=tk.X, pady=(0, 10))
        
        # Tolerance slider
        ttk.Label(frame, text="Recognition Tolerance:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.tolerance_var = tk.DoubleVar(value=self.settings['tolerance'])
        tolerance_slider = ttk.Scale(
            frame,
            from_=0.3,
            to=0.7,
            orient=tk.HORIZONTAL,
            variable=self.tolerance_var,
            command=self._update_tolerance_label
        )
        tolerance_slider.grid(row=0, column=1, sticky=tk.EW, padx=10, pady=5)
        
        self.tolerance_label = ttk.Label(frame, text=f"{self.settings['tolerance']:.2f}")
        self.tolerance_label.grid(row=0, column=2, sticky=tk.W, pady=5)
        
        ttk.Label(
            frame,
            text="Lower = stricter matching (more secure, may fail more)\nHigher = looser matching (more convenient, less secure)",
            font=('Arial', 8),
            foreground='gray'
        ).grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=(0, 5))
        
        # Liveness check
        self.liveness_var = tk.BooleanVar(value=self.settings['liveness_check_enabled'])
        ttk.Checkbutton(
            frame,
            text="Enable liveness check (anti-spoofing)",
            variable=self.liveness_var
        ).grid(row=2, column=0, columnspan=3, sticky=tk.W, pady=5)
        
        frame.columnconfigure(1, weight=1)
    
    def _create_monitoring_settings(self, parent):
        """Create monitoring settings section."""
        frame = ttk.LabelFrame(parent, text="Auto-Lock Monitoring", padding="10")
        frame.pack(fill=tk.X, pady=(0, 10))
        
        # Timeout
        ttk.Label(frame, text="Auto-lock timeout (seconds):").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.timeout_var = tk.IntVar(value=self.settings['auto_lock_timeout'])
        timeout_spinbox = ttk.Spinbox(
            frame,
            from_=5,
            to=300,
            textvariable=self.timeout_var,
            width=10
        )
        timeout_spinbox.grid(row=0, column=1, sticky=tk.W, padx=10, pady=5)
        
        ttk.Label(
            frame,
            text="Lock screen after this many seconds without detecting owner",
            font=('Arial', 8),
            foreground='gray'
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(0, 5))
    
    def _create_camera_settings(self, parent):
        """Create camera settings section."""
        frame = ttk.LabelFrame(parent, text="Camera", padding="10")
        frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(frame, text="Camera index:").grid(row=0, column=0, sticky=tk.W, pady=5)
        
        self.camera_var = tk.IntVar(value=self.settings['camera_index'])
        camera_spinbox = ttk.Spinbox(
            frame,
            from_=0,
            to=5,
            textvariable=self.camera_var,
            width=10
        )
        camera_spinbox.grid(row=0, column=1, sticky=tk.W, padx=10, pady=5)
        
        ttk.Label(
            frame,
            text="Usually 0 for built-in webcam, try 1+ for external cameras",
            font=('Arial', 8),
            foreground='gray'
        ).grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(0, 5))
    
    def _create_security_settings(self, parent):
        """Create security settings section."""
        frame = ttk.LabelFrame(parent, text="Security", padding="10")
        frame.pack(fill=tk.X, pady=(0, 10))
        
        # Lock workstation
        self.lock_workstation_var = tk.BooleanVar(value=self.settings['lock_workstation'])
        ttk.Checkbutton(
            frame,
            text="Also lock Windows workstation (requires unlock via Windows)",
            variable=self.lock_workstation_var
        ).grid(row=0, column=0, sticky=tk.W, pady=5)
        
        # Intruder photos
        self.intruder_photo_var = tk.BooleanVar(value=self.settings['intruder_photo_enabled'])
        ttk.Checkbutton(
            frame,
            text="Save intruder photos after failed attempts",
            variable=self.intruder_photo_var
        ).grid(row=1, column=0, sticky=tk.W, pady=5)
        
        # Change PIN button
        ttk.Button(frame, text="Change PIN", command=self._change_pin).grid(row=2, column=0, sticky=tk.W, pady=(10, 0))
    
    def _create_startup_settings(self, parent):
        """Create startup settings section."""
        frame = ttk.LabelFrame(parent, text="Startup", padding="10")
        frame.pack(fill=tk.X, pady=(0, 10))
        
        self.startup_var = tk.BooleanVar(value=self.settings['start_with_windows'])
        ttk.Checkbutton(
            frame,
            text="Start FaceLock automatically when Windows starts",
            variable=self.startup_var
        ).grid(row=0, column=0, sticky=tk.W, pady=5)
    
    def _update_tolerance_label(self, value):
        """Update tolerance label when slider moves."""
        self.tolerance_label.config(text=f"{float(value):.2f}")
    
    def _save_settings(self):
        """Save settings and apply changes."""
        # Build settings dict
        new_settings = {
            'tolerance': self.tolerance_var.get(),
            'auto_lock_timeout': self.timeout_var.get(),
            'camera_index': self.camera_var.get(),
            'liveness_check_enabled': self.liveness_var.get(),
            'start_with_windows': self.startup_var.get(),
            'lock_workstation': self.lock_workstation_var.get(),
            'intruder_photo_enabled': self.intruder_photo_var.get(),
            'failed_attempts_before_lockout': 5
        }
        
        # Save to storage
        if self.storage.save_settings(new_settings):
            messagebox.showinfo("Settings Saved", "Settings saved successfully.", parent=self.root)
            
            # Apply startup setting
            if new_settings['start_with_windows'] != self.settings['start_with_windows']:
                from main import setup_startup_registry
                setup_startup_registry(new_settings['start_with_windows'])
            
            # Notify app to reload
            self.app.reload_settings()
            
            self.root.destroy()
        else:
            messagebox.showerror("Error", "Failed to save settings.", parent=self.root)
    
    def _change_pin(self):
        """Change PIN."""
        # Verify current PIN
        current_pin_hash = self.storage.load_pin_hash()
        if not current_pin_hash:
            messagebox.showerror("Error", "No PIN found. Please re-enroll.", parent=self.root)
            return
        
        current_pin = simpledialog.askstring(
            "Verify Current PIN",
            "Enter your current PIN:",
            show='*',
            parent=self.root
        )
        
        if not current_pin:
            return
        
        if not self.storage.verify_pin(current_pin, current_pin_hash):
            messagebox.showerror("Error", "Incorrect PIN.", parent=self.root)
            return
        
        # Get new PIN
        while True:
            new_pin = simpledialog.askstring(
                "New PIN",
                "Enter new PIN (6-12 digits):",
                show='*',
                parent=self.root
            )
            
            if not new_pin:
                return
            
            if not new_pin.isdigit() or len(new_pin) < 6 or len(new_pin) > 12:
                messagebox.showerror("Invalid PIN", "PIN must be 6-12 digits.", parent=self.root)
                continue
            
            # Confirm new PIN
            confirm_pin = simpledialog.askstring(
                "Confirm New PIN",
                "Re-enter new PIN:",
                show='*',
                parent=self.root
            )
            
            if new_pin != confirm_pin:
                messagebox.showerror("PIN Mismatch", "PINs do not match.", parent=self.root)
                continue
            
            break
        
        # Save new PIN
        if self.storage.save_pin(new_pin):
            messagebox.showinfo("Success", "PIN changed successfully.", parent=self.root)
        else:
            messagebox.showerror("Error", "Failed to change PIN.", parent=self.root)
    
    def _wipe_data(self):
        """Wipe all FaceLock data."""
        # Confirm with PIN
        pin_hash = self.storage.load_pin_hash()
        if pin_hash:
            pin = simpledialog.askstring(
                "Verify PIN",
                "Enter your PIN to confirm data wipe:",
                show='*',
                parent=self.root
            )
            
            if not pin:
                return
            
            if not self.storage.verify_pin(pin, pin_hash):
                messagebox.showerror("Error", "Incorrect PIN.", parent=self.root)
                return
        
        # Final confirmation
        response = messagebox.askyesno(
            "Confirm Data Wipe",
            "This will DELETE ALL FaceLock data:\n"
            "• Face enrollments\n"
            "• PIN\n"
            "• Intruder photos\n"
            "• Settings\n\n"
            "This action cannot be undone.\n\n"
            "Are you absolutely sure?",
            icon=messagebox.WARNING,
            parent=self.root
        )
        
        if not response:
            return
        
        # Wipe data
        if self.storage.wipe_all_data():
            messagebox.showinfo(
                "Data Wiped",
                "All FaceLock data has been deleted.\n\n"
                "You will need to re-enroll to use FaceLock.",
                parent=self.root
            )
            self.root.destroy()
        else:
            messagebox.showerror("Error", "Failed to wipe data.", parent=self.root)


if __name__ == '__main__':
    # Test settings window
    from storage import SecureStorage
    
    # Mock app object
    class MockApp:
        def reload_settings(self):
            print("Settings reloaded")
    
    storage = SecureStorage()
    app = MockApp()
    
    window = SettingsWindow(storage, app)
    window.show()
