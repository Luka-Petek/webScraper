import requests
from bs4 import BeautifulSoup
import hashlib
from urllib.parse import urlparse
from database import query 
from googlesearch import search
import time

def normalize_url(input_url):
    parsed = urlparse(input_url)
    if not parsed.scheme in ['http', 'https']:
        raise ValueError('URL mora uporabljati http ali https.')
    return input_url

def clean_text(value=''):
    if not value:
        return ''
    return " ".join(value.split()).strip()


def create_job(url):
    res = query(
        "INSERT INTO scrape_jobs (url, status) VALUES (:url, 'queued') RETURNING id, url, status",
        {"url": url}
    )
    return res[0]

def mark_job_status(job_id, status, error=None):
    sql = """
        UPDATE scrape_jobs 
        SET status = :status, 
            finished_at = CASE WHEN :status IN ('success', 'failed') THEN now() ELSE finished_at END,
            started_at = CASE WHEN :status = 'running' THEN now() ELSE started_at END,
            error = :error
        WHERE id = :id
    """
    query(sql, {"id": job_id, "status": status, "error": error})

def extract_items(soup):
    items = []
    
    for tag in ['h1', 'h2', 'h3']:
        for element in soup.find_all(tag, limit=50):
            text = clean_text(element.get_text())
            if text:
                items.append({
                    'item_type': 'heading',
                    'selector': tag,
                    'text': text,
                    'href': None
                })
                
    for element in soup.find_all('a', href=True, limit=100):
        text = clean_text(element.get_text())
        href = element.get('href')
        if href:
            items.append({
                'item_type': 'link',
                'selector': 'a[href]',
                'text': text,
                'href': href
            })
    return items

def scrape_url(input_url):
    url = normalize_url(input_url)
    job = create_job(url)
    
    try:
        mark_job_status(job['id'], 'running')
        
        headers = {
            'User-Agent': 'webscraper-python/0.1',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        }
        
        response = requests.get(url, timeout=20, headers=headers)
        html = response.text
        soup = BeautifulSoup(html, 'html.parser')
        
        # Osnovni metapodatki
        title = clean_text(soup.title.string if soup.title else '')
        desc_tag = soup.find('meta', attrs={'name': 'description'})
        description = clean_text(desc_tag['content'] if desc_tag else '')
        content_hash = hashlib.sha256(html.encode('utf-8')).hexdigest()
        
        # Shranjevanje strani
        page_res = query(
            """INSERT INTO scraped_pages 
               (job_id, url, final_url, http_status, title, description, content_hash, raw_html)
               VALUES (:job_id, :url, :final_url, :status, :title, :desc, :hash, :html)
               RETURNING id""",
            {
                "job_id": job['id'], "url": url, "final_url": response.url,
                "status": response.status_code, "title": title, "desc": description,
                "hash": content_hash, "html": html
            }
        )
        
        page_id = page_res[0]['id']
        items = extract_items(soup)
        
        # Shranjevanje itemov
        for item in items:
            query(
                """INSERT INTO scraped_items (page_id, item_type, selector, text, href)
                   VALUES (:page_id, :type, :sel, :txt, :href)""",
                {
                    "page_id": page_id, "type": item['item_type'], 
                    "sel": item['selector'], "txt": item['text'], "href": item['href']
                }
            )
            
        mark_job_status(job['id'], 'success')
        return {"job_id": job['id'], "status": "success", "item_count": len(items)}
        
    except Exception as e:
        mark_job_status(job['id'], 'failed', error=str(e))
        raise e

def osint_handle_search(handle):
    # Ena poizvedba, ki združi vse (manj možnosti za blokado)
    q = f'"{handle}" (site:instagram.com OR site:github.com OR site:twitter.com)'
    results = []
    try:
        for url in search(q, num_results=5, sleep_interval=10):
            if url:
                results.append({
                    "platform": "Najdeno",
                    "title": "Socialni profil",
                    "link": url,
                    "snippet": f"Rezultat za {handle}"
                })
    except Exception as e:
        print(f"NAPAKA: {e}")
    return results