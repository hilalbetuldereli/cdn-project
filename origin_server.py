import os
import time
from flask import Flask, send_from_directory, jsonify

app = Flask(__name__)
CONTENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content')

# Metrics tracked on the Origin Server
stats = {
    "total_requests": 0,
    "bytes_sent": 0
}

@app.route('/content/<filename>')
def serve_content(filename):
    stats["total_requests"] += 1

    # Simulate network latency to origin (200ms sleep)
    time.sleep(0.200)

    file_path = os.path.join(CONTENT_DIR, filename)
    if os.path.exists(file_path):
        size = os.path.getsize(file_path)
        stats["bytes_sent"] += size
        return send_from_directory(CONTENT_DIR, filename)
    else:
        return "File Not Found", 404

@app.route('/stats')
def get_stats():
    return jsonify(stats)

if __name__ == '__main__':
    # Run origin server on port 5050
    print("Starting Origin Server on port 5050...")
    app.run(host='0.0.0.0', port=5050, threaded=True)
