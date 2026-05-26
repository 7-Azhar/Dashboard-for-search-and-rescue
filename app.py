from flask import Flask, render_template, Response, request, jsonify
import cv2
import numpy as np
import time

app = Flask(__name__)

# Global state: accumulate last 20 detections across frames
detections_history = []

def gen_frames():
    """MJPEG stream generator - dummy frames for testing."""
    frame_counter = 0
    while True:
        frame_counter += 1
        # Create colored test frame (640x480)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(frame, f"AirSim Frame #{frame_counter}", (50, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.rectangle(frame, (100, 100), (200, 200), (0, 0, 255), 2)  # fake bbox
        
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/detections', methods=['POST'])
def detections():
    global detections_history
    data = request.get_json()
    
    # Add each detection from this frame to history
    for det in data.get('detections', []):
        detections_history.append({
            'timestamp': data['timestamp'],
            'lat': data['lat'],
            'lon': data['lon'],
            'det': det
        })
    
    # Keep only last 20 detections
    detections_history = detections_history[-20:]
    
    return jsonify({"status": "ok", "total_history": len(detections_history)})

@app.route('/live', methods=['GET'])
def live():
    global detections_history
    if not detections_history:
        return jsonify({
            "timestamp": None,
            "lat": None,
            "lon": None,
            "num_detections": 0,
            "detections": []
        })
    
    latest = detections_history[-1]
    recent_dets = [h['det'] for h in detections_history[-10:]]
    
    return jsonify({
        "timestamp": latest['timestamp'],
        "lat": latest['lat'],
        "lon": latest['lon'],
        "num_detections": len(recent_dets),
        "detections": recent_dets
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
