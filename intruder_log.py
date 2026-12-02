"""
Intruder log viewer for FaceLock.
Displays photos of failed unlock attempts.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import io
from PIL import Image, ImageTk
from typing import Optional, List, Dict, Any

from storage import SecureStorage


class IntruderLogWindow:
    """Window for viewing intruder attempt photos."""
    
    def __init__(self, storage: SecureStorage):
        """Initialize intruder log window.
        
        Args:
            storage: SecureStorage instance
        """
        self.storage = storage
        self.root: Optional[tk.Tk] = None
        self.photos: List[Dict[str, Any]] = []
        self.current_index = 0
        
        # UI elements
        self.photo_label: Optional[tk.Label] = None
        self.info_label: Optional[tk.Label] = None
        self.nav_label: Optional[tk.Label] = None
    
    def show(self):
        """Show the intruder log window."""
        # Load photos
        self.photos = self.storage.load_intruder_photos()
        
        if not self.photos:
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo(
                "No Intruder Photos",
                "No intruder attempt photos have been captured yet."
            )
            root.destroy()
            return
        
        # Create window
        self.root = tk.Tk()
        self.root.title("FaceLock - Intruder Log")
        self.root.geometry("800x700")
        
        # Main container
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame,
            text="🚨 Intruder Attempt Log",
            font=('Arial', 18, 'bold')
        )
        title_label.pack(pady=(0, 20))
        
        # Photo display
        photo_frame = ttk.Frame(main_frame, relief=tk.SUNKEN, borderwidth=2)
        photo_frame.pack(pady=10)
        
        self.photo_label = tk.Label(photo_frame, bg='black')
        self.photo_label.pack()
        
        # Info display
        self.info_label = ttk.Label(
            main_frame,
            text="",
            font=('Arial', 10),
            justify=tk.CENTER
        )
        self.info_label.pack(pady=10)
        
        # Navigation
        nav_frame = ttk.Frame(main_frame)
        nav_frame.pack(pady=10)
        
        ttk.Button(nav_frame, text="← Previous", command=self._prev_photo).pack(side=tk.LEFT, padx=5)
        
        self.nav_label = ttk.Label(nav_frame, text="", font=('Arial', 10))
        self.nav_label.pack(side=tk.LEFT, padx=20)
        
        ttk.Button(nav_frame, text="Next →", command=self._next_photo).pack(side=tk.LEFT, padx=5)
        
        # Action buttons
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(pady=20)
        
        ttk.Button(action_frame, text="Delete This Photo", command=self._delete_current).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Delete All Photos", command=self._delete_all).pack(side=tk.LEFT, padx=5)
        ttk.Button(action_frame, text="Close", command=self.root.destroy).pack(side=tk.LEFT, padx=5)
        
        # Display first photo
        self._display_photo()
        
        self.root.mainloop()
    
    def _display_photo(self):
        """Display the current photo."""
        if not self.photos or self.current_index >= len(self.photos):
            return
        
        photo_data = self.photos[self.current_index]
        
        # Decrypt and load image
        image_bytes = self.storage.decrypt_intruder_photo(photo_data['file'])
        
        if image_bytes:
            try:
                # Load image
                image = Image.open(io.BytesIO(image_bytes))
                
                # Resize to fit display
                image.thumbnail((640, 480), Image.Resampling.LANCZOS)
                
                # Convert to PhotoImage
                photo = ImageTk.PhotoImage(image)
                
                # Update label
                self.photo_label.configure(image=photo)
                self.photo_label.image = photo  # Keep reference
            except Exception as e:
                print(f"Failed to display photo: {e}")
                self.photo_label.configure(text="Error loading photo", bg='red', fg='white')
        else:
            self.photo_label.configure(text="Failed to decrypt photo", bg='red', fg='white')
        
        # Update info
        metadata = photo_data['metadata']
        timestamp = metadata.get('timestamp', 'Unknown')
        failed_attempts = metadata.get('failed_attempts', 'Unknown')
        
        info_text = (
            f"Timestamp: {timestamp}\n"
            f"Failed Attempts: {failed_attempts}\n"
            f"File: {photo_data['file'].name}"
        )
        self.info_label.configure(text=info_text)
        
        # Update navigation
        self.nav_label.configure(text=f"Photo {self.current_index + 1} of {len(self.photos)}")
    
    def _next_photo(self):
        """Show next photo."""
        if self.current_index < len(self.photos) - 1:
            self.current_index += 1
            self._display_photo()
    
    def _prev_photo(self):
        """Show previous photo."""
        if self.current_index > 0:
            self.current_index -= 1
            self._display_photo()
    
    def _delete_current(self):
        """Delete the current photo."""
        if not self.photos or self.current_index >= len(self.photos):
            return
        
        response = messagebox.askyesno(
            "Delete Photo",
            "Delete this intruder photo?",
            parent=self.root
        )
        
        if not response:
            return
        
        # Delete files
        photo_data = self.photos[self.current_index]
        try:
            photo_data['file'].unlink()
            meta_file = photo_data['file'].with_suffix('.json')
            if meta_file.exists():
                meta_file.unlink()
            
            # Remove from list
            self.photos.pop(self.current_index)
            
            # Update display
            if not self.photos:
                messagebox.showinfo("Log Empty", "All photos deleted.", parent=self.root)
                self.root.destroy()
                return
            
            if self.current_index >= len(self.photos):
                self.current_index = len(self.photos) - 1
            
            self._display_photo()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete photo: {e}", parent=self.root)
    
    def _delete_all(self):
        """Delete all intruder photos."""
        response = messagebox.askyesno(
            "Delete All Photos",
            f"Delete all {len(self.photos)} intruder photos?\n\nThis cannot be undone.",
            icon=messagebox.WARNING,
            parent=self.root
        )
        
        if not response:
            return
        
        # Delete all files
        try:
            for photo_data in self.photos:
                photo_data['file'].unlink()
                meta_file = photo_data['file'].with_suffix('.json')
                if meta_file.exists():
                    meta_file.unlink()
            
            messagebox.showinfo("Success", "All intruder photos deleted.", parent=self.root)
            self.root.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete photos: {e}", parent=self.root)


if __name__ == '__main__':
    # Test intruder log viewer
    from storage import SecureStorage
    
    storage = SecureStorage()
    window = IntruderLogWindow(storage)
    window.show()
