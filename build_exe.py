"""
Build script for creating FaceLock executable with PyInstaller.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def build_executable():
    """Build FaceLock as a standalone executable."""
    
    print("=" * 60)
    print("FaceLock Executable Builder")
    print("=" * 60)
    
    # Check PyInstaller
    try:
        import PyInstaller
        print(f"✓ PyInstaller {PyInstaller.__version__} found")
    except ImportError:
        print("✗ PyInstaller not found. Installing...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
        print("✓ PyInstaller installed")
    
    # Check face_recognition_models
    try:
        import face_recognition_models
        models_path = Path(face_recognition_models.__file__).parent
        print(f"✓ Face recognition models found at: {models_path}")
    except ImportError:
        print("✗ face_recognition_models not found")
        sys.exit(1)
    
    # Build command
    cmd = [
        "pyinstaller",
        "--name=FaceLock",
        "--noconsole",  # No console window
        "--onefile",    # Single executable
        "--clean",      # Clean build
        f"--add-data={models_path};face_recognition_models",  # Include face models
        "main.py"
    ]
    
    # Add icon if exists
    icon_path = Path("icon.ico")
    if icon_path.exists():
        cmd.append(f"--icon={icon_path}")
        print(f"✓ Using icon: {icon_path}")
    
    # Hidden imports
    hidden_imports = [
        "face_recognition",
        "dlib",
        "cv2",
        "PIL",
        "pystray",
        "cryptography",
        "bcrypt",
        "win32crypt",
        "numpy"
    ]
    
    for module in hidden_imports:
        cmd.append(f"--hidden-import={module}")
    
    print("\nBuilding executable...")
    print(f"Command: {' '.join(cmd)}")
    print()
    
    # Run PyInstaller
    try:
        subprocess.check_call(cmd)
    except subprocess.CalledProcessError as e:
        print(f"\n✗ Build failed: {e}")
        sys.exit(1)
    
    # Check output
    exe_path = Path("dist") / "FaceLock.exe"
    if exe_path.exists():
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print("\n" + "=" * 60)
        print("✓ Build successful!")
        print(f"✓ Executable: {exe_path}")
        print(f"✓ Size: {size_mb:.1f} MB")
        print("=" * 60)
        
        print("\nTo distribute:")
        print("1. Test the executable on your system")
        print("2. Test on a clean Windows installation")
        print("3. Include README.md with the executable")
        print("4. Users will need Visual C++ Redistributable")
        print("   Download: https://aka.ms/vs/17/release/vc_redist.x64.exe")
    else:
        print("\n✗ Build completed but executable not found")
        sys.exit(1)


def build_onedir():
    """Build as directory (faster startup, larger size)."""
    print("Building as directory (--onedir)...")
    
    try:
        import face_recognition_models
        models_path = Path(face_recognition_models.__file__).parent
    except ImportError:
        print("✗ face_recognition_models not found")
        sys.exit(1)
    
    cmd = [
        "pyinstaller",
        "--name=FaceLock",
        "--noconsole",
        "--onedir",  # Directory instead of single file
        "--clean",
        f"--add-data={models_path};face_recognition_models",
        "main.py"
    ]
    
    hidden_imports = [
        "face_recognition", "dlib", "cv2", "PIL", "pystray",
        "cryptography", "bcrypt", "win32crypt", "numpy"
    ]
    
    for module in hidden_imports:
        cmd.append(f"--hidden-import={module}")
    
    subprocess.check_call(cmd)
    
    dist_path = Path("dist") / "FaceLock"
    if dist_path.exists():
        print(f"\n✓ Build successful: {dist_path}")
        print("✓ This version starts faster but is larger")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Build FaceLock executable')
    parser.add_argument('--onedir', action='store_true',
                       help='Build as directory instead of single file (faster startup)')
    
    args = parser.parse_args()
    
    if args.onedir:
        build_onedir()
    else:
        build_executable()
