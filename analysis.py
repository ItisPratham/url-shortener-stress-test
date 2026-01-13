import re
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import numpy as np

# Configuration
LOG_FILE = 'stress_test.log'
OUTPUT_REPORT = 'stress_test_analysis_report.txt'

def parse_log_file(log_file):
    """Parse the stress test log file and extract metrics."""
    
    post_requests = []
    get_requests = []
    
    with open(log_file, 'r') as f:
        for line in f:
            # Parse POST requests
            if 'POST response for' in line:
                match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}).*status=(\d+)', line)
                if match:
                    timestamp = datetime.strptime(match.group(1), '%Y-%m-%d %H:%M:%S,%f')
                    status = int(match.group(2))
                    success = status == 200
                    post_requests.append({
                        'timestamp': timestamp,
                        'status': status,
                        'success': success
                    })
            
            # Parse GET requests
            elif 'Success GET' in line or 'Failed GET' in line:
                success = 'Success GET' in line
                
                if success:
                    match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}).*status: (\d+).*time: ([\d.]+)s', line)
                    if match:
                        timestamp = datetime.strptime(match.group(1), '%Y-%m-%d %H:%M:%S,%f')
                        status = int(match.group(2))
                        duration = float(match.group(3))
                        get_requests.append({
                            'timestamp': timestamp,
                            'status': status,
                            'duration': duration,
                            'success': True
                        })
                else:
                    match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3})', line)
                    if match:
                        timestamp = datetime.strptime(match.group(1), '%Y-%m-%d %H:%M:%S,%f')
                        get_requests.append({
                            'timestamp': timestamp,
                            'status': 0,
                            'duration': None,
                            'success': False
                        })
    
    return pd.DataFrame(post_requests), pd.DataFrame(get_requests)

def calculate_statistics(df, request_type):
    """Calculate statistics for requests."""
    
    if df.empty:
        return None
    
    total = len(df)
    successful = df['success'].sum()
    failed = total - successful
    success_rate = (successful / total * 100) if total > 0 else 0
    
    stats = {
        'request_type': request_type,
        'total_requests': total,
        'successful': successful,
        'failed': failed,
        'success_rate': success_rate,
        'failure_rate': 100 - success_rate
    }
    
    # Calculate duration statistics for successful requests
    if request_type == 'GET' and 'duration' in df.columns:
        successful_df = df[df['success'] == True]
        if not successful_df.empty and successful_df['duration'].notna().any():
            stats['avg_duration'] = successful_df['duration'].mean()
            stats['min_duration'] = successful_df['duration'].min()
            stats['max_duration'] = successful_df['duration'].max()
            stats['median_duration'] = successful_df['duration'].median()
            stats['p95_duration'] = successful_df['duration'].quantile(0.95)
            stats['p99_duration'] = successful_df['duration'].quantile(0.99)
    
    # Calculate throughput (requests per second)
    if len(df) > 1:
        time_span = (df['timestamp'].max() - df['timestamp'].min()).total_seconds()
        stats['throughput_rps'] = total / time_span if time_span > 0 else 0
        stats['duration_seconds'] = time_span
    
    return stats

