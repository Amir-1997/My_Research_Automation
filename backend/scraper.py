# Decompiled with PyLingual (https://pylingual.io)
# Edited with AI help: RECONSTRUCTED functions are not verbatim recovery.
# Internal filename: 'scraper.py'
# Bytecode version: 3.11a7e (3495)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

global persistent_driver
global persistent_wait
import time
import re
import json
import os
import random
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.webdriver import WebDriver as ChromeDriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from MY_Scrapey.backend.paths import get_db_path
DB_FILE = get_db_path()
class ScraperStatus:
    def __init__(self):
        self.total = 0
        self.scraped = 0
        self.message = 'Initializing...'
        self.done = False
        self.error = False
        self.results = []
        self.unrecoverable_failures = []
        self.last_scraped_id = 'None'
        self.stop_requested = False
def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
                if isinstance(data, dict):
                    for term in data:
                        if isinstance(data[term], dict):
                            data[term] = dict(sorted(data[term].items(), key=lambda item: [int(c) if c.isdigit() else c.lower() for c in re.split('(\\d+)', str(item[0]))]))
                return data
            except:
                return {}
    return {}
def save_db(data):
    if isinstance(data, dict):
        for term in data:
            if isinstance(data[term], dict):
                data[term] = dict(sorted(data[term].items(), key=lambda item: [int(c) if c.isdigit() else c.lower() for c in re.split('(\\d+)', str(item[0]))]))
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
def standardize_term(term: str) -> str:
    t = term.strip().lower()
    t = re.sub('\\s+', ' ', t)
    return t
persistent_driver = None
persistent_wait = None
def get_chromedriver_options():
    options = ChromeOptions()
    options.add_experimental_option('detach', True)
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1920,1080')
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    return options
def start_browser(search_term: str, status_obj: ScraperStatus):
    global persistent_driver
    global persistent_wait
    slp = random.uniform(0.5, 1.7)
    if persistent_driver:
        try:
            persistent_driver.quit()
        except:
            pass
        time.sleep(slp)
    status_obj.message = 'Launching Visible Chrome Browser...'
    try:
        service = ChromeService()
        persistent_driver = ChromeDriver(service=service, options=get_chromedriver_options())
        persistent_wait = WebDriverWait(persistent_driver, 10)
        std_term = standardize_term(search_term)
        persistent_driver.get('https://karararama.yargitay.gov.tr/')
        input_search = persistent_wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input')))
        input_search.clear()
        input_search.send_keys(std_term)
        search_button = persistent_driver.find_element(By.ID, 'aramaG')
        search_button.click()
        status_obj.message = f'Searching for \'{std_term}\' on Yargıtay...'
        try:
            persistent_wait.until(lambda d: d.find_element(By.ID, 'toplamSonuc').text.strip() != '')
            total_text = persistent_driver.find_element(By.ID, 'toplamSonuc').text.strip()
            status_obj.total = int(total_text)
            status_obj.message = f'Found {total_text} total articles. Browser is parked on Page 1.'
        except TimeoutException:
            status_obj.message = f'No results found for {std_term}, or timed out. Browser parked.'
            status_obj.total = 0
        status_obj.done = True
    except Exception as e:
        status_obj.error = True
        status_obj.message = f'Failed to start explicit browser: {str(e)}'
def scrape_article_node(driver, wait, i):
    # RECONSTRUCTED: decompiler failed; rebuilt from fragments and the earlier notebook.
    slp = random.uniform(0.5, 1.7)
    article = None
    info = []
    for attempt in range(4):
        try:
            article = wait.until(EC.presence_of_element_located((By.XPATH, f'//tbody//tr[@id="{i}"]')))
            info = wait.until(lambda d: article.find_elements(By.XPATH, './/td'))
            if len(info) >= 5:
                _ = info[0].text
                break
        except Exception:
            if attempt == 3:
                raise Exception(f'Row {i} became stale across 4 attempts.')
            else:
                time.sleep(random.uniform(1.2, 3.5))
    idx = daire = esas = karar = karar_tarihi = ''
    if len(info) >= 5:
        idx = info[0].text.strip()
        daire = info[1].text.strip()
        esas = info[2].text.strip()
        karar = info[3].text.strip()
        karar_tarihi = info[4].text.strip()
    try:
        old_esas = driver.find_element(By.CSS_SELECTOR, 'div.card-scroll b').text
    except Exception:
        old_esas = ''
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", article)
    time.sleep(slp)
    driver.execute_script('arguments[0].click();', article)

    def check_new_esas(d):
        # UNCERTAIN: the decompiler reported different bytecode here.
        try:
            curr = d.find_element(By.CSS_SELECTOR, 'div.card-scroll b').text
            return bool(re.search(r'\d{4}/\d+\s*K\.', curr)) and curr != old_esas
        except Exception:
            return False

    clean_txt = ''
    failed = False
    try:
        wait.until(check_new_esas)
        fresh_hold = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'div#kararAlani')))
        paper = fresh_hold.get_attribute('innerHTML')
        soup = BeautifulSoup(paper, 'html.parser')
        clean_txt = soup.get_text(separator=' ', strip=True)
    except Exception:
        failed = True
    return {'idx': idx, 'daire': daire, 'esas': esas, 'karar': karar, 'karar_tarihi': karar_tarihi, 'text': clean_txt, 'failed': failed}

