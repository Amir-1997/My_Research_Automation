# Yargıtay Decision Scraper and Extraction Tool

I have left the executable program in my google drive: [link](https://drive.google.com/drive/folders/1-kt2VM5cDdT4V6IhDESHYnkmCfoaDt4E?usp=drive_link)

> **Archived project.** Submitted and no longer maintained. The Yargıtay website has changed since then.

An application for collecting court decisions from the Yargıtay (Turkish Court of Cassation) search site, extracting structured information with Gemini and exporting it to Excel.

## Features (as shown in the backend code)
- **User-controlled scraping** with Selenium: start a search, scrape pages or single rows, recover specific articles, move between pages and request a stop
- **Local JSON database**, grouped by search term, with JSON and CSV downloads
- **AI extraction** with Gemini (`gemini-2.5-flash`) in batches of 10, from an uploaded JSON file and with the user's own API key
- **Editable extraction fields.** Defaults: city, institution type, subject or alleged offence, healthcare-worker status and outcome
- **Excel export**

## Tech stack
Python, FastAPI, Selenium, BeautifulSoup, Pydantic, Instructor, Google Gen AI SDK, pandas, PyInstaller

## Structure
- `backend/main.py`: API routes and frontend serving
- `backend/scraper.py`: browser control, scraping and database
- `backend/ai_engine.py`: AI extraction and Excel export
- `backend/paths.py`: file locations
- `frontend/`: user interface

## About this code
The original source was lost. I used PyInstaller extraction to recover files from the executable, and the Python files shown were decompiled with PyLingual. Parts that failed to decompile were reconstructed with AI help and are marked in the code:
- `scraper.py`: `scrape_article_node`, `execute_scrape_current_page`, `curate_failed_article`, `swipe_next_page`, `swipe_prev_page`
- `ai_engine.py`: `load_schema` and article collection

The recovered source may differ from the original and has not been run as a complete application. The reconstructed scraper was partly tested on a local fake page, not the live site.

## Evaluation and limitations
- Turkish-speaking friends tried the tool and told me it was accurate for what they asked. This was informal feedback. I did not carry out a quantitative evaluation.
- AI results are matched to cases by position, so a skipped or reordered result can mislabel a case.
- If the database file cannot be read, it is treated as empty, and a later save can overwrite it.
- Page navigation can report success even if the page did not change.
- The API has no authentication and allows requests from any origin. Running `main.py` directly listens on all network interfaces. Do not expose it to a network.

## Data
No collected court decisions or API keys should be included in this repository.
