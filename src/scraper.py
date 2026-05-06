import re
import requests
from bs4 import BeautifulSoup
import hashlib
from urllib.parse import urlparse
from database import query 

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

# link za demo scrape-anje
# http://host.docker.internal:8001/demo.html

def analyze_content(soup):
    findings = []
    full_text = soup.get_text(separator=" ") 

    #URE... matchanje dvopicja in st
    time_pattern = r'\b((?:[01]?\d|2[0-3])[:.][0-5]\d(?:\s?[ap]m)?)\b'
    times = re.findall(time_pattern, full_text, re.IGNORECASE)

    for t in set(times):
        findings.append({'type': 'CRITICAL_TIME', 'sel': 'regex', 'txt': t, 'href': 'Potencialna ura aktivnosti'})

    #USERNAME & HANDLI (za wordlist moznih gesel)
    user_pattern = r'@([A-Za-z0-9_.-]+)'
    users = re.findall(user_pattern, full_text)

    for u in set(users):
        findings.append({'type': 'USER_HANDLE', 'sel': 'regex', 'txt': u, 'href': 'Najden handle'})

    #EMAIL
    email_pattern = r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,4}'
    emails = re.findall(email_pattern, full_text, re.IGNORECASE)

    for e in set(emails):
        findings.append({'type': 'EMAIL', 'sel': 'regex', 'txt': e, 'href': 'Kontaktni podatek'})

    #HOBIJI IN INTERESI za wordlist?
    interest_keywords = ['rad', 'obožujem', 'hobi', 'hobby', 'like', 'love', 'zanimanje']
    sentences = full_text.split('.')

    for s in sentences:
        clean_s = clean_text(s)
        if any(kw in clean_s.lower() for kw in interest_keywords) and len(clean_s) < 150:
            findings.append({'type': 'INTEREST_HOBBY', 'sel': 'content_analysis', 'txt': clean_s, 'href': 'Wordlist Vir'})
            
    return findings

def scrape_url(input_url):
    url = normalize_url(input_url)

    res_job = query("INSERT INTO scrape_jobs (url, status) VALUES (:url, 'queued') RETURNING id", {"url": url})
    #id iz baze da lah kasneje uporabis
    job_id = res_job[0]['id']
    
    try:
        #za sledenje, job kot "running"
        query("UPDATE scrape_jobs SET status = 'running', started_at = now() WHERE id = :id", {"id": job_id})
        
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0'}
        response = requests.get(url, timeout=20, headers=headers)

        #html v objektno strukturo z beautiful soup
        soup = BeautifulSoup(response.text, 'html.parser')

        title = clean_text(soup.title.string if soup.title else 'Brez naslova')
        #hash se ustvari, da nemores iste strani scrapat dvarkat
        content_hash = hashlib.sha256(response.text.encode('utf-8')).hexdigest()
        
        page_res = query(
            """INSERT INTO scraped_pages (job_id, url, final_url, http_status, title, content_hash, raw_html, scraped_at)
               VALUES (:job_id, :url, :final_url, :status, :title, :hash, :html, now()) RETURNING id""",
            {"job_id": job_id, "url": url, "final_url": response.url, "status": response.status_code, 
             "title": title, "hash": content_hash, "html": response.text}
        )
        page_id = page_res[0]['id']

        #vsi regex ukazi, ki filtrirajo content
        items = analyze_content(soup)
        
        #vsako scrape-ano stvar zapisemo
        for item in items:
            query(
                "INSERT INTO scraped_items (page_id, item_type, selector, text, href) VALUES (:page_id, :type, :sel, :txt, :href)",
                {"page_id": page_id, "type": item['type'], "sel": item['sel'], "txt": item['txt'], "href": item['href']}
            )
            
        #spet se updata stnje
        query("UPDATE scrape_jobs SET status = 'success', finished_at = now() WHERE id = :id", {"id": job_id})
        return {"page_id": page_id, "status": "success", "found_items": len(items)}
        
    except Exception as e:
        query("UPDATE scrape_jobs SET status = 'failed', error = :err, finished_at = now() WHERE id = :id", 
              {"id": job_id, "err": str(e)})
        raise e