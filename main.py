"""
FaceLock - Main application entry point.
System tray application with background monitoring and lock screen.
"""

import sys
import threading
import tkinter as tk
from tkinter import messagebox
from typing import Optional

import pystray
from PIL import Image, ImageDraw
from pystray import MenuItem as item

try:
    import winreg
    WINREG_AVAILABLE = True
except ImportError:
    WINREG_AVAILABLE = False
    print("Warning: winreg not available, startup registry features disabled")

from storage import SecureStorage
from recognizer import FaceRecognizer
from monitor import FaceLockMonitor
from lock_screen import LockScreen
from settings import SettingsWindow


class FaceLockApp:
    """Main FaceLock application with system tray."""
    
    def __init__(self):
        """Initialize FaceLock application."""
        self.storage = SecureStorage()
        self.recognizer = FaceRecognizer()
        self.monitor: Optional[FaceLockMonitor] = None
        self.lock_window: Optional[LockScreen] = None
        self.icon: Optional[pystray.Icon] = None
        self.running = False
        
        # Load settings
        self.settings = self.storage.load_settings()
        self.recognizer.tolerance = self.settings['tolerance']
        
        # Check enrollment
        if not self.storage.is_enrolled():
            self._show_first_run()
    
    def _show_first_run(self):
        """Show first run message and prompt enrollment."""
        root = tk.Tk()
        root.withdraw()
        
        response = messagebox.askyesno(
            "FaceLock - First Run",
            "Welcome to FaceLock!\n\n"
            "FaceLock protects your computer by locking it when you leave "
            "and unlocking only when your face is recognized.\n\n"
            "To get started, you need to enroll your face.\n\n"
            "Start enrollment now?",
            icon=messagebox.INFO
        )
        
        root.destroy()
        
        if response:
            self._run_enrollment()
        else:
            messagebox.showwarning(
                "Enrollment Required",
                "FaceLock requires enrollment to function.\n"
                "Use 'Re-enroll' from the tray menu when ready."
            )
    
    def _run_enrollment(self):
        """Run the enrollment process."""
        from enroll import enroll_user
        
        success = enroll_user(
            camera_index=self.settings['camera_index'],
            num_samples=10
        )
        
        if success:
            # Reload settings and encodings
            encodings = self.storage.load_encodings()
            if encodings:
                self.recognizer.set_known_encodings(encodings)
    
    def _create_icon_image(self) -> Image.Image:
        """Create system tray icon image.
        
        Returns:
            PIL Image for tray icon
        """
        # Create a simple lock icon
        size = 64
        image = Image.new('RGB', (size, size), color='black')
        draw = ImageDraw.Draw(image)
        
        # Draw lock body
        draw.rectangle([20, 35, 44, 55], fill='white', outline='white')
        
        # Draw lock shackle
        draw.arc([25, 20, 39, 40], 0, 180, fill='white', width=3)
        
        return image
    
    def _load_known_encodings(self) -> bool:
        """Load known face encodings.
        
        Returns:
            True if successful
        """
        encodings = self.storage.load_encodings()
        if not encodings:
            return False
        
        self.recognizer.set_known_encodings(encodings)
        return True
    
    def start(self):
        """Start the application."""
        # Load encodings
        if not self._load_known_encodings():
            print("Warning: No face encodings loaded. Use Re-enroll from tray menu.")
        
        # Create system tray icon
        icon_image = self._create_icon_image()
        
        menu = pystray.Menu(
            item('Lock Now', self.lock_now),
            item('Enable', self.toggle_monitoring, checked=lambda item: self.is_monitoring_enabled()),
            pystray.Menu.SEPARATOR,
            item('Settings', self.show_settings),
            item('Re-enroll', self.re_enroll),
            item('View Intruder Log', self.view_intruder_log),
            pystray.Menu.SEPARATOR,
            item('Quit', self.quit_app)
        )
        
        self.icon = pystray.Icon(
            "FaceLock",
            icon_image,
            "FaceLock - Face Recognition Lock",
            menu
        )
        
        # Start monitoring
        self.start_monitoring()
        
        # Run tray icon (blocking)
        self.running = True
        self.icon.run()
    
    def start_monitoring(self):
        """Start background face monitoring."""
        if self.monitor is None:
            self.monitor = FaceLockMonitor(
                recognizer=self.recognizer,
                camera_index=self.settings['camera_index'],
                timeout=self.settings['auto_lock_timeout'],
                on_lock_triggered=self.lock_now
            )
            self.monitor.start()
    
    def stop_monitoring(self):
        """Stop background monitoring."""
        if self.monitor:
            self.monitor.stop()
            self.monitor = None
    
    def is_monitoring_enabled(self) -> bool:
        """Check if monitoring is enabled.
        
        Returns:
            True if enabled
        """
        return self.monitor is not None and self.monitor.is_enabled()
    
    def toggle_monitoring(self, icon, item):
        """Toggle monitoring on/off."""
        if self.monitor:
            if self.monitor.is_enabled():
                self.monitor.disable()
                self._notify("FaceLock monitoring disabled")
            else:
                self.monitor.enable()
                self._notify("FaceLock monitoring enabled")
    
    def lock_now(self, icon=None, item=None):
        """Lock the screen immediately."""
        if not self.storage.is_enrolled():
            self._show_error("Not enrolled. Use Re-enroll first.")
            return
        
        # Temporarily disable monitoring
        if self.monitor:
            self.monitor.disable()
        
        # Show lock screen in main thread
        def show_lock():
            self.lock_window = LockScreen(
                recognizer=self.recognizer,
                storage=self.storage,
                camera_index=self.settings['camera_index'],
                on_unlock=self._on_unlock,
                lock_workstation=self.settings['lock_workstation']
            )
            self.lock_window.show()
        
        # Run in separate thread to avoid blocking tray
        lock_thread = threading.Thread(target=show_lock, daemon=False)
        lock_thread.start()
    
    def _on_unlock(self):
        """Called when lock screen is unlocked."""
        # Re-enable monitoring
        if self.monitor:
            self.monitor.enable()
            self.monitor.reset_timer()
    
    def show_settings(self, icon=None, item=None):
        """Show settings window."""
        def run_settings():
            settings_window = SettingsWindow(self.storage, self)
            settings_window.show()
        
        settings_thread = threading.Thread(target=run_settings, daemon=False)
        settings_thread.start()
    
    def re_enroll(self, icon=None, item=None):
        """Run enrollment process."""
        # Verify PIN before allowing re-enrollment
        root = tk.Tk()
        root.withdraw()
        
        if self.storage.is_enrolled():
            from tkinter import simpledialog
            pin = simpledialog.askstring("Verify Identity", "Enter your PIN to re-enroll:", show='*')
            root.destroy()
            
            if not pin:
                return
            
            pin_hash = self.storage.load_pin_hash()
            if not pin_hash or not self.storage.verify_pin(pin, pin_hash):
                self._show_error("Incorrect PIN. Re-enrollment cancelled.")
                return
        
        # Run enrollment
        threading.Thread(target=self._run_enrollment, daemon=False).start()
    
    def view_intruder_log(self, icon=None, item=None):
        """Show intruder photo log."""
        from intruder_log import IntruderLogWindow
        
        def show_log():
            log_window = IntruderLogWindow(self.storage)
            log_window.show()
        
        threading.Thread(target=show_log, daemon=False).start()
    
    def quit_app(self, icon=None, item=None):
        """Quit the application (requires authentication)."""
        # Require face or PIN to quit
        root = tk.Tk()
        root.withdraw()
        
        if self.storage.is_enrolled():
            from tkinter import simpledialog
            pin = simpledialog.askstring("Quit FaceLock", "Enter your PIN to quit:", show='*')
            root.destroy()
            
            if not pin:
                return
            
            pin_hash = self.storage.load_pin_hash()
            if not pin_hash or not self.storage.verify_pin(pin, pin_hash):
                self._show_error("Incorrect PIN. Quit cancelled.")
                return
        
        # Stop monitoring
        self.stop_monitoring()
        
        # Stop icon
        self.running = False
        if self.icon:
            self.icon.stop()
    
    def reload_settings(self):
        """Reload settings and apply changes."""
        self.settings = self.storage.load_settings()
        self.recognizer.tolerance = self.settings['tolerance']
        
        # Restart monitoring with new settings
        if self.monitor:
            was_enabled = self.monitor.is_enabled()
            self.stop_monitoring()
            self.start_monitoring()
            if not was_enabled:
                self.monitor.disable()
    
    def _notify(self, message: str, title: str = "FaceLock"):
        """Show notification."""
        if self.icon:
            self.icon.notify(message, title)
    
    def _show_error(self, message: str):
        """Show error message."""
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("FaceLock Error", message)
        root.destroy()


def setup_startup_registry(enable: bool) -> bool:
    """Add or remove FaceLock from Windows startup.
    
    Args:
        enable: True to add to startup, False to remove
        
    Returns:
        True if successful
    """
    if not WINREG_AVAILABLE:
        print("Error: winreg not available")
        return False
    
    try:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        
        if enable:
            # Get path to this script
            exe_path = sys.executable
            script_path = sys.argv[0]
            
            # Use pythonw.exe for no console
            if exe_path.endswith('python.exe'):
                exe_path = exe_path.replace('python.exe', 'pythonw.exe')
            
            value = f'"{exe_path}" "{script_path}"'
            winreg.SetValueEx(key, "FaceLock", 0, winreg.REG_SZ, value)
            print("Added to Windows startup")
        else:
            try:
                winreg.DeleteValue(key, "FaceLock")
                print("Removed from Windows startup")
            except FileNotFoundError:
                pass  # Already not in startup
        
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"Failed to modify startup registry: {e}")
        return False


def main():
    """Main entry point."""
    print("=== FaceLock ===")
    print("Face recognition computer lock for Windows\n")
    
    # Initialize and run app
    app = FaceLockApp()
    
    try:
        app.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
        app.stop_monitoring()
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
