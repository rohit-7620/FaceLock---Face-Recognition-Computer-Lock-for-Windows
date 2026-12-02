"""
FaceLock Web Application - Flask-based face recognition authentication
Share this application to allow face recognition authentication via web browser
"""

from flask import Flask, render_template, Response, jsonify, request, session, redirect, url_for
from flask_cors import CORS
import cv2
import numpy as np
import base64
import secrets
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import os

from storage import SecureStorage
from recognizer import FaceRecognizer

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
CORS(app)

# Global instances
storage = SecureStorage()
recognizer = FaceRecognizer()

# Load settings and encodings
settings = storage.load_settings()
recognizer.tolerance = settings['tolerance']
encodings = storage.load_encodings()
if encodings:
    recognizer.set_known_encodings(encodings)

# Session management
active_sessions: Dict[str, dict] = {}
MAX_SESSION_AGE = timedelta(hours=1)


class WebCamera:
    """Camera handler for web streaming"""
    
    def __init__(self, camera_index: int = 0):
        self.camera_index = camera_index
        self.camera = None
    
    def get_camera(self):
        """Get or initialize camera"""
        if self.camera is None or not self.camera.isOpened():
            self.camera = cv2.VideoCapture(self.camera_index)
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        return self.camera
    
    def release(self):
        """Release camera"""
        if self.camera:
            self.camera.release()
            self.camera = None


web_camera = WebCamera(camera_index=settings['camera_index'])


@app.route('/')
def index():
    """Main page - authentication gate"""
    if 'authenticated' in session and session['authenticated']:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    """Dashboard - accessible after authentication"""
    if not session.get('authenticated'):
        return redirect(url_for('index'))
    
    username = session.get('username', 'User')
    login_time = session.get('login_time', datetime.now().isoformat())
    
    return render_template('dashboard.html', username=username, login_time=login_time)


@app.route('/enroll')
def enroll_page():
    """Enrollment page"""
    return render_template('enroll.html')


@app.route('/api/status')
def status():
    """Get system status"""
    return jsonify({
        'enrolled': storage.is_enrolled(),
        'locked_out': recognizer.is_locked_out(),
        'lockout_remaining': recognizer.get_lockout_remaining(),
        'tolerance': recognizer.tolerance,
        'num_encodings': len(recognizer.known_encodings)
    })


