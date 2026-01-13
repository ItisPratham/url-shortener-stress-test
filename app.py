import requests
import pandas as pd
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

# Setup detailed logging
logging.basicConfig(filename='stress_test.log', level=logging.DEBUG, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Your endpoints (replace with real, e.g., 'http://your-domain.com/')
POST_ENDPOINT = 'http://localhost:8080/urls'
GET_ENDPOINT_BASE = 'http://localhost:8080/urls/'  # Will append short_url

INPUT_CSV = 'majestic_million.csv'  # Columns include 'Domain'
OUTPUT_CSV = 'short_urls.csv'  # original -> short_url mappings

# Number of GET queries per short URL
GET_QUERIES_PER_URL = 5

# Max concurrent requests (increased for stress; lower if server overloads)
MAX_WORKERS = 2

# Headers (no auth)
HEADERS = {'Content-Type': 'application/json'}

def shorten_url(original_url):
    try:
        payload = {'longURL': original_url, 'userId': None}
        response = requests.post(POST_ENDPOINT, json=payload, headers=HEADERS, timeout=10)
        
        logging.debug(f'POST response for {original_url}: status={response.status_code}, body={response.text}')

        if response.status_code == 200:
            data = response.json()
            short_code = data.get("shortCode")
            if short_code:
                logging.info(f'Successfully shortened {original_url} -> {short_code}')
                return original_url, short_code
            else:
                logging.error(f'No shortURL in response for {original_url}: {data}')
        else:
            logging.error(f'Failed to shorten {original_url}: status={response.status_code}, body={response.text}')

    except Exception as e:
        logging.error(f'Exception shortening {original_url}: {str(e)}', exc_info=True)

    return original_url, None


def query_short_url(short_url, query_num):
    """Send GET to query short URL (no redirect follow)."""
    try:
        start_time = time.time()
        full_url = f'{GET_ENDPOINT_BASE}{short_url}'
        response = requests.get(full_url, headers=HEADERS, allow_redirects=False)
        duration = time.time() - start_time
        logging.info(f'Success GET #{query_num} for {short_url} '
                     f'(status: {response.status_code}, time: {duration:.2f}s, '
                     f'headers: {response.headers}, content: {response.text[:200]}...)')
    except Exception as e:
        logging.error(f'Failed GET #{query_num} for {short_url}: {str(e)}')

def main():
    # Load domains from Majestic CSV, prepend 'https://'
    df = pd.read_csv(INPUT_CSV)
    original_urls = ['https://' + domain for domain in df['Domain'].tolist()][:1000]
    #original_urls = ['https://google.com', 'https://example.com', 'https://wikipedia.org'][:3]

    logging.info(f'Starting stress test with {len(original_urls)} URLs')

    # Phase 1: Send POSTs concurrently
    short_mappings = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(shorten_url, url) for url in original_urls]
        for future in tqdm(as_completed(futures), total=len(original_urls), desc='Shortening URLs'):
            orig, short = future.result()
            if short:
                short_mappings.append({'original_url': orig, 'short_url': short})

    # Save mappings
    pd.DataFrame(short_mappings).to_csv(OUTPUT_CSV, index=False)
    logging.info(f'Saved {len(short_mappings)} short URLs to {OUTPUT_CSV}')

    # Phase 2: Query each short URL multiple times concurrently
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = []
        for mapping in short_mappings:
            short_url = mapping['short_url']
            for i in range(1, GET_QUERIES_PER_URL + 1):
                futures.append(executor.submit(query_short_url, short_url, i))
        
        for future in tqdm(as_completed(futures), total=len(futures), desc='Querying short URLs'):
            future.result()

    logging.info('Stress test completed')

if __name__ == '__main__':
    main()