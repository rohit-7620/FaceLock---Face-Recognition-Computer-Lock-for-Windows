# FaceLock Architecture Documentation

## Overview

FaceLock is a Windows desktop application that provides automatic computer locking based on face recognition. This document describes the technical architecture, security model, and design decisions.

## System Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        User Interface Layer                      │
├─────────────────────────────────────────────────────────────────┤
│  • System Tray (pystray)                                        │
│  • Lock Screen (Tkinter full-screen)                            │
│  • Settings Window (Tkinter)                                    │
│  • Enrollment Window (OpenCV + Tkinter)                         │
│  • Intruder Log Viewer (Tkinter)                                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Business Logic Layer                        │
├─────────────────────────────────────────────────────────────────┤
│  • FaceLockApp (main.py)         - Application coordinator      │
│  • FaceLockMonitor (monitor.py)  - Background monitoring        │
│  • FaceRecognizer (recognizer.py) - Face detection & matching   │
│  • LivenessChallenge             - Anti-spoofing                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Data & Security Layer                       │
├─────────────────────────────────────────────────────────────────┤
│  • SecureStorage (storage.py)    - Encrypted data storage       │
│    - Windows DPAPI integration                                  │
│    - Fernet encryption                                          │
│    - bcrypt PIN hashing                                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     External Dependencies                        │
├─────────────────────────────────────────────────────────────────┤
│  • face_recognition (dlib) - Face encodings                     │
│  • OpenCV (cv2)           - Camera capture & image processing   │
│  • cryptography (Fernet)  - Symmetric encryption                │
│  • bcrypt                 - Password hashing                    │
│  • pywin32                - Windows API integration             │
└─────────────────────────────────────────────────────────────────┘
```

## Module Descriptions

### 1. main.py - Application Coordinator

**Purpose**: Entry point and system tray application

**Key Classes**:
- `FaceLockApp`: Main application class

**Responsibilities**:
- Initialize all subsystems
- Manage system tray icon and menu
- Coordinate lock/unlock operations
- Handle application lifecycle

**Threading Model**:
- Main thread: UI event loop (pystray)
- Background thread: Face monitoring (FaceLockMonitor)
- Temporary threads: Lock screen, settings windows

### 2. recognizer.py - Face Recognition Engine

**Purpose**: Face detection, encoding, and matching

**Key Classes**:
- `FaceRecognizer`: Core recognition logic
- `LivenessChallenge`: Anti-spoofing challenges

**Recognition Pipeline**:
```
Frame → Downscale (25%) → HOG Face Detection → 
→ Face Encoding (128-d) → Distance Comparison → 
→ Match Decision (< tolerance)
```

**Performance Optimizations**:
- Process every 2nd frame (reduces CPU by ~50%)
- Downscale to 25% for detection (4x faster)
- HOG model instead of CNN (10x faster, slightly less accurate)
- Caching face locations (future enhancement)

**Liveness Detection**:
- **Blink Detection**: Eye Aspect Ratio (EAR) analysis
- **Head Movement**: Nose position tracking for left/right turns
- **Challenge System**: Random challenges prevent replay attacks

**Lockout Mechanism**:
- 5 failed attempts → lockout
- Escalating delays: 30s, 60s, 120s, 240s, etc.
- Maximum lockout: 10 minutes
- Reset on successful authentication

### 3. storage.py - Secure Data Management

**Purpose**: Encrypted storage with Windows DPAPI protection

**Key Classes**:
- `SecureStorage`: Handles all data persistence

**Security Layers**:

```
┌─────────────────────────────────────────────────────────┐
│ Layer 4: Application Data (Face Encodings, PIN)        │
│         ▲                                               │
│         │ Encryption (Fernet)                           │
│         ▼                                               │
│ Layer 3: Encrypted Binary Data (.enc files)            │
│         ▲                                               │
│         │ Protection (Windows DPAPI)                    │
│         ▼                                               │
│ Layer 2: Protected Encryption Key (key.dat)            │
│         ▲                                               │
│         │ Windows User Account Protection               │
│         ▼                                               │
│ Layer 1: Windows User Credentials                      │
└─────────────────────────────────────────────────────────┘
```

**Data Flow**:

1. **Enrollment Data Storage**:
   ```
   Face Encodings (numpy arrays) →
   pickle → Fernet encrypt → 
   Save to encodings.enc
   ```

2. **Encryption Key Protection**:
   ```
   Generate Fernet Key →
   Protect with DPAPI (CryptProtectData) →
   Save to key.dat
   ```

3. **PIN Storage**:
   ```
   User PIN → bcrypt hash (12 rounds) →
   Save to pin.hash
   ```

**File Structure**:
```
%APPDATA%\FaceLock\
├── key.dat           # DPAPI-protected encryption key
├── encodings.enc     # Encrypted face encodings
├── pin.hash          # bcrypt-hashed PIN
├── settings.json     # Application settings (not sensitive)
└── intruders/
    ├── intruder_20240101_120000.enc  # Encrypted photo
    └── intruder_20240101_120000.json # Metadata
