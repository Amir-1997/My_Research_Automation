# Decompiled with PyLingual (https://pylingual.io)
# Edited with AI help: parts marked RECONSTRUCTED are not verbatim recovery. Not run end to end.
# Internal filename: 'ai_engine.py'
# Bytecode version: 3.11a7e (3495)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import time
import os
import json
import pandas as pd
from pydantic import BaseModel, Field
from typing import Literal, List
from google import genai
import instructor
from MY_Scrapey.backend.scraper import ScraperStatus, load_db, save_db, standardize_term
from MY_Scrapey.backend.paths import get_schema_path, get_exports_dir
from pydantic import create_model
def get_default_schema():
    return [{'name': 'city', 'description': 'Olayın geçtiği veya hastanenin bulunduğu şehir (Örn: Ordu, Samsun).', 'values': []}, {'name': 'kurul', 'description': 'Raporu düzenleyen veya olayın geçtiği sağlık kurumu türü.', 'values': ['Devlet Hastanesi', 'Özel Hastane', 'Üniversite Hastanesi', 'Diğer', 'NA']}, {'name': 'suc', 'description': "İsnat edilen suç (Ceza) veya davanın ana konusu (Hukuk). Örn: 'Maluliyet tespiti'.", 'values': []}, {'name': 'sk', 'description': 'Sanığın veya davanın odağındaki kişinin sağlık çalışanı olup olmadığı.', 'values': ['Sağlık personeli', 'Sağlık personeli dışı', 'NA']}, {'name': 'sonuc', 'description': "Karar 'Bozma' ise temyiz edenin durumuna göre 'lehine' seçilmelidir. İş mahkemelerinde 'Davacı' terimi kullanılır.", 'values': ['Sanık lehine', 'Sanık aleyhine', 'Davacı lehine', 'Davacı aleyhine']}]
