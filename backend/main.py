# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'backend\\main.py'
# Bytecode version: 3.11a7e (3495)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
import io
import json
import uuid
import threading
import pandas as pd
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException, File, UploadFile, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from MY_Scrapey.backend.scraper import ScraperStatus, load_db, save_db, standardize_term
from MY_Scrapey.backend.paths import get_schema_path, get_exports_dir
app = FastAPI(title='Yargitay Scraper API')
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_credentials=True, allow_methods=['*'], allow_headers=['*'])
jobs = {}
class SearchRequest(BaseModel):
    search_term: str
class ScrapeLoopRequest(BaseModel):
    search_term: str
    pages: int = 1
class ScrapeSingleRequest(BaseModel):
    search_term: str
    row_id: int
class CurateRequest(BaseModel):
    search_term: str
    idx: str
@app.post('/api/browser/start')
async def api_start_browser(req: SearchRequest):
    job_id = str(uuid.uuid4())
    status_obj = ScraperStatus()
    jobs[job_id] = status_obj
    from MY_Scrapey.backend.scraper import start_browser
    thread = threading.Thread(target=start_browser, args=(req.search_term, status_obj))
    thread.daemon = True
    thread.start()
    return {'job_id': job_id}
@app.post('/api/browser/scrape_current')
async def api_scrape_current(req: ScrapeLoopRequest):
    job_id = str(uuid.uuid4())
    status_obj = ScraperStatus()
    jobs[job_id] = status_obj
    from MY_Scrapey.backend.scraper import execute_scrape_current_page
    thread = threading.Thread(target=execute_scrape_current_page, args=(req.search_term, status_obj, req.pages))
    thread.daemon = True
    thread.start()
    return {'job_id': job_id}
@app.post('/api/browser/scrape_single')
async def api_scrape_single(req: ScrapeSingleRequest):
    job_id = str(uuid.uuid4())
    status_obj = ScraperStatus()
    jobs[job_id] = status_obj
    from MY_Scrapey.backend.scraper import execute_scrape_single_row
    thread = threading.Thread(target=execute_scrape_single_row, args=(req.search_term, req.row_id, status_obj))
    thread.daemon = True
    thread.start()
    return {'job_id': job_id}
@app.post('/api/browser/curate')
async def api_curate_article(req: CurateRequest):
    job_id = str(uuid.uuid4())
    status_obj = ScraperStatus()
    jobs[job_id] = status_obj
    from MY_Scrapey.backend.scraper import curate_failed_article
    thread = threading.Thread(target=curate_failed_article, args=(req.search_term, req.idx, status_obj))
    thread.daemon = True
    thread.start()
    return {'job_id': job_id}
@app.post('/api/browser/swipe_next')
async def api_swipe_next():
    job_id = str(uuid.uuid4())
    status_obj = ScraperStatus()
    jobs[job_id] = status_obj
    from MY_Scrapey.backend.scraper import swipe_next_page
    thread = threading.Thread(target=swipe_next_page, args=(status_obj,))
    thread.daemon = True
    thread.start()
    return {'job_id': job_id}
@app.post('/api/browser/swipe_prev')
async def api_swipe_prev():
    job_id = str(uuid.uuid4())
    status_obj = ScraperStatus()
    jobs[job_id] = status_obj
    from MY_Scrapey.backend.scraper import swipe_prev_page
    thread = threading.Thread(target=swipe_prev_page, args=(status_obj,))
    thread.daemon = True
    thread.start()
    return {'job_id': job_id}
@app.post('/api/browser/stop')
async def api_stop_browser():
    found_active = False
    for job_id, status_obj in jobs.items():
        if not status_obj.done:
            status_obj.stop_requested = True
            found_active = True
    return {'status': 'success', 'stopped': found_active}
@app.get('/api/ai/schema')
async def api_get_schema():
    from MY_Scrapey.backend.ai_engine import load_schema
    return load_schema()