def execute_scrape_current_page(search_term: str, status_obj: ScraperStatus, pages: int=1):
    # RECONSTRUCTED: decompiler failed; rebuilt from fragments and the earlier notebook.
    if not persistent_driver:
        status_obj.error = True
        status_obj.message = "Browser is not running. Please click 'Start Search' first."
        return
    std_term = standardize_term(search_term)
    db = load_db()
    if std_term not in db:
        db[std_term] = {}
    status_obj.total = 10 * pages
    scraped_session_total = 0
    for page_idx in range(pages):
        if status_obj.error or status_obj.stop_requested:
            break
        status_obj.message = f'[Page {page_idx + 1}/{pages}] Commencing Extraction...'
        for i in range(1, 11):
            if status_obj.error or status_obj.stop_requested:
                break
            status_obj.message = f'[Page {page_idx + 1}/{pages}] Curating item {i}/10...'
            try:
                res = scrape_article_node(persistent_driver, persistent_wait, i)
                if res.get('failed'):
                    status_obj.unrecoverable_failures.append({'row': i, 'idx': res.get('idx') or str(i)})
                    continue
                absolute_index = res['idx']
                if not absolute_index:
                    absolute_index = f'unknown_page_{int(time.time())}_{i}'
                art_key = f'Article_{absolute_index}'
                res['id'] = art_key
                res.pop('failed', None)
                res.pop('idx', None)
                db[std_term][art_key] = res
                save_db(db)
                status_obj.results.append(res)
                status_obj.scraped += 1
                scraped_session_total += 1
                status_obj.last_scraped_id = absolute_index
            except Exception:
                status_obj.unrecoverable_failures.append({'row': i, 'idx': str(i)})
        if status_obj.stop_requested:
            status_obj.message = f'Loop terminated early by user. Curated {scraped_session_total} items.'
            break
        if page_idx < pages - 1:
            status_obj.message = f'[Page {page_idx + 1}/{pages}] Swiping to next page...'
            try:
                next_page = persistent_wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'span.paginate_button.next')))
                old_row = persistent_wait.until(EC.presence_of_element_located((By.XPATH, "//tbody//tr[@id='1']")))
                persistent_driver.execute_script('arguments[0].click();', next_page)
                try:
                    persistent_wait.until(EC.staleness_of(old_row))
                except Exception:
                    pass
                time.sleep(random.uniform(0.7, 2.1))
                persistent_wait.until(EC.presence_of_element_located((By.XPATH, "//tbody//tr[@id='1']")))
            except Exception:
                status_obj.message = 'Failed to swipe to next page. End of results.'
                break
    if not status_obj.stop_requested and (not status_obj.error):
        status_obj.message = f'Successfully curated {scraped_session_total} items into Database based on your loop.'
    status_obj.done = True

def execute_scrape_single_row(search_term: str, row_id: int, status_obj: ScraperStatus):
    if not persistent_driver:
        status_obj.error = True
        status_obj.message = 'Browser is not running. Please click \'Start Search\' first.'
        return
    else:
        std_term = standardize_term(search_term)
        db = load_db()
        if std_term not in db:
            db[std_term] = {}
        status_obj.total = 1
        status_obj.message = f'Scraping explicit single row: {row_id}...'
        try:
            res = scrape_article_node(persistent_driver, persistent_wait, row_id)
            if res.get('failed'):
                status_obj.error = True
                status_obj.message = f'Failed to successfully scrape row {row_id}.'
                return
            else:
                absolute_index = res['idx']
                if not absolute_index:
                    absolute_index = f'unknown_single_{int(time.time())}'
                art_key = f'Article_{absolute_index}'
                res['id'] = art_key
                res.pop('failed', None)
                res.pop('idx', None)
                db[std_term][art_key] = res
                save_db(db)
                status_obj.results.append(res)
                status_obj.scraped = 1
                status_obj.last_scraped_id = absolute_index
                status_obj.message = f'Successfully scraped row {row_id} into Database!'
                status_obj.done = True
        except Exception as e:
            status_obj.error = True
            status_obj.message = f'Failed extracting single row {row_id}: {str(e)}'