def generate_report(post_stats, get_stats, output_file):
    """Generate a comprehensive analysis report."""
    
    with open(output_file, 'w') as f:
        f.write("=" * 80 + "\n")
        f.write("STRESS TEST ANALYSIS REPORT\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # POST Request Statistics
        if post_stats:
            f.write("-" * 80 + "\n")
            f.write("POST REQUEST STATISTICS (URL Shortening)\n")
            f.write("-" * 80 + "\n")
            f.write(f"Total Requests:        {post_stats['total_requests']:,}\n")
            f.write(f"Successful:            {post_stats['successful']:,}\n")
            f.write(f"Failed:                {post_stats['failed']:,}\n")
            f.write(f"Success Rate:          {post_stats['success_rate']:.2f}%\n")
            f.write(f"Failure Rate:          {post_stats['failure_rate']:.2f}%\n")
            if 'throughput_rps' in post_stats:
                f.write(f"Throughput:            {post_stats['throughput_rps']:.2f} requests/second\n")
                f.write(f"Total Duration:        {post_stats['duration_seconds']:.2f} seconds\n")
            f.write("\n")
        
        # GET Request Statistics
        if get_stats:
            f.write("-" * 80 + "\n")
            f.write("GET REQUEST STATISTICS (URL Redirection)\n")
            f.write("-" * 80 + "\n")
            f.write(f"Total Requests:        {get_stats['total_requests']:,}\n")
            f.write(f"Successful:            {get_stats['successful']:,}\n")
            f.write(f"Failed:                {get_stats['failed']:,}\n")
            f.write(f"Success Rate:          {get_stats['success_rate']:.2f}%\n")
            f.write(f"Failure Rate:          {get_stats['failure_rate']:.2f}%\n")
            if 'throughput_rps' in get_stats:
                f.write(f"Throughput:            {get_stats['throughput_rps']:.2f} requests/second\n")
                f.write(f"Total Duration:        {get_stats['duration_seconds']:.2f} seconds\n")
            
            if 'avg_duration' in get_stats:
                f.write("\nResponse Time Statistics:\n")
                f.write(f"  Average:             {get_stats['avg_duration']:.4f} seconds\n")
                f.write(f"  Median:              {get_stats['median_duration']:.4f} seconds\n")
                f.write(f"  Min:                 {get_stats['min_duration']:.4f} seconds\n")
                f.write(f"  Max:                 {get_stats['max_duration']:.4f} seconds\n")
                f.write(f"  95th Percentile:     {get_stats['p95_duration']:.4f} seconds\n")
                f.write(f"  99th Percentile:     {get_stats['p99_duration']:.4f} seconds\n")
            f.write("\n")
        
        # Combined Statistics
        if post_stats and get_stats:
            f.write("-" * 80 + "\n")
            f.write("COMBINED STATISTICS\n")
            f.write("-" * 80 + "\n")
            total_requests = post_stats['total_requests'] + get_stats['total_requests']
            total_successful = post_stats['successful'] + get_stats['successful']
            total_failed = post_stats['failed'] + get_stats['failed']
            overall_success_rate = (total_successful / total_requests * 100) if total_requests > 0 else 0
            
            f.write(f"Total Requests:        {total_requests:,}\n")
            f.write(f"Total Successful:      {total_successful:,}\n")
            f.write(f"Total Failed:          {total_failed:,}\n")
            f.write(f"Overall Success Rate:  {overall_success_rate:.2f}%\n")
            f.write(f"\nPOST:GET Ratio:        1:{get_stats['total_requests']/post_stats['total_requests']:.2f}\n")
            f.write("\n")
        
        f.write("=" * 80 + "\n")

def create_visualizations(post_df, get_df):
    """Create visualization charts."""
    
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    fig.suptitle('Stress Test Analysis', fontsize=16, fontweight='bold')
    
    # 1. Success/Failure Distribution
    if not post_df.empty and not get_df.empty:
        data = {
            'POST Success': [post_df['success'].sum()],
            'POST Failed': [(~post_df['success']).sum()],
            'GET Success': [get_df['success'].sum()],
            'GET Failed': [(~get_df['success']).sum()]
        }
        
        x = ['POST', 'GET']
        success = [post_df['success'].sum(), get_df['success'].sum()]
        failed = [(~post_df['success']).sum(), (~get_df['success']).sum()]
        
        width = 0.35
        axes[0, 0].bar(x, success, width, label='Success', color='green', alpha=0.7)
        axes[0, 0].bar(x, failed, width, bottom=success, label='Failed', color='red', alpha=0.7)
        axes[0, 0].set_ylabel('Number of Requests')
        axes[0, 0].set_title('Request Success vs Failure')
        axes[0, 0].legend()
    
    # 2. GET Request Response Time Distribution
    if not get_df.empty and 'duration' in get_df.columns:
        successful_get = get_df[get_df['success'] == True]['duration'].dropna()
        if not successful_get.empty:
            axes[0, 1].hist(successful_get, bins=50, color='blue', alpha=0.7, edgecolor='black')
            axes[0, 1].set_xlabel('Response Time (seconds)')
            axes[0, 1].set_ylabel('Frequency')
            axes[0, 1].set_title('GET Request Response Time Distribution')
            axes[0, 1].axvline(successful_get.mean(), color='red', linestyle='--', 
                              label=f'Mean: {successful_get.mean():.4f}s')
            axes[0, 1].legend()
    
    # 3. Requests Over Time
    if not post_df.empty:
        post_df['minute'] = post_df['timestamp'].dt.floor('1min')
        post_counts = post_df.groupby('minute').size()
        axes[1, 0].plot(post_counts.index, post_counts.values, marker='o', label='POST', color='blue')
    
    if not get_df.empty:
        get_df['minute'] = get_df['timestamp'].dt.floor('1min')
        get_counts = get_df.groupby('minute').size()
        axes[1, 0].plot(get_counts.index, get_counts.values, marker='s', label='GET', color='green')
    
    axes[1, 0].set_xlabel('Time')
    axes[1, 0].set_ylabel('Requests per Minute')
    axes[1, 0].set_title('Request Rate Over Time')
    axes[1, 0].legend()
    axes[1, 0].tick_params(axis='x', rotation=45)
    
    # 4. Success Rate Comparison
    if not post_df.empty and not get_df.empty:
        post_success_rate = (post_df['success'].sum() / len(post_df) * 100)
        get_success_rate = (get_df['success'].sum() / len(get_df) * 100)
        
        categories = ['POST', 'GET']
        success_rates = [post_success_rate, get_success_rate]
        colors = ['green' if rate >= 95 else 'orange' if rate >= 80 else 'red' for rate in success_rates]
        
        axes[1, 1].bar(categories, success_rates, color=colors, alpha=0.7, edgecolor='black')
        axes[1, 1].set_ylabel('Success Rate (%)')
        axes[1, 1].set_title('Success Rate Comparison')
        axes[1, 1].set_ylim([0, 105])
        
        for i, v in enumerate(success_rates):
            axes[1, 1].text(i, v + 2, f'{v:.2f}%', ha='center', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('stress_test_analysis.png', dpi=300, bbox_inches='tight')
    print("Visualization saved as 'stress_test_analysis.png'")
    plt.show()

def main():
    print("Parsing log file...")
    post_df, get_df = parse_log_file(LOG_FILE)
    
    print(f"Found {len(post_df)} POST requests and {len(get_df)} GET requests")
    
    print("\nCalculating statistics...")
    post_stats = calculate_statistics(post_df, 'POST')
    get_stats = calculate_statistics(get_df, 'GET')
    
    print("\nGenerating report...")
    generate_report(post_stats, get_stats, OUTPUT_REPORT)
    print(f"Report saved to '{OUTPUT_REPORT}'")
    
    print("\nCreating visualizations...")
    create_visualizations(post_df, get_df)
    
    # Print summary to console
    print("\n" + "=" * 80)
    print("QUICK SUMMARY")
    print("=" * 80)
    if post_stats:
        print(f"POST Requests: {post_stats['total_requests']:,} "
              f"(Success: {post_stats['success_rate']:.2f}%)")
    if get_stats:
        print(f"GET Requests:  {get_stats['total_requests']:,} "
              f"(Success: {get_stats['success_rate']:.2f}%)")
        if 'avg_duration' in get_stats:
            print(f"Avg Response Time: {get_stats['avg_duration']:.4f}s")
    print("=" * 80)

if __name__ == '__main__':
    main()