```

### 4. monitor.py - Background Monitoring

**Purpose**: Continuously monitor for owner's presence

**Key Classes**:
- `FaceLockMonitor`: Background monitoring thread

**Monitoring Algorithm**:
```python
while monitoring_enabled:
    capture_frame()
    
    if owner_detected:
        reset_timer()
    elif unknown_face_detected:
        trigger_lock_immediately()
    elif timeout_exceeded:
        trigger_lock()
    
    sleep(check_interval)
```

**Configuration**:
- Check interval: 2 seconds (default)
- Frame skip: Process every 2nd frame
- Timeout: 10 seconds (default, configurable)
- Low resolution: 320x240 (efficiency)

### 5. lock_screen.py - Lock UI

**Purpose**: Full-screen lock interface

**Key Features**:
- Always-on-top, full-screen window
- Real-time camera preview
- Status display
- PIN unlock fallback
- Cannot be closed (Alt+F4 disabled)

**Recognition Flow**:
```
Frame Processing Loop →
├─ Owner Detected?
│  ├─ Yes → Start Liveness Challenge
│  │         ├─ Challenge Complete?
│  │         │  ├─ Passed → Unlock
│  │         │  └─ Failed → Record Failure
│  │         └─ Continue Challenge
│  └─ No → Check Unknown Face
│            ├─ Unknown → Record Failure + Save Photo
│            └─ No Face → Continue Scanning
```

### 6. enroll.py - Enrollment Process

**Purpose**: Capture and store face samples

**Enrollment Flow**:
```
1. Show Consent Dialog
   ↓
2. Capture 10 Samples (different angles)
   - Look straight (x2)
   - Turn left
   - Turn right
   - Look up
   - Look down
   - Tilt left
   - Tilt right
   ↓
3. Convert to Encodings (128-d vectors)
   ↓
4. Set Fallback PIN (6-12 digits)
   ↓
