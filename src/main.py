import os
from fastapi import FastAPI, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware 
from pydantic import BaseModel
from typing import Optional

from database import query, check_database
from scraper import scrape_url
from scraper import osint_handle_search

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ScrapeRequest(BaseModel):
    url: str

@app.get("/health")
def health():
    try:
        db_time = check_database()
        return {"status": "ok", "database": db_time}
    except Exception as e:
        return Response(content='{"status": "error", "message": "'+str(e)+'"}', 
                        status_code=500, media_type="application/json")

@app.get("/api/jobs")
def get_jobs():
    sql = """
        SELECT id, url, status, started_at, finished_at, error, created_at, updated_at
        FROM scrape_jobs
        ORDER BY created_at DESC
        LIMIT 50
    """
    result = query(sql)
    return result if result else []
@app.get("/api/pages")
def get_pages():
    sql = """
        SELECT 
            p.id, 
            p.url, 
            p.title, 
            p.http_status, 
            p.scraped_at,
            COALESCE(j.status, 'manual') AS job_status
        FROM scraped_pages p
        LEFT JOIN scrape_jobs j ON p.job_id = j.id
        ORDER BY p.scraped_at DESC 
        LIMIT 50
    """
    result = query(sql)
    
    return result if result else []

@app.get("/api/pages/{id}/items")
def get_page_items(id: int):
    sql = """
        SELECT id, item_type, selector, text, href, created_at
        FROM scraped_items
        WHERE page_id = %s
        ORDER BY id ASC
    """
    result = query(sql, (id,))
    return result if result else []

@app.post("/api/scrape", status_code=201)
def post_scrape(req: ScrapeRequest):
    if not req.url:
        raise HTTPException(status_code=400, detail="Manjka polje url.")
    
    try:
        result = scrape_url(req.url)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