def load_schema():
    # RECONSTRUCTED: the decompiler failed on this function.
    # Based on the earlier notebook version; check the intent.
    schema_path = get_schema_path()
    if os.path.exists(schema_path):
        try:
            with open(schema_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return get_default_schema()
def build_dynamic_model(schema_list):
    fields = {}
    for param in schema_list:
        var_name = param.get('name', '').strip()
        if not var_name:
            continue
        else:
            desc = param.get('description', '')
            values = [v.strip() for v in param.get('values', []) if v.strip()]
            examples = [v.strip() for v in param.get('examples', []) if v.strip()]
            field_kwargs = {'description': desc}
            if examples:
                field_kwargs['examples'] = examples
            if values:
                LiteralType = Literal[tuple(values)]
                fields[var_name] = (LiteralType, Field(**field_kwargs))
            else:
                fields[var_name] = (str, Field(**field_kwargs))
    DynamicCaseInfo = create_model('DynamicCaseInfo', **fields)
    DynamicCaseBatch = create_model('DynamicCaseBatch', results=(List[DynamicCaseInfo], ...))
    return (DynamicCaseBatch, [p.get('name').strip() for p in schema_list if p.get('name').strip()])
def run_ai_on_uploaded_json(articles_dict: dict, status_obj: ScraperStatus, job_id: str, custom_api_key: str=None, start_idx: int=None, end_idx: int=None):
    items = []
    # RECONSTRUCTED: article collection, based on the earlier notebook version.
    for k, v in articles_dict.items():
        if isinstance(v, dict):
            if 'text' in v:
                items.append(v)
            else:
                for sub_k, sub_v in v.items():
                    if isinstance(sub_v, dict) and 'text' in sub_v:
                        items.append(sub_v)
    if start_idx is not None and end_idx is not None:
            try:
                start_i = max(0, int(start_idx) - 1)
                end_i = min(len(items), int(end_idx))
                if end_i > start_i:
                    items = items[start_i:end_i]
            except (ValueError, TypeError):
                pass
    status_obj.total = len(items)
    status_obj.scraped = 0
    if len(items) == 0:
        status_obj.message = 'Uploaded JSON is empty or has an invalid structure. Please ensure you are uploading the EXACT JSON file downloaded from the Scraper database without modifying its contents.'
        status_obj.error = True
    else:
        status_obj.message = f'Initiating Deep NLP Extraction on {len(items)} curated items...'
        batch_size = 10
        try:
            if not custom_api_key:
                status_obj.error = True
                status_obj.message = 'No Gemini API key provided. Please input your personal API Key.'
                return
            else:
                local_native_client = genai.Client(api_key=custom_api_key)
                local_client = instructor.from_genai(local_native_client)
                schema_list = load_schema()
                DynamicCaseBatch, dynamic_keys = build_dynamic_model(schema_list)
                for b_start in range(0, len(items), batch_size):
                    if status_obj.error:
                        break
                    else:
                        chunk = items[b_start:b_start + batch_size]
                        my_prompt = ''
                        for article in chunk:
                            doc_id = article.get('idx') or article.get('id') or 'Unknown'
                            short_text = article.get('text', '')
                            my_prompt += f'Article ID: {doc_id}\n{short_text}\n\n---\n\n'
                        response = local_client.chat.completions.create(model='gemini-2.5-flash', response_model=DynamicCaseBatch, messages=[{'role': 'system', 'content': 'Extract legal data for each article. Return EXACTLY one result object per article in the same order as provided. Do not include explanations. Use NA if missing.'}, {'role': 'user', 'content': my_prompt}])
                        d_list = response.model_dump()['results']
                        expected = len(chunk)
                        received = len(d_list)
                        if expected != received:
                            status_obj.message = f'Warning: Mismatch in batch! Expected {expected}, got {received}. Some results may be NA.'
                        for idx, article in enumerate(chunk):
                            if idx < received:
                                ai_res = d_list[idx]
                                updates = {}
                                for key in dynamic_keys:
                                    updates[key] = ai_res.get(key, 'NA')
                                article.update(updates)
                            else:
                                updates = {key: 'NA' for key in dynamic_keys}
                                article.update(updates)
                            status_obj.scraped += 1
                        status_obj.message = f'AI Structuring {status_obj.scraped}/{len(items)} items...'
                        time.sleep(10)
                status_obj.message = 'Formatting Excel Sandbox...'
                df = pd.DataFrame(items)
                base_cols = ['id', 'daire', 'esas', 'karar', 'karar_tarihi']
                cols = [c for c in base_cols if c in df.columns]
                for key in dynamic_keys:
                    if key not in df.columns:
                        df[key] = ''
                    if key not in cols:
                        cols.append(key)
                df = df[cols]
                export_path = os.path.join(get_exports_dir(), f'{job_id}.xlsx')
                df.to_excel(export_path, index=False)
                status_obj.message = 'Excel Export Ready!'
                status_obj.done = True
        except Exception as e:
            import traceback
            error_msg = str(e).lower()
            status_obj.error = True
            try:
                with open('error_log.txt', 'a', encoding='utf-8') as f:
                    f.write(f'\n--- Error at {time.ctime()} ---\n')
                    f.write(str(e) + '\n\n')
                    f.write(traceback.format_exc())
                    f.write('----------------------------------------\n')
            except:
                pass
            if 'quota' in error_msg or '429' in error_msg or 'exhausted' in error_msg:
                status_obj.message = 'Error: Reaching maximum limit! You have exhausted your Free Tier quota or requests-per-minute limit.'
            else:
                if '503' in error_msg or 'overloaded' in error_msg or '500' in error_msg:
                    status_obj.message = 'Error: Traffic overload error! The Gemini servers are currently too busy, please try again.'
                else:
                    if 'api_key' in error_msg or 'api key' in error_msg or '400' in error_msg or ('unauthorized' in error_msg):
                        status_obj.message = 'Error: Wrong, expired, or invalid api_key! Please check your Gemini API key.'
                    else:
                        status_obj.message = f'AI Extraction Pipeline Error: {str(e)}'