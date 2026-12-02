"""
Unit tests for secure storage module.
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import numpy as np

from storage import SecureStorage


class TestSecureStorage(unittest.TestCase):
    """Test secure storage functionality."""
    
    def setUp(self):
        """Set up test storage in temporary directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.storage = SecureStorage(data_dir=self.temp_dir)
    
    def tearDown(self):
        """Clean up temporary directory."""
        shutil.rmtree(self.temp_dir)
    
    def test_pin_save_and_verify(self):
        """Test PIN saving and verification."""
        test_pin = "123456"
        
        # Save PIN
        self.assertTrue(self.storage.save_pin(test_pin))
        
        # Load hash
        pin_hash = self.storage.load_pin_hash()
        self.assertIsNotNone(pin_hash)
        
        # Verify correct PIN
        self.assertTrue(self.storage.verify_pin(test_pin, pin_hash))
        
        # Verify incorrect PIN
        self.assertFalse(self.storage.verify_pin("wrong", pin_hash))
    
    def test_encodings_save_and_load(self):
        """Test face encodings saving and loading."""
        # Create dummy encodings
        encodings = [np.random.rand(128) for _ in range(5)]
        
        # Save
        self.assertTrue(self.storage.save_encodings(encodings))
        
        # Load
        loaded = self.storage.load_encodings()
        self.assertIsNotNone(loaded)
        self.assertEqual(len(loaded), 5)
        
        # Verify data integrity
        np.testing.assert_array_almost_equal(encodings[0], loaded[0])
    
    def test_settings_save_and_load(self):
        """Test settings saving and loading."""
        test_settings = {
            'tolerance': 0.6,
            'camera_index': 1,
            'custom_key': 'custom_value'
        }
        
        # Save
        self.assertTrue(self.storage.save_settings(test_settings))
        
        # Load
        loaded = self.storage.load_settings()
        self.assertEqual(loaded['tolerance'], 0.6)
        self.assertEqual(loaded['camera_index'], 1)
        self.assertEqual(loaded['custom_key'], 'custom_value')
    
    def test_settings_defaults(self):
        """Test that default settings are returned when file doesn't exist."""
        loaded = self.storage.load_settings()
        
        self.assertIn('tolerance', loaded)
        self.assertIn('camera_index', loaded)
        self.assertEqual(loaded['tolerance'], 0.5)  # Default value
    
    def test_is_enrolled(self):
        """Test enrollment status checking."""
        # Initially not enrolled
        self.assertFalse(self.storage.is_enrolled())
        
        # Save encodings and PIN
        self.storage.save_encodings([np.random.rand(128)])
        self.storage.save_pin("123456")
        
        # Now enrolled
        self.assertTrue(self.storage.is_enrolled())
    
    def test_wipe_all_data(self):
        """Test wiping all data."""
        # Save some data
        self.storage.save_encodings([np.random.rand(128)])
        self.storage.save_pin("123456")
        self.storage.save_settings({'tolerance': 0.6})
        
        # Wipe
        self.assertTrue(self.storage.wipe_all_data())
        
        # Verify data is gone
        self.assertFalse(self.storage.is_enrolled())
        self.assertIsNone(self.storage.load_encodings())
        self.assertIsNone(self.storage.load_pin_hash())
    
    def test_intruder_photo_save(self):
        """Test intruder photo saving."""
        image_data = b'\xff\xd8\xff\xe0' * 100  # Fake JPEG data
        metadata = {'timestamp': '2024-01-01', 'failed_attempts': 3}
        
        # Save
        self.assertTrue(self.storage.save_intruder_photo(image_data, metadata))
        
        # Load list
        photos = self.storage.load_intruder_photos()
        self.assertEqual(len(photos), 1)
        self.assertEqual(photos[0]['metadata']['failed_attempts'], 3)
        
        # Decrypt
        decrypted = self.storage.decrypt_intruder_photo(photos[0]['file'])
        self.assertEqual(decrypted, image_data)


if __name__ == '__main__':
    unittest.main()