5. Encrypt & Store
```

**Sample Diversity**:
- 10 samples from different angles
- 3-second countdown per sample
- Ensures single face per sample
- Improves recognition across head poses

## Security Model

### Threat Model

**In Scope**:
- ✅ Unauthorized physical access to unlocked computer
- ✅ Photo/screen spoofing attempts
- ✅ Multiple failed unlock attempts
- ✅ Data extraction from disk
- ✅ Brute-force PIN attacks

**Out of Scope**:
- ❌ Windows OS vulnerabilities
- ❌ Hardware attacks (DMA, cold boot)
- ❌ Camera tampering/blocking
- ❌ Advanced deepfake videos
- ❌ Rubber-hose cryptanalysis (physical coercion)

### Security Mechanisms

#### 1. Data Protection

**Face Encodings**:
- Never store raw photos
- Only 128-d mathematical encodings stored
- Encrypted with Fernet (AES-128)
- Encryption key protected by Windows DPAPI
- Key tied to Windows user account

**PIN**:
- Hashed with bcrypt (12 rounds, ~300ms computation)
- Salt automatically generated per hash
- Resistant to rainbow table attacks
- Brute-force: ~3.3 attempts/second maximum

#### 2. Authentication

**Face Recognition**:
- Distance metric: Euclidean distance in 128-d space
- Threshold: 0.5 (default, configurable 0.3-0.7)
- Multiple templates: 10 enrollment samples
- Match if ANY sample within threshold

**Liveness Detection**:
- Random challenges (blink, turn left/right)
- Temporal analysis (10+ frames)
- Prevents photo attacks
- Configurable (can be disabled)

#### 3. Anti-Brute-Force

**Progressive Lockout**:
```
Attempts | Action
---------|------------------------
1-4      | Record failure
5        | 30 second lockout
6        | 60 second lockout
7        | 120 second lockout
8        | 240 second lockout
9+       | 600 second lockout (max)
```

**Intruder Detection**:
- Photo captured after 3 failed attempts
- 10-second cooldown between photos
- Photos encrypted and timestamped
- Can be disabled in settings

#### 4. Privacy Protections

**Data Minimization**:
- No raw face photos stored (except intruder captures)
- Only mathematical encodings
- No network communication
- No telemetry or analytics

**User Control**:
- Explicit consent required at enrollment
- Settings for all security features
- "Wipe All Data" button in settings
- Full transparency in README

**GDPR Considerations** (if applicable):
- Right to erasure: Wipe All Data feature
- Data portability: Encrypted files are portable
- Purpose limitation: Only used for access control
- Transparency: Full documentation provided

## Performance Characteristics

### Benchmarks (Typical PC, Intel i5, Integrated Webcam)

| Operation | Time | Notes |
|-----------|------|-------|
| Face Detection | ~50ms | 640x480, downscaled to 160x120 |
| Face Encoding | ~100ms | 128-d vector generation |
| Face Matching | <1ms | Distance comparison |
| Liveness Check | ~1s | Requires 10+ frames |
| Full Recognition Cycle | ~150ms | Detection + encoding + match |

### Memory Usage

| Component | Resident Memory |
|-----------|----------------|
| Base Application | ~50 MB |
| OpenCV + Camera | ~30 MB |
| dlib Models | ~20 MB |
| **Total** | **~100 MB** |

### CPU Usage

| Scenario | CPU (single core) |
|----------|------------------|
| Idle (monitoring) | 2-5% |
| Lock screen active | 10-15% |
| Enrollment | 15-25% |

## Design Decisions

### Why dlib face_recognition?

**Pros**:
- State-of-art accuracy (99.38% on LFW)
- Pre-trained models included
- Simple API
- Well-documented
- 128-d encodings (compact)

**Cons**:
- Compilation required (Windows)
- CPU-bound (no GPU by default)
- Larger than some alternatives

**Alternatives Considered**:
- OpenCV Eigenfaces/Fisherfaces: Less accurate
- DeepFace: Requires TensorFlow (large dependency)
- Custom CNN: Too complex for this project

### Why Fernet encryption?

**Pros**:
- Symmetric encryption (fast)
- Authenticated encryption (prevents tampering)
- Simple API
- Part of cryptography library (well-audited)

**Cons**:
- Not quantum-resistant (not relevant for this threat model)

### Why bcrypt for PIN?

**Pros**:
- Designed for password hashing
- Adaptive (can increase rounds over time)
- Automatic salt generation
- Resistant to GPU attacks

**Alternatives Considered**:
- PBKDF2-SHA256: Chosen for DPAPI, but bcrypt preferred for PINs
- Argon2: Better but requires C libraries on Windows
- scrypt: Similar to bcrypt, less common

### Why Tkinter for UI?

**Pros**:
- Included with Python (no extra dependency)
- Cross-platform (potential future Linux support)
- Sufficient for simple UI needs

**Cons**:
- Not the most modern UI framework
- Limited styling options

**Alternatives Considered**:
- PyQt6: More powerful but large dependency
- wxPython: Similar to Tkinter
- Web UI (Electron): Overkill for this project

## Extension Points

### Adding New Liveness Challenges

1. Add challenge constant to `LivenessChallenge`
2. Implement evaluation method (e.g., `_evaluate_smile()`)
3. Add to random challenge selection
4. Update UI prompt dictionary

### Adding New Storage Backends

1. Create class implementing storage interface
2. Implement methods: save_encodings, load_encodings, etc.
3. Update SecureStorage initialization
4. Consider encryption requirements

### Supporting Additional Platforms

**Linux Support**:
- Replace Windows DPAPI with gnome-keyring or similar
- Replace pywin32 calls
- Update startup mechanism
- Test camera access (V4L2)

**macOS Support**:
- Replace DPAPI with Keychain
- Replace pywin32
- Update startup mechanism (launchd)
- Test camera permissions

## Testing Strategy

### Unit Tests

**Coverage Areas**:
- Storage encryption/decryption
- PIN hashing/verification
- Face recognition logic
- Lockout mechanism
- Settings persistence

**Not Tested** (require hardware):
- Camera capture
- Full lock screen flow
- UI interactions

### Manual Testing Checklist

- [ ] Enrollment with 10 samples
- [ ] Face unlock (frontal)
- [ ] Face unlock (angles)
- [ ] PIN unlock
- [ ] Liveness challenge (blink)
- [ ] Liveness challenge (turn left)
- [ ] Liveness challenge (turn right)
- [ ] Failed attempt → lockout
- [ ] Intruder photo capture
- [ ] Settings persistence
- [ ] Auto-lock timeout
- [ ] Unknown face detection
- [ ] Re-enrollment
- [ ] Data wipe
- [ ] Windows startup

## Known Limitations

1. **Photo Spoofing**: High-quality photos can fool basic liveness checks
2. **Video Spoofing**: Pre-recorded videos harder to detect
3. **Lighting Sensitivity**: Poor lighting affects accuracy
4. **Angle Limitation**: Extreme angles may not match
5. **Appearance Changes**: Significant changes (beard, glasses) may require re-enrollment
6. **Performance**: CPU-bound, no GPU acceleration by default
7. **Camera Dependency**: Broken/covered camera prevents operation

## Future Enhancements

### Short-term
- [ ] Add "Smile" liveness challenge
- [ ] GPU acceleration option (CUDA dlib)
- [ ] Multi-monitor lock screen support
- [ ] Hotkey for lock
- [ ] Voice unlock (speaker recognition)

### Medium-term
- [ ] Face tracking (avoid re-detection every frame)
- [ ] Adaptive tolerance based on false positive rate
- [ ] Integration with Windows Hello
- [ ] Multi-user support (family mode)
- [ ] Remote lock (phone app)

### Long-term
- [ ] Linux/macOS support
- [ ] Hardware security key integration (FIDO2)
- [ ] Advanced anti-spoofing (3D depth cameras)
- [ ] Machine learning for behavior analysis
- [ ] Cloud backup (encrypted)

## Maintenance

### Dependency Updates

- **Monthly**: Check for security updates in dependencies
- **Quarterly**: Test with latest library versions
- **Yearly**: Review cryptographic recommendations

### Security Audits

- Review encryption key storage annually
- Test against new spoofing techniques
- Monitor for Windows API changes

## Conclusion

FaceLock provides a convenient additional security layer for Windows PCs using modern face recognition and anti-spoofing techniques. The architecture prioritizes user privacy (offline processing, no photos stored), security (encryption, lockouts), and performance (optimized frame processing).

While not a replacement for core Windows security, FaceLock fills the gap between "no lock" and "typing password every time" - making security convenient enough to use consistently.
