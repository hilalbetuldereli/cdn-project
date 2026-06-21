import requests
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# Backend system endpoints
ORIGIN_URL = "http://localhost:5050"
LB_URL = "http://localhost:8000"
EDGE1_URL = "http://localhost:5001"
EDGE2_URL = "http://localhost:5002"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/stats')
def get_stats():
    """Aggregates status metrics from all parts of the CDN setup."""
    system_stats = {
        "origin": None,
        "edge1": None,
        "edge2": None,
        "load_balancer": None
    }

    # Helper function to fetch stats safely
    def fetch_stats(url):
        try:
            r = requests.get(f"{url}/stats", timeout=0.2)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        return None

    system_stats["origin"] = fetch_stats(ORIGIN_URL)
    system_stats["edge1"] = fetch_stats(EDGE1_URL)
    system_stats["edge2"] = fetch_stats(EDGE2_URL)
    system_stats["load_balancer"] = fetch_stats(LB_URL)

    return jsonify(system_stats)

@app.route('/api/config', methods=['POST'])
def update_config():
    """Allows updating routing strategies or cache policies from the UI."""
    data = request.get_json() or {}
    success = True
    
    # 1. Update Load Balancer Strategy
    if "strategy" in data:
        try:
            r = requests.post(f"{LB_URL}/config", json={"strategy": data["strategy"]}, timeout=0.5)
            if r.status_code != 200:
                success = False
        except Exception:
            success = False

    # 2. Update Edge Caching Policy/Capacity
    if "policy" in data or "capacity" in data:
        payload = {}
        if "policy" in data:
            payload["policy"] = data["policy"]
        if "capacity" in data:
            payload["capacity"] = data["capacity"]
            
        # Update both edges
        for edge_url in [EDGE1_URL, EDGE2_URL]:
            try:
                r = requests.post(f"{edge_url}/config", json=payload, timeout=0.5)
                if r.status_code != 200:
                    success = False
            except Exception:
                success = False

    if success:
        return jsonify({"status": "success", "message": "System reconfigured successfully."})
    else:
        return jsonify({"status": "error", "message": "Failed to update configuration on some nodes."}), 500

@app.route('/api/reset', methods=['POST'])
def reset_all_stats():
    """Triggers stats reset on both edge servers."""
    success = True
    for edge_url in [EDGE1_URL, EDGE2_URL]:
        try:
            r = requests.post(f"{edge_url}/reset", timeout=0.5)
            if r.status_code != 200:
                success = False
        except Exception:
            success = False

    if success:
        return jsonify({"status": "success", "message": "All stats reset successfully."})
    else:
        return jsonify({"status": "error", "message": "Failed to reset stats on some edge servers."}), 500

@app.route('/api/traffic', methods=['POST'])
def trigger_traffic():
    """Generates 50 concurrent requests to the load balancer to simulate user activity."""
    import random
    import threading
    import time
    
    def simulate_background_traffic():
        files = ['video.mp4', 'image.jpg', 'doc.pdf', 'index.html', 'style.css']
        weights = [0.50, 0.25, 0.13, 0.08, 0.04]
        for _ in range(50):
            fn = random.choices(files, weights=weights)[0]
            try:
                requests.get(f"{LB_URL}/content/{fn}", timeout=1)
            except:
                pass
            time.sleep(0.02) # small delay to stagger requests

    threading.Thread(target=simulate_background_traffic).start()
    return jsonify({"status": "success", "message": "Background traffic simulation started."})

if __name__ == '__main__':
    print("Starting Dashboard app on port 8080...")
    app.run(host='0.0.0.0', port=8080, debug=True)
