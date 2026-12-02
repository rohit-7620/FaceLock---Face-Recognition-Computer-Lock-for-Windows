# FaceLock Installation Guide for Windows

This guide provides detailed, step-by-step instructions for installing FaceLock on Windows 10/11.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation Methods](#installation-methods)
3. [Method 1: Conda (Recommended for Beginners)](#method-1-conda-recommended)
4. [Method 2: Pre-built Wheel (Fastest)](#method-2-pre-built-wheel)
5. [Method 3: Build from Source (Advanced)](#method-3-build-from-source)
6. [Verification](#verification)
7. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required

- **Windows 10 or 11** (64-bit)
- **Python 3.10 or 3.11** (Download from [python.org](https://www.python.org/downloads/))
  - ⚠️ **Important**: Python 3.12 is NOT supported due to dlib compatibility
  - During installation, check "Add Python to PATH"
- **Webcam** (built-in or USB)

### Optional (for building from source)

- **Visual Studio 2019/2022** or **Visual Studio Build Tools 2019/2022**
- **CMake** (3.8 or later)

## Installation Methods

Choose one method based on your experience level:

| Method | Difficulty | Time | Best For |
|--------|-----------|------|----------|
| Conda | Easy | 10 min | Beginners, guaranteed to work |
| Pre-built Wheel | Easy | 5 min | Quick setup, experienced users |
| Build from Source | Hard | 30+ min | Developers, customization |

---

## Method 1: Conda (Recommended)

This method uses Anaconda/Miniconda to handle all dependencies automatically.

### Step 1: Install Miniconda

1. Download Miniconda for Windows (Python 3.10):
   - [Miniconda3 Windows 64-bit](https://docs.conda.io/en/latest/miniconda.html)
   
2. Run the installer:
   - Accept the license agreement
   - Install for "Just Me"
   - Use default installation path
   - **Important**: Check "Add Conda to PATH" (makes it easier)

3. Verify installation:
   ```powershell
   conda --version
   # Should show: conda 23.x.x or similar
   ```

### Step 2: Create FaceLock Environment

Open **Anaconda Prompt** (or PowerShell/CMD if you added to PATH):

```powershell
# Create environment with Python 3.10
conda create -n facelock python=3.10
```

Press `y` when prompted.

### Step 3: Activate Environment

```powershell
conda activate facelock
```

Your prompt should now show `(facelock)` at the beginning.

### Step 4: Install dlib

```powershell
# Install dlib from conda-forge (pre-built, no compilation needed)
conda install -c conda-forge dlib
```

Press `y` when prompted. This will take 2-3 minutes.

### Step 5: Install FaceLock Dependencies

```powershell
# Navigate to FaceLock directory
cd path\to\facelock

# Install remaining dependencies
pip install -r requirements.txt
```

### Step 6: Verify Installation

```powershell
python -c "import dlib; import face_recognition; import cv2; print('✓ All imports successful!')"
```

If you see "✓ All imports successful!", you're done! Skip to [First Run](#first-run).

---

## Method 2: Pre-built Wheel

This method uses a pre-compiled dlib wheel to avoid building from source.

### Step 1: Install Python

1. Download Python 3.10 from [python.org](https://www.python.org/downloads/release/python-31011/)
2. Run installer:
   - **Check** "Add Python 3.10 to PATH"
   - Click "Install Now"

### Step 2: Verify Python

Open **PowerShell** or **Command Prompt**:

```powershell
python --version
# Should show: Python 3.10.x
```

### Step 3: Create Virtual Environment

```powershell
# Navigate to FaceLock directory
cd path\to\facelock

# Create virtual environment
python -m venv facelock_env
```

### Step 4: Activate Virtual Environment

```powershell
# Activate (PowerShell)
facelock_env\Scripts\Activate.ps1

# OR for Command Prompt
facelock_env\Scripts\activate.bat
```

Your prompt should now show `(facelock_env)`.

### Step 5: Install Pre-built dlib

```powershell
# Install pre-built dlib wheel for Python 3.10 (Windows 64-bit)
pip install https://github.com/jloh02/dlib/releases/download/v19.22/dlib-19.22.99-cp310-cp310-win_amd64.whl
```

### Step 6: Install FaceLock Dependencies

```powershell
pip install -r requirements.txt
```

### Step 7: Verify Installation

```powershell
python -c "import dlib; import face_recognition; import cv2; print('✓ All imports successful!')"
```

---

## Method 3: Build from Source

This method compiles dlib from source. Only use if other methods fail.

### Step 1: Install Visual Studio Build Tools

1. Download [Build Tools for Visual Studio 2022](https://visualstudio.microsoft.com/downloads/#build-tools-for-visual-studio-2022)

2. Run installer and select:
   - **Desktop development with C++**
   - Ensure "MSVC v142+" and "Windows SDK" are checked

3. Restart computer after installation

### Step 2: Install CMake

1. Download [CMake](https://cmake.org/download/) (Windows x64 Installer)
2. Run installer
3. **Important**: Select "Add CMake to system PATH for all users"

### Step 3: Verify Tools

Open **new** PowerShell:

```powershell
cmake --version
# Should show: cmake version 3.x.x

cl
# Should show: Microsoft (R) C/C++ Optimizing Compiler
```

### Step 4: Create Virtual Environment

```powershell
cd path\to\facelock
python -m venv facelock_env
facelock_env\Scripts\Activate.ps1
```

### Step 5: Install Dependencies (Compiles dlib)

```powershell
pip install -r requirements.txt
```

**This will take 10-20 minutes to compile dlib.** You'll see compilation messages.

### Step 6: Verify Installation

```powershell
python -c "import dlib; import face_recognition; import cv2; print('✓ All imports successful!')"
```

---

## First Run

After successful installation:

### 1. Enroll Your Face

```powershell
# Activate environment first
# For Conda:
conda activate facelock

# For venv:
facelock_env\Scripts\Activate.ps1

# Run enrollment
python enroll.py
```

Follow the on-screen instructions:
1. Accept privacy consent
2. Position your face for 10 samples
3. Set a 6-12 digit PIN

### 2. Start FaceLock

```powershell
# With console (for debugging)
python main.py

# OR without console (cleaner)
pythonw main.py
```

You should see the FaceLock icon in your system tray!

---

## Verification

### Run Tests

```powershell
# Install pytest
pip install pytest

# Run tests
python -m pytest tests/ -v
```

All tests should pass.

### Manual Tests

```powershell
# Test storage
python storage.py

# Test recognizer
python recognizer.py

# Test lock screen (requires enrollment)
python lock_screen.py
```

---

## Troubleshooting

### "python is not recognized"

**Problem**: Python not in PATH

**Solution**:
1. Reinstall Python, check "Add Python to PATH"
2. OR manually add to PATH:
   - Search "Environment Variables" in Windows
   - Edit "Path" variable
   - Add: `C:\Users\YourName\AppData\Local\Programs\Python\Python310`

### "dlib installation failed"

**Problem**: Missing C++ compiler or CMake

**Solutions**:
1. Use Method 1 (Conda) - easiest
2. Use Method 2 (Pre-built wheel) - no compilation needed
3. For Method 3:
   - Ensure Visual Studio Build Tools installed
   - Ensure CMake in PATH
   - Restart PowerShell after installing tools

### "Could not open camera"

**Problem**: Camera in use or no permission

**Solutions**:
1. Close other camera apps (Teams, Zoom, etc.)
2. Check Windows Privacy Settings:
   - Settings → Privacy → Camera
   - Enable "Let apps access your camera"
   - Enable for Python

### "Module not found" errors

**Problem**: Virtual environment not activated

**Solution**:
```powershell
# For Conda
conda activate facelock

# For venv
facelock_env\Scripts\Activate.ps1
```

### "face_recognition" fails to import

**Problem**: dlib or face_recognition not installed correctly

**Solution**:
```powershell
# Reinstall
pip uninstall dlib face_recognition
pip install dlib face_recognition

# OR use Conda
conda install -c conda-forge dlib
pip install face_recognition
```

### PowerShell "execution policy" error

**Problem**: Scripts disabled in PowerShell

**Solution**:
```powershell
# Run PowerShell as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Next Steps

1. ✅ Installation complete
2. ✅ Enrollment complete
3. ✅ FaceLock running

Now you can:
- Configure settings (right-click tray icon → Settings)
- Enable auto-start with Windows
- Test the lock screen (Lock Now)
- Adjust face recognition tolerance

---

## Getting Help

If you're still having issues:

1. Check the [README.md](README.md) for general information
2. Review error messages carefully
3. Try a different installation method
4. Ensure all prerequisites are met
5. Open an issue on GitHub with:
   - Your Windows version
   - Python version (`python --version`)
   - Installation method used
   - Full error message

---

## Uninstallation

To remove FaceLock:

```powershell
# 1. Remove data
# Navigate to: %APPDATA%\FaceLock
# Delete the folder

# 2. Remove environment
# For Conda:
conda env remove -n facelock

# For venv:
# Simply delete the facelock_env folder

# 3. Remove from Windows startup (if enabled)
# Win+R → shell:startup → Delete FaceLock shortcut
```
