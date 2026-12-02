"""
Installation verification script for FaceLock.
Checks all dependencies and system requirements.
"""

import sys
import os
from pathlib import Path


def print_header(text):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f" {text}")
    print("=" * 60)


def check_python_version():
    """Check Python version."""
    print("\n[1/10] Checking Python version...")
    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"
    
    if version.major == 3 and version.minor in [10, 11]:
        print(f"    ✓ Python {version_str} (Supported)")
        return True
    elif version.major == 3 and version.minor == 12:
        print(f"    ⚠ Python {version_str} (May have dlib compatibility issues)")
        return True
    else:
        print(f"    ✗ Python {version_str} (Unsupported)")
        print(f"      Recommended: Python 3.10 or 3.11")
        return False


def check_import(module_name, display_name=None):
    """Check if a module can be imported."""
    if display_name is None:
        display_name = module_name
    
    try:
        __import__(module_name)
        print(f"    ✓ {display_name}")
        return True
    except ImportError as e:
        print(f"    ✗ {display_name} - {e}")
        return False


def check_dependencies():
    """Check all required dependencies."""
    print("\n[2/10] Checking dependencies...")
    
    modules = [
        ("cv2", "OpenCV (cv2)"),
        ("face_recognition", "face_recognition"),
        ("dlib", "dlib"),
        ("PIL", "Pillow (PIL)"),
        ("pystray", "pystray"),
        ("cryptography", "cryptography"),
        ("bcrypt", "bcrypt"),
        ("numpy", "numpy"),
    ]
    
    all_ok = True
    for module, display_name in modules:
        if not check_import(module, display_name):
            all_ok = False
    
    return all_ok


def check_windows_modules():
    """Check Windows-specific modules."""
    print("\n[3/10] Checking Windows-specific modules...")
    
    if sys.platform != 'win32':
        print("    ⚠ Not running on Windows (some features may not work)")
        return True
    
    modules = [
        ("win32crypt", "pywin32 (win32crypt)"),
        ("winreg", "winreg"),
        ("ctypes", "ctypes"),
    ]
    
    all_ok = True
    for module, display_name in modules:
        if not check_import(module, display_name):
            all_ok = False
            if module == "win32crypt":
                print("      Install: pip install pywin32")
    
    return all_ok


def check_camera():
    """Check if camera is accessible."""
    print("\n[4/10] Checking camera access...")
    
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        
        if cap.isOpened():
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                print("    ✓ Camera accessible (index 0)")
                return True
            else:
                print("    ⚠ Camera opened but failed to read frame")
                return False
        else:
            print("    ⚠ Could not open camera (index 0)")
            print("      - Check if camera is in use by another application")
            print("      - Try different camera index in settings")
            return False
    except Exception as e:
        print(f"    ✗ Camera check failed: {e}")
        return False


def check_face_recognition():
    """Check if face_recognition is working."""
    print("\n[5/10] Checking face_recognition functionality...")
    
    try:
        import face_recognition
        import numpy as np
        
        # Create a dummy image (100x100 blue square)
        test_image = np.zeros((100, 100, 3), dtype=np.uint8)
        test_image[:, :] = [255, 0, 0]  # Blue
        
        # Try to detect faces (should find none)
        locations = face_recognition.face_locations(test_image)
        
        print("    ✓ face_recognition working")
        return True
    except Exception as e:
        print(f"    ✗ face_recognition test failed: {e}")
        return False


def check_encryption():
    """Check if encryption is working."""
    print("\n[6/10] Checking encryption functionality...")
    
    try:
        from cryptography.fernet import Fernet
        
        # Test encryption/decryption
        key = Fernet.generate_key()
        fernet = Fernet(key)
        
        test_data = b"FaceLock test data"
        encrypted = fernet.encrypt(test_data)
        decrypted = fernet.decrypt(encrypted)
        
        if decrypted == test_data:
            print("    ✓ Encryption working (Fernet)")
        else:
            print("    ✗ Encryption test failed (data mismatch)")
            return False
        
        # Test bcrypt
        import bcrypt
        test_password = b"test123"
        hashed = bcrypt.hashpw(test_password, bcrypt.gensalt())
        
        if bcrypt.checkpw(test_password, hashed):
            print("    ✓ Password hashing working (bcrypt)")
        else:
            print("    ✗ bcrypt test failed")
            return False
        
        return True
    except Exception as e:
        print(f"    ✗ Encryption test failed: {e}")
        return False


