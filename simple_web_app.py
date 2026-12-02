"""
FaceLock Web Application - Simplified Demo Version
This version demonstrates the UI without face recognition (install face_recognition for full features)
"""

from flask import Flask, render_template, Response, jsonify, request, session, redirect, url_for
from flask_cors import CORS
import secrets
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
CORS(app)

# Demo mode flag
DEMO_MODE = True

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
        'enrolled': True,
        'locked_out': False,
        'lockout_remaining': 0,
        'tolerance': 0.5,
        'num_encodings': 10,
        'demo_mode': DEMO_MODE,
        'message': 'Demo Mode: Face recognition requires face_recognition package. Install it with: pip install face_recognition'
    })


@app.route('/api/authenticate', methods=['POST'])
def authenticate():
    """Authenticate using face recognition (demo)"""
    try:
        data = request.json
        
        if DEMO_MODE:
            # Demo mode - always succeed for demonstration
            session['authenticated'] = True
            session['session_id'] = secrets.token_urlsafe(32)
            session['username'] = 'Demo User'
            session['login_time'] = datetime.now().isoformat()
            
            return jsonify({
                'success': True,
                'message': 'Demo authentication successful! Install face_recognition for real face recognition.',
                'redirect': url_for('dashboard'),
                'demo_mode': True
            })
        
        return jsonify({
            'success': False, 
            'message': 'Face recognition not available. Please install: pip install face_recognition'
        }), 500
    
    except Exception as e:
        print(f"Authentication error: {e}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/authenticate_pin', methods=['POST'])
def authenticate_pin():
    """Authenticate using PIN (demo)"""
    try:
        data = request.json
        pin = data.get('pin')
        
        if not pin:
            return jsonify({'success': False, 'message': 'No PIN provided'}), 400
        
        if DEMO_MODE:
            # Demo mode - accept any 6+ digit PIN
            if len(pin) >= 6 and pin.isdigit():
                session['authenticated'] = True
                session['username'] = 'Demo User (PIN)'
                session['login_time'] = datetime.now().isoformat()
                
                return jsonify({
                    'success': True,
                    'message': 'Demo PIN authentication successful!',
                    'redirect': url_for('dashboard'),
                    'demo_mode': True
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'PIN must be at least 6 digits',
                }), 401
        
        return jsonify({
            'success': False,
            'message': 'Full authentication not available'
        }), 500
    
    except Exception as e:
        print(f"PIN authentication error: {e}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/enroll', methods=['POST'])
def api_enroll():
    """Enroll user (demo)"""
    try:
        if DEMO_MODE:
            return jsonify({
                'success': True,
                'message': 'Demo enrollment successful! For real enrollment, install face_recognition package.',
                'demo_mode': True
            })
        
        return jsonify({
            'success': False,
            'message': 'Enrollment not available. Install face_recognition package.'
        }), 500
    
    except Exception as e:
        print(f"Enrollment error: {e}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/logout', methods=['POST'])
def logout():
    """Logout user"""
    session.clear()
    return jsonify({'success': True, 'redirect': url_for('index')})


if __name__ == '__main__':
    # Create templates directory if not exists
    os.makedirs('templates', exist_ok=True)
    
    print("=" * 60)
    print("FaceLock Web Application - DEMO MODE")
    print("=" * 60)
    print("⚠️  Running in DEMO mode")
    print("⚠️  Face recognition features are simulated")
    print("")
    print("To enable full features, install:")
    print("  pip install face_recognition dlib")
    print("")
    print("=" * 60)
    print("\nStarting web server...")
    print("Access the application at: http://localhost:5000")
    print("Share on your network at: http://<your-ip>:5000")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
