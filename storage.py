"""
Storage module for FaceLock.
Handles encrypted storage of face encodings, PIN hashing, and Windows DPAPI integration.
"""

import os
import json
import pickle
import base64
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

import bcrypt
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend

try:
    import win32crypt
    DPAPI_AVAILABLE = True
except ImportError:
    DPAPI_AVAILABLE = False
    print("Warning: pywin32 not available, DPAPI protection disabled")


class SecureStorage:
    """Manages encrypted storage for FaceLock data."""
    
    def __init__(self, data_dir: str = None):
        """Initialize secure storage.
        
        Args:
            data_dir: Directory to store encrypted data. Defaults to %APPDATA%/FaceLock
        """
        if data_dir is None:
            appdata = os.environ.get('APPDATA', os.path.expanduser('~'))
            data_dir = os.path.join(appdata, 'FaceLock')
        
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.key_file = self.data_dir / 'key.dat'
        self.encodings_file = self.data_dir / 'encodings.enc'
        self.pin_file = self.data_dir / 'pin.hash'
        self.settings_file = self.data_dir / 'settings.json'
        self.intruder_dir = self.data_dir / 'intruders'
        self.intruder_dir.mkdir(exist_ok=True)
        
        self._fernet: Optional[Fernet] = None
    
    def _get_encryption_key(self) -> bytes:
        """Get or create the encryption key, protected by Windows DPAPI."""
        if self.key_file.exists():
            # Load existing key
            with open(self.key_file, 'rb') as f:
                protected_key = f.read()
            
            if DPAPI_AVAILABLE:
                try:
                    # Decrypt using DPAPI
                    key = win32crypt.CryptUnprotectData(protected_key, None, None, None, 0)[1]
                    return key
                except Exception as e:
                    print(f"DPAPI decryption failed: {e}")
                    return protected_key
            else:
                return protected_key
        else:
            # Generate new key
            key = Fernet.generate_key()
            
            if DPAPI_AVAILABLE:
                try:
                    # Protect with DPAPI
                    protected_key = win32crypt.CryptProtectData(key, 'FaceLock Encryption Key', None, None, None, 0)
                except Exception as e:
                    print(f"DPAPI encryption failed: {e}")
                    protected_key = key
            else:
                protected_key = key
            
            # Save protected key
            with open(self.key_file, 'wb') as f:
                f.write(protected_key)
            
            return key
    
    def _get_fernet(self) -> Fernet:
        """Get Fernet cipher instance."""
        if self._fernet is None:
            key = self._get_encryption_key()
            self._fernet = Fernet(key)
        return self._fernet
    
    def save_encodings(self, encodings: List[Any]) -> bool:
        """Save face encodings encrypted.
        
        Args:
            encodings: List of face encodings (numpy arrays)
            
        Returns:
            True if successful
        """
        try:
            # Pickle the encodings
            data = pickle.dumps(encodings)
            
            # Encrypt
            fernet = self._get_fernet()
            encrypted = fernet.encrypt(data)
            
            # Save
            with open(self.encodings_file, 'wb') as f:
                f.write(encrypted)
            
            return True
        except Exception as e:
            print(f"Failed to save encodings: {e}")
            return False
    
    def load_encodings(self) -> Optional[List[Any]]:
        """Load face encodings.
        
        Returns:
            List of encodings or None if not found
        """
        if not self.encodings_file.exists():
            return None
        
        try:
            # Load encrypted data
            with open(self.encodings_file, 'rb') as f:
                encrypted = f.read()
            
            # Decrypt
            fernet = self._get_fernet()
            data = fernet.decrypt(encrypted)
            
            # Unpickle
            encodings = pickle.loads(data)
            return encodings
        except Exception as e:
            print(f"Failed to load encodings: {e}")
            return None
    
    def hash_pin(self, pin: str) -> bytes:
        """Hash a PIN using bcrypt.
        
        Args:
            pin: PIN string
            
        Returns:
            Hashed PIN
        """
        return bcrypt.hashpw(pin.encode('utf-8'), bcrypt.gensalt(rounds=12))
    
    def verify_pin(self, pin: str, hashed: bytes) -> bool:
        """Verify a PIN against stored hash.
        
        Args:
            pin: PIN to verify
            hashed: Stored hash
            
        Returns:
            True if PIN matches
        """
        try:
            return bcrypt.checkpw(pin.encode('utf-8'), hashed)
        except Exception:
            return False
    
    def save_pin(self, pin: str) -> bool:
        """Save hashed PIN.
        
        Args:
            pin: PIN string
            
        Returns:
            True if successful
        """
        try:
            hashed = self.hash_pin(pin)
            with open(self.pin_file, 'wb') as f:
                f.write(hashed)
            return True
        except Exception as e:
            print(f"Failed to save PIN: {e}")
            return False
    
    def load_pin_hash(self) -> Optional[bytes]:
        """Load stored PIN hash.
        
        Returns:
            PIN hash or None if not found
        """
        if not self.pin_file.exists():
            return None
        
        try:
            with open(self.pin_file, 'rb') as f:
                return f.read()
        except Exception as e:
            print(f"Failed to load PIN: {e}")
            return None
    
    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """Save application settings.
        
        Args:
            settings: Settings dictionary
            
        Returns:
            True if successful
        """
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=2)
            return True
        except Exception as e:
            print(f"Failed to save settings: {e}")
            return False
    
    def load_settings(self) -> Dict[str, Any]:
        """Load application settings.
        
        Returns:
            Settings dictionary with defaults
        """
        defaults = {
            'tolerance': 0.5,
            'auto_lock_timeout': 10,
            'camera_index': 0,
            'liveness_check_enabled': True,
            'start_with_windows': False,
            'lock_workstation': False,
            'failed_attempts_before_lockout': 5,
            'intruder_photo_enabled': True
        }
        
        if not self.settings_file.exists():
            return defaults
        
        try:
            with open(self.settings_file, 'r') as f:
                loaded = json.load(f)
            # Merge with defaults
            defaults.update(loaded)
            return defaults
        except Exception as e:
            print(f"Failed to load settings: {e}")
            return defaults
    
    def save_intruder_photo(self, image_data: bytes, metadata: Dict[str, Any] = None) -> bool:
        """Save encrypted intruder photo.
        
        Args:
            image_data: Raw image bytes (JPEG)
            metadata: Optional metadata (timestamp, attempt count, etc.)
            
        Returns:
            True if successful
        """
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            photo_file = self.intruder_dir / f'intruder_{timestamp}.enc'
            meta_file = self.intruder_dir / f'intruder_{timestamp}.json'
            
            # Encrypt image
            fernet = self._get_fernet()
            encrypted = fernet.encrypt(image_data)
            
            # Save encrypted image
            with open(photo_file, 'wb') as f:
                f.write(encrypted)
            
            # Save metadata
            if metadata is None:
                metadata = {}
            metadata['timestamp'] = timestamp
            with open(meta_file, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            return True
        except Exception as e:
            print(f"Failed to save intruder photo: {e}")
            return False
    
    def load_intruder_photos(self) -> List[Dict[str, Any]]:
        """Load list of intruder photos with metadata.
        
        Returns:
            List of dicts with 'file', 'metadata', 'timestamp'
        """
        photos = []
        
        for meta_file in sorted(self.intruder_dir.glob('intruder_*.json')):
            try:
                with open(meta_file, 'r') as f:
                    metadata = json.load(f)
                
                photo_file = meta_file.with_suffix('.enc')
                if photo_file.exists():
                    photos.append({
                        'file': photo_file,
                        'metadata': metadata,
                        'timestamp': metadata.get('timestamp', '')
                    })
            except Exception as e:
                print(f"Failed to load intruder metadata: {e}")
        
        return photos
    
    def decrypt_intruder_photo(self, photo_file: Path) -> Optional[bytes]:
        """Decrypt an intruder photo.
        
        Args:
            photo_file: Path to encrypted photo
            
        Returns:
            Decrypted image bytes or None
        """
        try:
            with open(photo_file, 'rb') as f:
                encrypted = f.read()
            
            fernet = self._get_fernet()
            return fernet.decrypt(encrypted)
        except Exception as e:
            print(f"Failed to decrypt intruder photo: {e}")
            return None
    
    def wipe_all_data(self) -> bool:
        """Delete all stored data (enrollments, PIN, intruder photos).
        
        Returns:
            True if successful
        """
        try:
            # Delete files
            for file in [self.key_file, self.encodings_file, self.pin_file, self.settings_file]:
                if file.exists():
                    file.unlink()
            
            # Delete intruder photos
            for file in self.intruder_dir.glob('*'):
                file.unlink()
            
            return True
        except Exception as e:
            print(f"Failed to wipe data: {e}")
            return False
    
    def is_enrolled(self) -> bool:
        """Check if user is enrolled.
        
        Returns:
            True if encodings and PIN exist
        """
        return self.encodings_file.exists() and self.pin_file.exists()


if __name__ == '__main__':
    # Test storage functionality
    print("Testing SecureStorage...")
    
    storage = SecureStorage()
    
    # Test PIN
    print("\n1. Testing PIN storage...")
    test_pin = "123456"
    storage.save_pin(test_pin)
    pin_hash = storage.load_pin_hash()
    print(f"   PIN saved and loaded: {pin_hash is not None}")
    print(f"   Correct PIN verifies: {storage.verify_pin(test_pin, pin_hash)}")
    print(f"   Wrong PIN rejected: {not storage.verify_pin('wrong', pin_hash)}")
    
    # Test settings
    print("\n2. Testing settings storage...")
    test_settings = {'tolerance': 0.6, 'camera_index': 1}
    storage.save_settings(test_settings)
    loaded = storage.load_settings()
    print(f"   Settings saved and loaded: {loaded['tolerance'] == 0.6}")
    
    # Test enrollment check
    print(f"\n3. Enrollment status: {storage.is_enrolled()}")
    
    print("\nStorage tests complete!")