def check_dpapi():
    """Check if Windows DPAPI is available."""
    print("\n[7/10] Checking Windows DPAPI...")
    
    if sys.platform != 'win32':
        print("    ⚠ DPAPI only available on Windows")
        return True
    
    try:
        import win32crypt
        
        # Test DPAPI encryption
        test_data = b"FaceLock DPAPI test"
        encrypted = win32crypt.CryptProtectData(test_data, 'FaceLock Test', None, None, None, 0)
        decrypted = win32crypt.CryptUnprotectData(encrypted, None, None, None, 0)[1]
        
        if decrypted == test_data:
            print("    ✓ Windows DPAPI working")
            return True
        else:
            print("    ✗ DPAPI test failed (data mismatch)")
            return False
    except Exception as e:
        print(f"    ✗ DPAPI test failed: {e}")
        print("      Encryption will work but without DPAPI protection")
        return False


def check_facelock_modules():
    """Check if FaceLock modules are present."""
    print("\n[8/10] Checking FaceLock modules...")
    
    modules = [
        "main.py",
        "enroll.py",
        "recognizer.py",
        "lock_screen.py",
        "monitor.py",
        "storage.py",
        "settings.py",
        "intruder_log.py"
    ]
    
    all_ok = True
    for module in modules:
        if Path(module).exists():
            print(f"    ✓ {module}")
        else:
            print(f"    ✗ {module} (missing)")
            all_ok = False
    
    return all_ok


def check_tests():
    """Check if tests can run."""
    print("\n[9/10] Checking tests...")
    
    try:
        import pytest
        print("    ✓ pytest installed")
        
        # Check test files
        if Path("tests/test_storage.py").exists():
            print("    ✓ test_storage.py found")
        else:
            print("    ⚠ test_storage.py not found")
        
        if Path("tests/test_recognizer.py").exists():
            print("    ✓ test_recognizer.py found")
        else:
            print("    ⚠ test_recognizer.py not found")
        
        return True
    except ImportError:
        print("    ⚠ pytest not installed (optional)")
        print("      Install: pip install pytest")
        return True  # Not critical


def check_documentation():
    """Check if documentation files exist."""
    print("\n[10/10] Checking documentation...")
    
    docs = [
        "README.md",
        "INSTALL.md",
        "QUICKSTART.md",
        "ARCHITECTURE.md",
        "LICENSE"
    ]
    
    all_ok = True
    for doc in docs:
        if Path(doc).exists():
            print(f"    ✓ {doc}")
        else:
            print(f"    ⚠ {doc} (missing)")
    
    return True  # Non-critical


def print_summary(results):
    """Print verification summary."""
    print_header("Verification Summary")
    
    critical_checks = [
        "Python version",
        "Dependencies",
        "Windows modules",
        "Face recognition",
        "Encryption",
        "FaceLock modules"
    ]
    
    critical_ok = all(results[check] for check in critical_checks if check in results)
    
    if critical_ok:
        print("\n✓ All critical checks passed!")
        print("\nFaceLock is ready to use.")
        print("\nNext steps:")
        print("  1. Run enrollment:  python enroll.py")
        print("  2. Start FaceLock:  python main.py")
        print("  3. Read QUICKSTART.md for usage guide")
    else:
        print("\n✗ Some critical checks failed.")
        print("\nPlease fix the issues above before using FaceLock.")
        print("See INSTALL.md for detailed installation instructions.")
    
    # Warnings
    if not results.get("Camera", True):
        print("\n⚠ Warning: Camera not accessible")
        print("   FaceLock requires a working webcam")
    
    if not results.get("DPAPI", True):
        print("\n⚠ Warning: DPAPI not available")
        print("   Encryption will work but without Windows DPAPI protection")
    
    print("\n" + "=" * 60 + "\n")
    
    return critical_ok


def main():
    """Run all verification checks."""
    print_header("FaceLock Installation Verification")
    print("\nChecking your system for FaceLock compatibility...\n")
    
    results = {}
    
    results["Python version"] = check_python_version()
    results["Dependencies"] = check_dependencies()
    results["Windows modules"] = check_windows_modules()
    results["Camera"] = check_camera()
    results["Face recognition"] = check_face_recognition()
    results["Encryption"] = check_encryption()
    results["DPAPI"] = check_dpapi()
    results["FaceLock modules"] = check_facelock_modules()
    results["Tests"] = check_tests()
    results["Documentation"] = check_documentation()
    
    success = print_summary(results)
    
    return 0 if success else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nVerification cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n✗ Verification failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