@app.post('/api/ai/schema')
async def api_post_schema(request: Request):
    schema_data = await request.json()
    schema_path = get_schema_path()
    if os.path.exists(schema_path):
        try:
            os.remove(schema_path)
        except OSError:
            pass
    with open(schema_path, 'w', encoding='utf-8') as f:
        json.dump(schema_data, f, ensure_ascii=False, indent=2)
    return {'status': 'success', 'message': 'Schema rewritten'}
@app.post('/api/ai/upload')
async def api_upload_file(file: UploadFile=File(...), api_key: str=Form(None), start_idx: int=Form(None), end_idx: int=Form(None)):
    job_id = str(uuid.uuid4())
    status_obj = ScraperStatus()
    jobs[job_id] = status_obj
    content = await file.read()
    if file.filename.endswith('.csv'):
        import pandas as pd
        df = pd.read_csv(io.BytesIO(content))
        df = df.fillna('')
        data = {'csv_upload': df.to_dict(orient='records')}
    else:
        data = json.loads(content)
    from MY_Scrapey.backend.ai_engine import run_ai_on_uploaded_json
    thread = threading.Thread(target=run_ai_on_uploaded_json, args=(data, status_obj, job_id, api_key, start_idx, end_idx))
    thread.daemon = True
    thread.start()
    return {'job_id': job_id}
@app.get('/api/status/{job_id}')
async def get_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail='Job not found')
    else:
        status_obj = jobs[job_id]
        return {'job_id': job_id, 'total': status_obj.total, 'scraped': status_obj.scraped, 'message': status_obj.message, 'done': status_obj.done, 'error': status_obj.error, 'unrecoverable_failures': getattr(status_obj, 'unrecoverable_failures', []), 'last_scraped_id': getattr(status_obj, 'last_scraped_id', 'None')}
@app.get('/api/download_ai_result/{job_id}')
async def download_ai_result(job_id: str):
    export_path = os.path.join(get_exports_dir(), f'{job_id}.xlsx')
    if not os.path.exists(export_path):
        raise HTTPException(status_code=404, detail='File not found')
    else:
        return FileResponse(path=export_path, filename=f'Yargitay_AI_Extraction_{job_id[:6]}.xlsx', media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': f'attachment; filename=Yargitay_AI_Extraction_{job_id[:6]}.xlsx'})
@app.get('/api/database/summary')
async def get_db_summary():
    db = load_db()
    summary = {}
    for term, articles in db.items():
        summary[term] = {'count': len(articles), 'fully_ai_processed': all((v.get('city') not in (None, 'NA') for v in articles.values())) if articles else False}
    return {'summary': summary}
@app.get('/api/database/{term}')
async def download_json_db(term: str):
    std_term = standardize_term(term)
    db = load_db()
    if std_term not in db:
        raise HTTPException(status_code=404, detail='No data found for this term.')
    else:
        json_data = json.dumps(db[std_term], ensure_ascii=False, indent=2)
        return Response(content=json_data, media_type='application/json', headers={'Content-Disposition': f'attachment; filename={std_term}_raw.json'})
@app.get('/api/database/csv/{term}')
async def download_csv_db(term: str):
    std_term = standardize_term(term)
    db = load_db()
    if std_term not in db:
        raise HTTPException(status_code=404, detail='No data found for this term.')
    else:
        import pandas as pd
        import io
        articles = list(db[std_term].values())
        df = pd.DataFrame(articles)
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        return Response(content=csv_buffer.getvalue(), media_type='text/csv', headers={'Content-Disposition': f'attachment; filename={std_term}_raw.csv'})
@app.delete('/api/database/{term}')
async def delete_db_term(term: str):
    db = load_db()
    if term in db:
        del db[term]
        save_db(db)
        return {'success': True, 'message': f'Deleted \'{term}\' from database.'}
    else:
        raise HTTPException(status_code=404, detail='Term not found in database.')
from MY_Scrapey.backend.paths import get_frontend_dir
frontend_dir = get_frontend_dir()
if os.path.exists(frontend_dir):
    app.mount('/', StaticFiles(directory=frontend_dir, html=True), name='ui')
else:
    print(f'Warning: Frontend directory not found at {frontend_dir}')
if __name__ == '__main__':
    import uvicorn
    uvicorn.run('main:app', host='0.0.0.0', port=8001)