def curate_failed_article(search_term: str, target_idx: str, status_obj: ScraperStatus):
    # RECONSTRUCTED: decompiler failed; rebuilt from fragments and the earlier notebook.
    if not persistent_driver:
        status_obj.error = True
        status_obj.message = 'Browser is not running.'
        return
    std_term = standardize_term(search_term)
    db = load_db()
    if std_term not in db:
        db[std_term] = {}
    status_obj.total = 1
    status_obj.message = f'Curating precise article ID {target_idx}...'
    try:
        try:
            val = int(str(target_idx).strip())
            is_numeric = True
        except ValueError:
            is_numeric = False
            val = None
        if is_numeric and 1 <= val <= 10:
            row_id = val
            status_obj.message = f'Curating Row {row_id} on the current page...'
        elif is_numeric:
            last_digit = val % 10
            row_id = 10 if last_digit == 0 else last_digit
            status_obj.message = f'Locating Article {val} at Row {row_id}...'
        else:
            last_char = str(target_idx).strip()[-1]
            if last_char.isdigit():
                ld = int(last_char)
                row_id = 10 if ld == 0 else ld
            else:
                row_id = 1
            status_obj.message = f'Attempting to curate Article {target_idx}...'
        article_row = persistent_wait.until(EC.presence_of_element_located((By.XPATH, f"//tbody//tr[@id='{row_id}']")))
        info_tds = article_row.find_elements(By.XPATH, './/td')
        if not info_tds:
            raise Exception('Could not find table data cells (td) in the specified row.')
        found_idx = info_tds[0].text.strip()
        if is_numeric and val > 10 and (found_idx != str(val)):
            raise Exception(f'Page Mismatch! You are looking for Article {val}, but this page shows Article {found_idx} at Row {row_id}. Please swipe to the correct page.')
        if is_numeric and 1 <= val <= 10:
            status_obj.message = f'Curating Row {row_id} (Article {found_idx})...'
            if found_idx != str(target_idx):
                raise Exception(f"ID Mismatch! Expected '{target_idx}' but found '{found_idx}' at Row {row_id}. Ensure you are on the correct page.")
        res = scrape_article_node(persistent_driver, persistent_wait, row_id)
        if res.get('failed'):
            raise Exception("Extracted basic info but failed to retrieve 'clean_txt'. The site may be blocked or timeout occurred.")
        absolute_index = res['idx']
        if not absolute_index:
            absolute_index = f'unknown_curated_{int(time.time())}'
        art_key = f'Article_{absolute_index}'
        res['id'] = art_key
        res.pop('failed', None)
        res.pop('idx', None)
        db[std_term][art_key] = res
        save_db(db)
        status_obj.results.append(res)
        status_obj.scraped = 1
        status_obj.message = f'Successfully curated article {target_idx}!'
        status_obj.done = True
    except Exception as e:
        status_obj.error = True
        status_obj.message = f'Curation Error: {str(e)}'

def swipe_next_page(status_obj: ScraperStatus):
    # RECONSTRUCTED: decompiler failed; rebuilt from fragments and the earlier notebook.
    if not persistent_driver:
        status_obj.error = True
        status_obj.message = 'Browser is not running.'
        return
    status_obj.message = 'Swiping to the Next Page...'
    try:
        next_page = persistent_wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'span.paginate_button.next')))
        old_row = persistent_wait.until(EC.presence_of_element_located((By.XPATH, "//tbody//tr[@id='1']")))
        persistent_driver.execute_script('arguments[0].click();', next_page)
        try:
            persistent_wait.until(EC.staleness_of(old_row))
        except Exception:
            pass
        status_obj.message = 'Successfully Swiped to Next Page. Ready to extract.'
        status_obj.done = True
    except Exception:
        status_obj.error = True
        status_obj.message = "No 'Next' button found, or end of results reached."

def swipe_prev_page(status_obj: ScraperStatus):
    # RECONSTRUCTED: decompiler failed; rebuilt from fragments and the earlier notebook.
    if not persistent_driver:
        status_obj.error = True
        status_obj.message = 'Browser is not running.'
        return
    status_obj.message = 'Swiping to the Previous Page...'
    try:
        prev_page = persistent_wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'span.paginate_button.previous')))
        old_row = persistent_wait.until(EC.presence_of_element_located((By.XPATH, "//tbody//tr[@id='1']")))
        persistent_driver.execute_script('arguments[0].click();', prev_page)
        try:
            persistent_wait.until(EC.staleness_of(old_row))
        except Exception:
            pass
        status_obj.message = 'Successfully Swiped to Previous Page. Ready to extract.'
        status_obj.done = True
    except Exception:
        status_obj.error = True
        status_obj.message = "No 'Previous' button found (You might be on Page 1)."