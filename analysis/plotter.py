import json
import os
import matplotlib.pyplot as plt

def main():
    # Set paths
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    results_path = os.path.join(project_root, 'results', 'cdn_results.json')
    output_path = os.path.join(project_root, 'results', 'cdn_performance_comparison.png')

    if not os.path.exists(results_path):
        print(f"[Plotter Error] Results file not found at: {results_path}")
        print("Please run client.py first to generate the simulation results.")
        return

    # Load metrics from JSON
    with open(results_path, 'r') as f:
        data = json.load(f)

    # Categories to extract
    categories = {
        "cdn_off": "CDN Off\n(Direct)",
        "cdn_on_fifo": "CDN On\n(FIFO)",
        "cdn_on_lru": "CDN On\n(LRU)",
        "cdn_on_popularity": "CDN On\n(Popularity)"
    }

    labels = []
    latencies = []
    hit_ratios = []
    throughputs = []

    for key, label in categories.items():
        if key in data:
            labels.append(label)
            latencies.append(data[key].get("avg_latency_ms", 0))
            hit_ratios.append(data[key].get("hit_ratio", 0))
            throughputs.append(data[key].get("throughput_req_sec", 0))

    # Set up matplotlib style for a premium, clean look
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
    fig, axs = plt.subplots(1, 3, figsize=(15, 5))
    fig.suptitle('CDN Simulation Performance Analysis', fontsize=16, fontweight='bold', y=1.02)

    # Colors for the bar charts
    colors = ['#E06666', '#6FA8DC', '#8E7CC3', '#93C47D']

    # 1. Average Latency Chart
    axs[0].bar(labels, latencies, color=colors, edgecolor='none', width=0.6)
    axs[0].set_title('Average Latency (Lower is Better)', fontsize=12, fontweight='bold', pad=10)
    axs[0].set_ylabel('Latency (ms)', fontsize=10)
    for i, v in enumerate(latencies):
        axs[0].text(i, v + (max(latencies) * 0.01), f"{v:.1f} ms", ha='center', fontweight='bold', fontsize=9)

    # 2. Cache Hit Ratio Chart
    axs[1].bar(labels[1:], hit_ratios[1:], color=colors[1:], edgecolor='none', width=0.5)
    axs[1].set_title('Cache Hit Ratio (Higher is Better)', fontsize=12, fontweight='bold', pad=10)
    axs[1].set_ylabel('Hit Ratio (%)', fontsize=10)
    axs[1].set_ylim(0, 100)
    for i, v in enumerate(hit_ratios[1:]):
        axs[1].text(i, v + 2, f"{v:.1f}%", ha='center', fontweight='bold', fontsize=9)

    # 3. Throughput Chart
    axs[2].bar(labels, throughputs, color=colors, edgecolor='none', width=0.6)
    axs[2].set_title('Throughput (Higher is Better)', fontsize=12, fontweight='bold', pad=10)
    axs[2].set_ylabel('Throughput (req/sec)', fontsize=10)
    for i, v in enumerate(throughputs):
        axs[2].text(i, v + (max(throughputs) * 0.01), f"{v:.1f} r/s", ha='center', fontweight='bold', fontsize=9)

    # Clean up layout
    plt.tight_layout()
    
    # Save the figure
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"[Plotter] Successfully generated and saved chart to: {output_path}")

if __name__ == '__main__':
    main()
