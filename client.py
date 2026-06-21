import time
import random
import requests
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configs
ORIGIN_URL = "http://localhost:5050"
LB_URL = "http://localhost:8000"
EDGE1_URL = "http://localhost:5001"
EDGE2_URL = "http://localhost:5002"

FILES = ['video.mp4', 'image.jpg', 'doc.pdf', 'index.html', 'style.css']
# Realistic traffic skew: video.mp4 requested most often, style.css least often.
WEIGHTS = [0.50, 0.25, 0.13, 0.08, 0.04]

NUM_REQUESTS = 200
CONCURRENCY = 15

# Ensure results folder exists
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
os.makedirs(RESULTS_DIR, exist_ok=True)

def reconfigure_edges(policy, capacity=2):
    """Dynamically reconfigures the edge servers to use the specified policy and capacity."""
    payload = {"policy": policy, "capacity": capacity}
    try:
        r1 = requests.post(f"{EDGE1_URL}/config", json=payload, timeout=2)
        r2 = requests.post(f"{EDGE2_URL}/config", json=payload, timeout=2)
        if r1.status_code == 200 and r2.status_code == 200:
            print(f"[Client] Configured Edge servers to use policy: {policy.upper()} (capacity={capacity})")
            return True
    except Exception as e:
        print(f"[Client Error] Failed to reconfigure edge servers: {e}")
    return False

def reset_edge_stats():
    """Resets the statistics of the Edge servers."""
    try:
        r1 = requests.post(f"{EDGE1_URL}/reset", timeout=2)
        r2 = requests.post(f"{EDGE2_URL}/reset", timeout=2)
        if r1.status_code == 200 and r2.status_code == 200:
            return True
    except Exception as e:
        print(f"[Client Error] Failed to reset edge stats: {e}")
    return False

def make_request(base_url, filename):
    """Sends a single GET request and returns its latency."""
    url = f"{base_url}/content/{filename}"
    start = time.time()
    try:
        res = requests.get(url, timeout=5)
        latency = (time.time() - start) * 1000 # convert to ms
        return latency, res.status_code == 200
    except Exception:
        return (time.time() - start) * 1000, False

def run_test_suite(base_url, request_sequence, label):
    """Runs a batch of requests in parallel, measuring metrics."""
    print(f"\n--- Running Test Run: {label} ({len(request_sequence)} requests) ---")
    
    latencies = []
    success_count = 0
    start_time = time.time()

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = {executor.submit(make_request, base_url, fn): fn for fn in request_sequence}
        for future in as_completed(futures):
            latency, success = future.result()
            latencies.append(latency)
            if success:
                success_count += 1

    total_time = time.time() - start_time
    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    throughput = len(request_sequence) / total_time

    print(f"[{label}] Completed in {total_time:.2f}s")
    print(f"[{label}] Avg Latency: {avg_latency:.2f} ms")
    print(f"[{label}] Throughput: {throughput:.2f} req/sec")
    print(f"[{label}] Success Rate: {success_count}/{len(request_sequence)}")

    return {
        "avg_latency_ms": avg_latency,
        "throughput_req_sec": throughput,
        "success_rate": success_count / len(request_sequence)
    }

def get_edge_hit_ratio():
    """Queries edge servers to compute overall hit ratio."""
    try:
        stats1 = requests.get(f"{EDGE1_URL}/stats", timeout=1).json()
        stats2 = requests.get(f"{EDGE2_URL}/stats", timeout=1).json()
        
        total_hits = stats1["hits"] + stats2["hits"]
        total_misses = stats1["misses"] + stats2["misses"]
        total_reqs = total_hits + total_misses
        
        hit_ratio = (total_hits / total_reqs) * 100 if total_reqs > 0 else 0
        return hit_ratio, total_hits, total_misses
    except Exception as e:
        print(f"[Client Warning] Could not retrieve edge server stats: {e}")
        return 0, 0, 0

def main():
    print("Pre-generating random request sequence based on Zipf-like popularity...")
    # Seed for reproducibility across policy runs, but we can keep it random or fixed.
    random.seed(42)
    request_sequence = random.choices(FILES, weights=WEIGHTS, k=NUM_REQUESTS)

    # Verify origin is up
    try:
        requests.get(f"{ORIGIN_URL}/stats", timeout=1)
    except Exception:
        print("[CRITICAL] Origin Server is not running! Start origin_server.py on port 5050 first.")
        return

    results = {}

    # Test Case 1: CDN-less (Direct to Origin)
    try:
        cdn_off_results = run_test_suite(ORIGIN_URL, request_sequence, "CDN-less (Direct to Origin)")
        results["cdn_off"] = {
            **cdn_off_results,
            "hit_ratio": 0.0
        }
    except Exception as e:
        print(f"[Error] CDN-less test failed: {e}")

    # Policies to test
    policies = ["fifo", "lru", "popularity"]

    for policy in policies:
        # Reconfigure edge servers to use this policy
        if not reconfigure_edges(policy, capacity=2):
            print(f"[Warning] Skipping {policy.upper()} test because edge configuration failed.")
            continue
        
        # Warm-up phase: run a few requests to populate cache and settle popularity stats
        print(f"Warming up {policy.upper()} cache...")
        warmup_seq = random.choices(FILES, weights=WEIGHTS, k=20)
        with ThreadPoolExecutor(max_workers=5) as executor:
            list(executor.map(lambda fn: requests.get(f"{LB_URL}/content/{fn}"), warmup_seq))
        
        # Reset edge stats before actual test
        reset_edge_stats()
        
        # Run test
        try:
            cdn_on_results = run_test_suite(LB_URL, request_sequence, f"CDN-enabled ({policy.upper()} Cache)")
            hit_ratio, hits, misses = get_edge_hit_ratio()
            
            results[f"cdn_on_{policy}"] = {
                **cdn_on_results,
                "hit_ratio": hit_ratio,
                "hits": hits,
                "misses": misses
            }
            print(f"[{policy.upper()} Stats] Cache Hits: {hits}, Misses: {misses}, Hit Ratio: {hit_ratio:.2f}%")
        except Exception as e:
            print(f"[Error] Test for policy {policy} failed: {e}")

    # Save results
    results_path = os.path.join(RESULTS_DIR, 'cdn_results.json')
    with open(results_path, 'w') as f:
        json.dump(results, f, indent=4)
    print(f"\n[Client] Successfully saved simulation results to: {results_path}")

if __name__ == '__main__':
    main()