@app.route('/api/authenticate', methods=['POST'])
def authenticate():
    """Authenticate using face recognition from uploaded image"""
    try:
        data = request.json
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({'success': False, 'message': 'No image provided'}), 400
        
        # Check if enrolled
        if not storage.is_enrolled():
            return jsonify({'success': False, 'message': 'System not enrolled'}), 400
        
        # Check lockout
        if recognizer.is_locked_out():
            return jsonify({
                'success': False,
                'message': f'Too many failed attempts. Try again in {recognizer.get_lockout_remaining()}s',
                'locked_out': True,
                'lockout_remaining': recognizer.get_lockout_remaining()
            }), 429
        
        # Decode image
        image_bytes = base64.b64decode(image_data.split(',')[1])
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Process frame
        result = recognizer.process_frame(frame, check_liveness=settings.get('liveness_check_enabled', True))
        
        if result['owner_detected'] and result['liveness_passed']:
            # Success - create session
            session_id = secrets.token_urlsafe(32)
            session['authenticated'] = True
            session['session_id'] = session_id
            session['username'] = 'Owner'
            session['login_time'] = datetime.now().isoformat()
            
            recognizer.reset_failed_attempts()
            
            return jsonify({
                'success': True,
                'message': 'Authentication successful',
                'redirect': url_for('dashboard')
            })
        else:
            # Failed
            recognizer.record_failed_attempt()
            
            # Save intruder photo if enabled
            if settings.get('intruder_photo_enabled', True) and recognizer.failed_attempts >= 3:
                storage.save_intruder_photo(frame)
            
            return jsonify({
                'success': False,
                'message': 'Face not recognized',
                'failed_attempts': recognizer.failed_attempts
            }), 401
    
    except Exception as e:
        print(f"Authentication error: {e}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/authenticate_pin', methods=['POST'])
def authenticate_pin():
    """Authenticate using PIN"""
    try:
        data = request.json
        pin = data.get('pin')
        
        if not pin:
            return jsonify({'success': False, 'message': 'No PIN provided'}), 400
        
        # Check lockout
        if recognizer.is_locked_out():
            return jsonify({
                'success': False,
                'message': f'Too many failed attempts. Try again in {recognizer.get_lockout_remaining()}s',
                'locked_out': True
            }), 429
        
        # Verify PIN
        pin_hash = storage.load_pin_hash()
        if not pin_hash or not storage.verify_pin(pin, pin_hash):
            recognizer.record_failed_attempt()
            return jsonify({
                'success': False,
                'message': 'Incorrect PIN',
                'failed_attempts': recognizer.failed_attempts
            }), 401
        
        # Success
        session['authenticated'] = True
        session['username'] = 'Owner (PIN)'
        session['login_time'] = datetime.now().isoformat()
        
        recognizer.reset_failed_attempts()
        
        return jsonify({
            'success': True,
            'message': 'PIN authentication successful',
            'redirect': url_for('dashboard')
        })
    
    except Exception as e:
        print(f"PIN authentication error: {e}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/enroll', methods=['POST'])
def api_enroll():
    """Enroll user with face samples and PIN"""
    try:
        data = request.json
        images = data.get('images', [])
        pin = data.get('pin')
        
        if len(images) < 5:
            return jsonify({'success': False, 'message': 'Need at least 5 face samples'}), 400
        
        if not pin or not pin.isdigit() or len(pin) < 6 or len(pin) > 12:
            return jsonify({'success': False, 'message': 'PIN must be 6-12 digits'}), 400
        
        # Process images and extract encodings
        encodings = []
        for img_data in images:
            image_bytes = base64.b64decode(img_data.split(',')[1])
            nparr = np.frombuffer(image_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Get face encoding
            face_locations, face_encodings = recognizer.detect_faces(frame, scale=0.5)
            
            if len(face_encodings) != 1:
                continue
            
            encodings.append(face_encodings[0])
        
        if len(encodings) < 5:
            return jsonify({'success': False, 'message': 'Could not extract enough valid face samples'}), 400
        
        # Save enrollment
        if not storage.save_encodings(encodings):
            return jsonify({'success': False, 'message': 'Failed to save face encodings'}), 500
        
        if not storage.save_pin(pin):
            return jsonify({'success': False, 'message': 'Failed to save PIN'}), 500
        
        # Reload encodings
        recognizer.set_known_encodings(encodings)
        
        return jsonify({
            'success': True,
            'message': f'Enrollment successful with {len(encodings)} samples'
        })
    
    except Exception as e:
        print(f"Enrollment error: {e}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/logout', methods=['POST'])
def logout():
    """Logout user"""
    session.clear()
    return jsonify({'success': True, 'redirect': url_for('index')})


@app.route('/video_feed')
def video_feed():
    """Video streaming route"""
    def generate():
        camera = web_camera.get_camera()
        
        while True:
            success, frame = camera.read()
            if not success:
                break
            
            # Encode frame
            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')


if __name__ == '__main__':
    # Create templates directory if not exists
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    print("=" * 60)
    print("FaceLock Web Application")
    print("=" * 60)
    print(f"Enrolled: {storage.is_enrolled()}")
    print(f"Face encodings loaded: {len(recognizer.known_encodings)}")
    print(f"Tolerance: {recognizer.tolerance}")
    print(f"Camera index: {settings['camera_index']}")
    print("=" * 60)
    print("\nStarting web server...")
    print("Access the application at: http://localhost:5000")
    print("Share on your network at: http://<your-ip>:5000")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
