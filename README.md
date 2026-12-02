# 🔐 FaceLock - Face Recognition Computer Lock for Windows

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/platform-Windows-blue.svg)](https://www.microsoft.com/windows)
[![GitHub stars](https://img.shields.io/github/stars/rohit-7620/FaceLock---Face-Recognition-Computer-Lock-for-Windows.svg)](https://github.com/rohit-7620/FaceLock---Face-Recognition-Computer-Lock-for-Windows/stargazers)

FaceLock is a desktop and web application for Windows 10/11 that automatically locks your PC when you leave and unlocks it only when your face is recognized. It provides an additional layer of security using computer vision and face recognition.

## 🌟 New: Web Application Available!

You can now access FaceLock through a **web browser** and share it on your network! See [Web Application](#-web-application) section below.

## ⚠️ Security Notice

**FaceLock is designed as an educational project and additional security layer. It should NOT be your only security mechanism.**

- Face recognition can potentially be spoofed with photos or videos (liveness checks help but aren't foolproof)
- Always use a strong Windows password as your primary security
- FaceLock is best used as a convenience feature in trusted environments
- Review the source code and understand the security limitations before relying on it

## Features

### 🔐 Core Security Features
- **Face Recognition**: Unlock your PC with your face using dlib's 128-d face encodings
- **Auto-Lock Monitoring**: Automatically locks when you leave the camera view
- **Fallback PIN**: Secure PIN backup for when face recognition fails
- **Liveness Detection**: Anti-spoofing measures including blink and head-turn challenges
- **Intruder Logging**: Captures and encrypts photos of failed unlock attempts
- **Progressive Lockout**: Escalating delays after repeated failed attempts

### 🔒 Privacy & Encryption
- **Fully Offline**: No network calls, all processing is local
- **Encrypted Storage**: Face encodings and intruder photos encrypted with Fernet
- **Windows DPAPI Protection**: Encryption keys protected by Windows Data Protection API
- **No Photo Storage**: Only mathematical encodings stored, never raw face photos
- **Secure PIN Hashing**: PINs hashed with bcrypt (12 rounds)

### 🎛️ Configuration
- **Adjustable Tolerance**: Fine-tune face matching strictness
- **Auto-Lock Timeout**: Configure how long to wait before auto-locking
- **Camera Selection**: Support for multiple cameras
- **Liveness Check Toggle**: Enable/disable anti-spoofing checks
- **Windows Startup**: Optionally start with Windows
- **Full-Screen Lock**: Always-on-top lock screen on all monitors

## Architecture

### Project Structure

```
facelock/
├── main.py           # Entry point, system tray application
├── enroll.py         # Enrollment process (capture face samples)
├── recognizer.py     # Face recognition and liveness detection
├── lock_screen.py    # Full-screen lock window
├── monitor.py        # Background auto-lock monitoring
├── storage.py        # Encrypted storage and DPAPI integration
├── settings.py       # Settings configuration window
├── intruder_log.py   # Intruder photo viewer
├── requirements.txt  # Python dependencies
└── tests/            # Unit tests
    ├── test_recognizer.py
    └── test_storage.py
```

### Component Interaction

```
┌─────────────────────────────────────────────────────────┐
│                      System Tray                        │
│                       (main.py)                         │
└───────────────────┬─────────────────────────────────────┘
                    │
        ┌───────────┴──────────┬────────────┬──────────────┐
        │                      │            │              │
┌───────▼────────┐    ┌───────▼──────┐  ┌──▼─────┐  ┌────▼────┐
│   Monitor      │    │  LockScreen  │  │Settings│  │Enroll   │
│  (monitor.py)  │    │(lock_screen) │  │        │  │         │
└───────┬────────┘    └───────┬──────┘  └────────┘  └─────────┘
        │                     │
        │            ┌────────▼──────────┐
        └───────────►│   Recognizer      │
                     │  (recognizer.py)  │
                     └────────┬──────────┘
                              │
                     ┌────────▼──────────┐
                     │     Storage       │
                     │   (storage.py)    │
                     │   - Encryption    │
                     │   - DPAPI         │
                     └───────────────────┘
```

### Security Flow

1. **Enrollment**: 
   - Captures 10 face samples from different angles
   - Converts to 128-d encodings (dlib)
   - Encrypts with Fernet, key protected by DPAPI
   - User sets mandatory fallback PIN (bcrypt hashed)

2. **Lock Screen**:
   - Full-screen, always-on-top window
   - Processes every 2nd frame at 25% scale for performance
   - Compares live faces to stored encodings
   - Optional liveness challenge (blink/turn head)
   - 5 failed attempts → lockout with escalating delay
   - After 3 failures, saves encrypted intruder photo

3. **Background Monitoring**:
   - Runs in separate thread
   - Checks camera every 2 seconds
   - Locks if owner absent for N seconds (default 10)
   - Locks immediately if unknown face detected

## Installation

### Prerequisites

- **Windows 10 or 11** (64-bit)
- **Python 3.10 or 3.11** (3.12 not fully supported by dlib)
- **Visual Studio Build Tools** or **Visual Studio 2019/2022** (for dlib compilation)
- **CMake** (for dlib compilation)
- **Webcam** (built-in or USB)

### Method 1: Using Pre-built dlib Wheel (Easiest)

```powershell
# 1. Create virtual environment
python -m venv facelock_env
facelock_env\Scripts\activate

# 2. Install pre-built dlib wheel (Windows)
pip install https://github.com/jloh02/dlib/releases/download/v19.22/dlib-19.22.99-cp310-cp310-win_amd64.whl

# 3. Install other dependencies
cd facelock
pip install -r requirements.txt

# 4. Test installation
python -c "import dlib; import face_recognition; print('Success!')"
```

### Method 2: Using Conda (Recommended for Beginners)

```powershell
# 1. Install Miniconda or Anaconda

# 2. Create environment
conda create -n facelock python=3.10
conda activate facelock

# 3. Install dlib from conda-forge
conda install -c conda-forge dlib

# 4. Install other dependencies
cd facelock
pip install -r requirements.txt
```

### Method 3: Building from Source

```powershell
# 1. Install Visual Studio Build Tools 2019 or later
#    Download from: https://visualstudio.microsoft.com/downloads/
#    Install "Desktop development with C++"

# 2. Install CMake
#    Download from: https://cmake.org/download/
#    Add to PATH during installation

# 3. Create virtual environment
python -m venv facelock_env
facelock_env\Scripts\activate

# 4. Install dependencies (this will compile dlib)
cd facelock
pip install -r requirements.txt

# This may take 10-15 minutes to compile dlib
```

### Verifying Installation

```powershell
# Run tests
python -m pytest tests/ -v

# Test storage
python storage.py

# Test recognizer
python recognizer.py
```

## Usage

### First Run - Enrollment

```powershell
# Enroll your face
python enroll.py

# Follow on-screen instructions:
# 1. Accept privacy consent
# 2. Position face in frame for 10 samples
# 3. Set a 6-12 digit PIN
```

### Starting FaceLock

```powershell
# Start the system tray application
python main.py

# Or use pythonw.exe for no console window
pythonw main.py
```

### System Tray Menu

- **Lock Now**: Lock the screen immediately
- **Enable/Disable**: Toggle background monitoring
- **Settings**: Configure tolerance, timeout, camera, etc.
- **Re-enroll**: Capture new face samples (requires PIN)
- **View Intruder Log**: See photos of failed attempts
- **Quit**: Exit FaceLock (requires PIN)

### Command-Line Testing

```powershell
# Test enrollment
python enroll.py

# Test lock screen
python lock_screen.py

# Test background monitor
python monitor.py

# Test storage
python storage.py
```

## Configuration

Settings are stored in `%APPDATA%\FaceLock\settings.json`.

### Key Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `tolerance` | 0.5 | Face matching tolerance (0.3-0.7, lower = stricter) |
| `auto_lock_timeout` | 10 | Seconds before auto-lock when owner absent |
| `camera_index` | 0 | Camera device index (0=built-in, 1+=external) |
| `liveness_check_enabled` | true | Require blink/head-turn to unlock |
| `lock_workstation` | false | Also lock Windows workstation |
| `intruder_photo_enabled` | true | Save photos of failed attempts |

### Data Storage Locations

- **Settings**: `%APPDATA%\FaceLock\settings.json`
- **Face Encodings**: `%APPDATA%\FaceLock\encodings.enc` (encrypted)
- **PIN Hash**: `%APPDATA%\FaceLock\pin.hash`
- **Encryption Key**: `%APPDATA%\FaceLock\key.dat` (DPAPI protected)
- **Intruder Photos**: `%APPDATA%\FaceLock\intruders\` (encrypted)

## Packaging as Executable

### Using PyInstaller

```powershell
# Install PyInstaller
pip install pyinstaller

# Create executable
pyinstaller --name="FaceLock" ^
            --noconsole ^
            --onefile ^
            --icon=icon.ico ^
            --add-data="face_recognition_models;face_recognition_models" ^
            main.py

# Output: dist/FaceLock.exe
```

### Distribution Notes

- Include `face_recognition_models` data files
- Requires Visual C++ Redistributable on target systems
- Test on clean Windows installation
- Consider using `--onedir` for faster startup (larger but includes all dependencies in a folder)

## Security Considerations

### Strengths

✅ **Offline Processing**: No data leaves your computer  
✅ **Encryption**: Face data encrypted at rest  
✅ **DPAPI Protection**: Encryption keys protected by Windows  
✅ **No Photo Storage**: Only mathematical encodings stored  
✅ **Liveness Detection**: Basic anti-spoofing measures  
✅ **Progressive Lockout**: Slows down brute-force attempts  

### Limitations

⚠️ **Photo Spoofing**: High-quality photos/screens may fool the system despite liveness checks  
⚠️ **Video Spoofing**: Pre-recorded videos could potentially bypass liveness challenges  
⚠️ **Lighting Conditions**: Poor lighting affects recognition accuracy  
⚠️ **Physical Access**: Assumes attacker has physical access to your PC  
⚠️ **Windows Lock Bypass**: Does not protect against Windows vulnerabilities  
⚠️ **Camera Tampering**: Attacker could cover/disconnect camera  

### Best Practices

1. **Use Strong Windows Password**: FaceLock is a secondary layer
2. **Enable BitLocker**: Protects data if disk is removed
3. **Regular Re-enrollment**: Re-enroll if appearance changes significantly
4. **Review Intruder Log**: Check for unauthorized access attempts
5. **Private Environment**: Best used in controlled, private spaces
6. **Adjust Tolerance**: Lower for security, higher for convenience

## Troubleshooting

### "Could not open camera"

- Check if camera is in use by another application
- Try different camera index (Settings → Camera index)
- Verify camera drivers are installed
- Check Windows privacy settings (Camera access)

### "dlib installation failed"

- Ensure Visual Studio Build Tools installed
- Ensure CMake installed and in PATH
- Use pre-built wheel or conda-forge dlib
- Check Python version (3.10 or 3.11 recommended)

### "Face not recognized"

- Increase tolerance (Settings → Recognition Tolerance)
- Improve lighting conditions
- Re-enroll with current appearance
- Check camera is in focus
- Ensure face is fully visible and frontal

### "DPAPI protection failed"

- pywin32 may not be installed correctly
- Run `pip install --force-reinstall pywin32`
- Encryption will fall back to basic storage (less secure)

### High CPU Usage

- Lower camera resolution (edit code: `cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)`)
- Increase frame skip (edit `process_every_n_frames = 3`)
- Disable liveness check in Settings

## Development

### Running Tests

```powershell
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html
```

### Code Structure

- **main.py**: Entry point, coordinates all components
- **recognizer.py**: Face detection and matching logic
- **storage.py**: Encryption, serialization, DPAPI integration
- **lock_screen.py**: UI for lock screen with video preview
- **monitor.py**: Background thread for auto-lock
- **settings.py**: Configuration UI
- **enroll.py**: Capture and store face samples

### Adding Features

1. Fork the repository
2. Create feature branch
3. Implement feature with tests
4. Ensure all tests pass
5. Submit pull request

## Performance Optimization

### Current Optimizations

- Process every 2nd frame (30fps → 15fps effective)
- Downscale to 25% for face detection
- HOG model (faster than CNN)
- Background thread for monitoring

### Further Optimizations

- Use `face_recognition` with GPU support (requires CUDA)
- Adjust resolution based on CPU load
- Cache face locations between frames
- Use face tracking instead of detection on every frame

## License

MIT License - see LICENSE file for details.

## Credits

- **face_recognition** by Adam Geitgey: Face recognition library
- **dlib** by Davis King: Machine learning toolkit
- **OpenCV**: Computer vision library
- **cryptography**: Encryption library

## Disclaimer

This software is provided "as is" without warranty. Use at your own risk. The authors are not responsible for any security breaches, data loss, or unauthorized access that may occur while using this software.

FaceLock is intended as an additional convenience layer, not a replacement for proper Windows authentication and security practices.

## 🌐 Web Application

FaceLock now includes a **web-based interface** that you can share on your network!

### 🌟 Web App Features:
- 🌐 **Browser Access** - Works on any device with camera
- 📱 **Mobile Compatible** - iOS, Android, tablets
- 🔐 **Face Authentication** - Login via face recognition
- 🔑 **PIN Fallback** - Alternative authentication method
- 👥 **Multi-User** - Multiple people can enroll
- 🚀 **Easy Sharing** - Share URL on network

### Quick Start:

**1. Start the Web Server:**
```bash
python simple_web_app.py
# Or double-click: start_web_server.bat
```

**2. Access URLs:**
- **Local**: http://localhost:5000
- **Network**: http://YOUR_IP:5000

**3. Share with Others:**
- Share the network URL with anyone on your WiFi
- They can enroll their face and authenticate
- Works on phones, tablets, and computers

### Web App Documentation:
- 📖 [WEB_README.md](WEB_README.md) - Complete technical docs
- 🌍 [SHARE_INSTRUCTIONS.md](SHARE_INSTRUCTIONS.md) - Sharing guide
- 📊 [WEB_APP_SUMMARY.md](WEB_APP_SUMMARY.md) - Features overview
- ⚡ [QUICK_START.txt](QUICK_START.txt) - Quick reference

### Demo Mode:
If `face_recognition` module is not installed, the web app runs in demo mode for testing the UI and flow.

---

## Contributing

Contributions are welcome! Please:

1. Report bugs via GitHub Issues
2. Suggest features via GitHub Issues
3. Submit pull requests with tests
4. Follow existing code style
5. Update documentation as needed

## Support

For issues, questions, or contributions:
- GitHub Issues: [Project Repository]
- Documentation: This README
- Tests: Run `pytest tests/ -v` to verify functionality
