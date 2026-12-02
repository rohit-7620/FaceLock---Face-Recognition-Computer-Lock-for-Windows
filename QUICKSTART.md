# FaceLock Quick Start Guide

Get FaceLock running in 5 minutes!

## Prerequisites

- Windows 10/11 (64-bit)
- Python 3.10 or 3.11
- Webcam

## Installation (Easiest Method - Conda)

### 1. Install Miniconda

Download and install: https://docs.conda.io/en/latest/miniconda.html

### 2. Set Up FaceLock

Open **Anaconda Prompt** or **PowerShell**:

```powershell
# Create environment
conda create -n facelock python=3.10
conda activate facelock

# Install dlib (pre-built, no compilation!)
conda install -c conda-forge dlib

# Navigate to FaceLock folder
cd path\to\facelock

# Install dependencies
pip install -r requirements.txt
```

### 3. Verify Installation

```powershell
python -c "import face_recognition; print('Ready!')"
```

## First Run

### Enroll Your Face

```powershell
python enroll.py
```

Follow the prompts:
1. ✓ Accept privacy consent
2. 👤 Capture 10 face samples (follow instructions on screen)
3. 🔢 Set a 6-12 digit PIN

### Start FaceLock

```powershell
# With console (recommended for first run)
python main.py

# OR without console (cleaner)
pythonw main.py
```

Look for the 🔒 icon in your system tray!

## Test It

### Try Lock Screen

1. Right-click tray icon → **Lock Now**
2. Look at camera to unlock
3. Or use PIN unlock button

### Configure Settings

Right-click tray icon → **Settings**

Adjust:
- **Tolerance**: Lower = stricter (more secure but may fail more)
- **Timeout**: How long before auto-lock
- **Camera**: Try different index if camera not working

## Daily Use

### System Tray Menu

- **Lock Now** - Lock screen immediately
- **Enable/Disable** - Toggle auto-lock monitoring
- **Settings** - Configure FaceLock
- **Re-enroll** - Capture new face samples
- **View Intruder Log** - See failed unlock photos
- **Quit** - Exit (requires PIN)

### Auto-Lock

When enabled:
- ✅ Locks automatically when you leave
- ✅ Locks if unknown face detected
- ✅ Runs in background silently

## Tips

✨ **Re-enroll** if you change appearance (beard, glasses, haircut)

🔒 **Lower tolerance** for higher security (Settings → 0.3-0.4)

⚡ **Disable liveness check** if it's annoying (Settings)

🚀 **Start with Windows** in Settings for automatic protection

📸 **Check intruder log** periodically for security

## Troubleshooting Quick Fixes

### "Camera error"
- Close other camera apps (Teams, Zoom)
- Check camera index in Settings (try 0, 1, 2)
- Enable camera in Windows Privacy settings

### "Face not recognized"
- Improve lighting
- Look straight at camera
- Increase tolerance in Settings
- Re-enroll

### "Module not found"
```powershell
# Make sure environment is activated
conda activate facelock
```

## Need More Help?

- 📖 Full installation guide: [INSTALL.md](INSTALL.md)
- 📘 Complete documentation: [README.md](README.md)
- 🏗️ Architecture details: [ARCHITECTURE.md](ARCHITECTURE.md)

## Security Reminder

⚠️ **FaceLock is an additional layer, not a replacement for Windows password!**

- Always use a strong Windows password
- FaceLock can be spoofed with photos/videos
- Best for trusted environments
- Review security limitations in README.md

---

**Enjoy FaceLock! 🎉**

Questions? Open an issue on GitHub or check the documentation.
