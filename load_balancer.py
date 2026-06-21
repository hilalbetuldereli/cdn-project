import requests
import threading
from flask import Flask, jsonify, request

app = Flask(__name__)

# State lock for thread-safety
lb_lock = threading.Lock()

# Configuration
config = {
    "edges": ["http://localhost:5001", "http://localhost:5002"],
    "strategy": "round_robin"  # round_robin or least_loaded
}

# Metrics
stats = {
    "total_requests": 0,
    "routed_counts": {
        "http://localhost:5001": 0,
        "http://localhost:5002": 0
    }
}

# Pointer for Round Robin routing
rr_index = 0

def get_next_edge_round_robin():
    global rr_index
    edges = config["edges"]
    selected = edges[rr_index]
    rr_index = (rr_index + 1) % len(edges)
    return selected

def get_next_edge_least_loaded():
    edges = config["edges"]
    least_loaded_edge = edges[0]
    min_load = float('inf')

    for edge in edges:
        try:
            # Query the edge server's stats with a short timeout
            response = requests.get(f"{edge}/stats", timeout=0.1)
            if response.status_code == 200:
                load = response.json().get("active_requests", 0)
                if load < min_load:
                    min_load = load
                    least_loaded_edge = edge
        except Exception:
            # If the server is unreachable or times out, treat load as high,
            # or fallback to first available
            print(f"[LB WARNING] Failed to get stats from {edge}. Treating as high load.")
            pass

    return least_loaded_edge

def route_request():
    with lb_lock:
        strategy = config["strategy"]
        if strategy == "least_loaded":
            return get_next_edge_least_loaded()
        else:
            return get_next_edge_round_robin()

@app.route('/content/<filename>')
def serve_content(filename):
    global stats
    
    # Choose edge server
    selected_edge = route_request()
    
    # Track stats
    with lb_lock:
        stats["total_requests"] += 1
        stats["routed_counts"][selected_edge] = stats["routed_counts"].get(selected_edge, 0) + 1

    print(f"[LB] Routing request for '{filename}' to {selected_edge} using strategy: {config['strategy']}")

    # Forward the request to the selected edge server
    try:
        edge_url = f"{selected_edge}/content/{filename}"
        response = requests.get(edge_url)
        return response.text, response.status_code
    except Exception as e:
        return f"Error routing to Edge server: {str(e)}", 502

@app.route('/stats')
def get_stats():
    with lb_lock:
        return jsonify({
            "strategy": config["strategy"],
            "edges": config["edges"],
            "total_requests": stats["total_requests"],
            "routed_counts": stats["routed_counts"]
        })

@app.route('/config', methods=['POST'])
def change_config():
    with lb_lock:
        data = request.get_json() or {}
        if "strategy" in data:
            strategy = data["strategy"].lower()
            if strategy in ["round_robin", "least_loaded"]:
                config["strategy"] = strategy
                print(f"[LB] Switched load balancing strategy to: {strategy}")
            else:
                return jsonify({"status": "error", "message": "Invalid strategy. Must be round_robin or least_loaded"}), 400
        return jsonify({"status": "success", "config": config})

if __name__ == '__main__':
    print("Starting Load Balancer on port 8000...")
    app.run(host='0.0.0.0', port=8000, threaded=True)
