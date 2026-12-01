# Yargıtay Decision Scraper
 
A user-controlled scraper for collecting court decisions from the Yargıtay (Turkish Court of Cassation) search site. It was built for a graded project on the search term "kalp damar cerrahisi malpraktis" (cardiovascular surgery malpractice).
 
## How it works
1. Open the browser and search, then check the result count.
2. Scrape a page of 10 decisions.
3. Retry any failed rows, which are tracked in `temp_list`.
4. Check the saved count.
5. Move to the next or previous page. The page number is `(first_article - 1) // 10 + 1`.
6. Repeat until enough data is collected.
A separate step in the original project used Gemini to extract structured fields from the saved decisions and export them to Excel.
 
## Tools
Python, Selenium, BeautifulSoup, Jupyter. The extraction step used Gemini, Instructor, Pydantic and pandas.
 
## Status
The project is finished and is not maintained. The website has changed since then. The notebook is a cleaned-up, restructured version made with AI assistance, with some changes from the original code. It has not been verified on the live site.
 
## Data
No collected decisions are included.
 