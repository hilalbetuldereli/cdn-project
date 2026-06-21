import argparse
import time
import requests
import threading
from flask import Flask, jsonify, request

from cache.fifo_cache import FIFOCache
from cache.lru_cache import LRUCache
from cache.popularity_cache import PopularityCache

app = Flask(__name__)

# State variables (protected by lock)
state_lock = threading.Lock()
cache_instance = None
active_requests = 0

stats = {
    "total_requests": 0,
    "hits": 0,
    "misses": 0,
    "evictions": 0,
    "evicted_keys": []
}

# Configuration
config = {
    "port": 5001,
    "origin_url": "http://localhost:5050",
    "policy": "lru",
    "capacity": 2,
    "latency": 0.010 # 10ms simulated edge-to-client delay
}

def init_cache():
    global cache_instance
    policy = config["policy"].lower()
    capacity = config["capacity"]
    if policy == "fifo":
        cache_instance = FIFOCache(capacity)
    elif policy == "popularity":
        cache_instance = PopularityCache(capacity)
    else:
        cache_instance = LRUCache(capacity)
    print(f"Initialized {policy.upper()} cache with capacity {capacity}")

@app.route('/content/<filename>')
def get_content(filename):
    global active_requests
    
    with state_lock:
        active_requests += 1
        stats["total_requests"] += 1

    try:
        # Simulate local connection / caching read latency (10ms)
        time.sleep(config["latency"])

        # Check Cache
        with state_lock:
            cached_data = cache_instance.get(filename)

        if cached_data is not None:
            # Cache Hit!
            with state_lock:
                stats["hits"] += 1
            print(f"[HIT] {filename} served from cache.")
            return cached_data

        # Cache Miss!
        with state_lock:
            stats["misses"] += 1
        print(f"[MISS] {filename} not in cache. Fetching from Origin...")

        # Fetch from Origin (this request incurs Origin's 200ms latency)
        origin_url = f"{config['origin_url']}/content/{filename}"
        response = requests.get(origin_url)
        
        if response.status_code == 200:
            content = response.text
            # Store in cache
            with state_lock:
                evicted = cache_instance.put(filename, content)
                if evicted is not None:
                    stats["evictions"] += 1
                    # If evicted is the key itself, it means it was rejected (popularity cache admission control)
                    if evicted == filename:
                        print(f"[ADMISSION REJECTED] {filename} not popular enough to cache.")
                    else:
                        stats["evicted_keys"].append(evicted)
                        print(f"[EVICTED] {evicted} from cache to make room for {filename}.")
            return content
        else:
            return "File Not Found on Origin", 404

    finally:
        with state_lock:
            active_requests -= 1

@app.route('/stats')
def get_stats():
    with state_lock:
        cache_status = cache_instance.get_status()
        res = {
            "port": config["port"],
            "policy": config["policy"],
            "capacity": config["capacity"],
            "total_requests": stats["total_requests"],
            "hits": stats["hits"],
            "misses": stats["misses"],
            "evictions": stats["evictions"],
            "evicted_keys": stats["evicted_keys"],
            "active_requests": active_requests,
            "cache_state": cache_status
        }
        return jsonify(res)

@app.route('/config', methods=['POST'])
def change_config():
    with state_lock:
        data = request.get_json() or {}
        if "policy" in data:
            config["policy"] = data["policy"]
        if "capacity" in data:
            config["capacity"] = int(data["capacity"])
        if "latency" in data:
            config["latency"] = float(data["latency"])
        
        # Re-initialize cache with new settings (clears old cache state)
        init_cache()
        
        return jsonify({"status": "success", "config": config})

@app.route('/reset', methods=['POST'])
def reset_stats():
    with state_lock:
        stats["total_requests"] = 0
        stats["hits"] = 0
        stats["misses"] = 0
        stats["evictions"] = 0
        stats["evicted_keys"] = []
        return jsonify({"status": "success", "message": "Stats reset successfully."})

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="CDN Edge Server")
    parser.add_argument("--port", type=int, default=5001, help="Port to run on")
    parser.add_argument("--policy", type=str, default="lru", help="Eviction policy: lru, fifo, popularity")
    parser.add_argument("--capacity", type=int, default=2, help="Cache capacity")
    parser.add_argument("--origin", type=str, default="http://localhost:5050", help="Origin server URL")
    args = parser.parse_args()

    config["port"] = args.port
    config["policy"] = args.policy
    config["capacity"] = args.capacity
    config["origin_url"] = args.origin

    init_cache()
    
    print(f"Starting Edge Server on port {config['port']}...")
    app.run(host='0.0.0.0', port=config["port"], threaded=True)
