# FaceLock Web Application

A web-based face recognition authentication system that you can share with others.

## Features

- 🌐 **Web-Based Access** - Access from any device with a camera and browser
- 🔐 **Face Authentication** - Login using face recognition
- 📱 **Mobile Compatible** - Works on smartphones and tablets
- 🔑 **PIN Fallback** - Alternative authentication method
- 📊 **Dashboard** - Secure dashboard after authentication
- 🎯 **Easy Enrollment** - Simple 3-step enrollment process
- 🌍 **Network Sharing** - Share on your local network

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Web Application

```bash
python web_app.py
```

The server will start at:
- **Local access**: http://localhost:5000
- **Network access**: http://<your-ip>:5000

### 3. Access from Other Devices

1. Find your computer's IP address:
   ```bash
   # Windows
   ipconfig
   
   # Look for "IPv4 Address" (e.g., 192.168.1.100)
   ```

2. On other devices, open browser and go to:
   ```
   http://192.168.1.100:5000
   ```
   (Replace with your actual IP address)

## Usage Guide

### First Time Setup - Enrollment

1. Navigate to http://localhost:5000
2. Click "New user? Enroll now"
3. Follow the enrollment process:
   - **Step 1**: Capture 10 face samples (follow on-screen prompts)
   - **Step 2**: Set a 6-12 digit PIN
   - **Step 3**: Complete enrollment

### Authentication

#### Option 1: Face Recognition
1. Position your face in the camera view
2. Click "Authenticate with Face"
3. Wait for verification (2-3 seconds)
4. Access granted if face is recognized

#### Option 2: PIN
1. Enter your 6-12 digit PIN
2. Click "Authenticate with PIN"
3. Access granted if PIN is correct

### Dashboard

After successful authentication:
- View session information
- See authentication status
- Access secure content
- Logout when done

## API Endpoints

### GET /
Main authentication page

### GET /dashboard
Protected dashboard (requires authentication)

### GET /enroll
Enrollment page for new users

### GET /api/status
Get system status (enrolled, locked out, etc.)

### POST /api/authenticate
Authenticate using face recognition
```json
{
  "image": "base64_encoded_image"
}
```

### POST /api/authenticate_pin
Authenticate using PIN
```json
{
  "pin": "123456"
}
```

### POST /api/enroll
Enroll new user
```json
{
  "images": ["base64_image1", "base64_image2", ...],
  "pin": "123456"
}
```

### POST /api/logout
Logout current user

## Security Features

✅ **Face Recognition** - 128-d face encodings using dlib  
✅ **Liveness Detection** - Anti-spoofing measures  
✅ **Encrypted Storage** - Face data encrypted at rest  
✅ **Session Management** - Secure session tokens  
✅ **Progressive Lockout** - Protection against brute force  
✅ **Intruder Logging** - Captures failed authentication attempts  
✅ **Local Processing** - No data sent to external servers  

## Configuration

Edit settings in `storage.py` or through the settings interface:

- **tolerance**: Face matching strictness (0.3-0.7, lower = stricter)
- **camera_index**: Camera device to use (0 = built-in)
- **liveness_check_enabled**: Enable/disable anti-spoofing
- **intruder_photo_enabled**: Enable/disable intruder logging

## Network Sharing Tips

### Local Network (Same WiFi)
1. Run the web app
2. Find your IP address
3. Share the URL: `http://YOUR_IP:5000`
4. Others on same network can access

### Public Sharing (Advanced)
⚠️ **Security Warning**: Only for trusted environments

**Option 1: ngrok (Recommended)**
```bash
# Install ngrok
# Download from: https://ngrok.com/

# Run ngrok
ngrok http 5000

# Share the generated URL (e.g., https://abc123.ngrok.io)
```

**Option 2: Port Forwarding**
1. Configure router port forwarding (port 5000)
2. Use your public IP address
3. ⚠️ Security risk - not recommended

**Option 3: Deploy to Cloud**
- Deploy to Heroku, AWS, Azure, or Google Cloud
- Use HTTPS for secure communication
- Requires additional configuration

## Mobile Access

The web app is fully responsive and works on:
- 📱 iOS (Safari, Chrome)
- 🤖 Android (Chrome, Firefox)
- 💻 Desktop browsers (Chrome, Firefox, Edge, Safari)

**Requirements:**
- Camera access permission
- Modern browser with WebRTC support
- Stable internet connection (for network access)

## Troubleshooting

### "Could not access camera"
- Grant camera permissions in browser
- Check if another app is using the camera
- Try a different browser

### "System not enrolled"
- Complete the enrollment process first
- Visit /enroll to set up your face

### "Too many failed attempts"
- Wait for the lockout timer to expire
- Use PIN authentication instead

### "Cannot access from other devices"
- Ensure firewall allows port 5000
- Check that devices are on same network
- Verify IP address is correct
- Try running with admin/sudo privileges

### "Authentication not working"
- Ensure good lighting conditions
- Position face clearly in frame
- Try adjusting tolerance in settings
- Re-enroll if appearance has changed significantly

## Browser Compatibility

| Browser | Desktop | Mobile |
|---------|---------|--------|
| Chrome  | ✅ | ✅ |
| Firefox | ✅ | ✅ |
| Safari  | ✅ | ✅ |
| Edge    | ✅ | ✅ |

## Production Deployment

For production use:

1. **Use HTTPS**: Required for camera access on remote connections
   ```python
   # Add SSL certificate
   app.run(host='0.0.0.0', port=5000, 
           ssl_context=('cert.pem', 'key.pem'))
   ```

2. **Change Secret Key**: Use a secure random key
   ```python
   app.secret_key = secrets.token_hex(32)
   ```

3. **Use Production Server**: Replace Flask dev server
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 web_app:app
   ```

4. **Enable CORS properly**: Configure allowed origins
   ```python
   CORS(app, origins=['https://yourdomain.com'])
   ```

5. **Add Rate Limiting**: Protect against abuse
   ```bash
   pip install flask-limiter
   ```

## License

MIT License - See LICENSE file for details

## Security Notice

⚠️ **Important**: This is an educational/demonstration project. For production use:
- Always use HTTPS
- Implement proper authentication middleware
- Add rate limiting
- Regular security audits
- Keep dependencies updated
- Use strong session management

## Support

For issues or questions:
- Check the main README.md
- Review troubleshooting section
- Test on local network first before remote sharing

---

**Enjoy using FaceLock Web! 🔐**
