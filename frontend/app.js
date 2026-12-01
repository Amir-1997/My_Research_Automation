const API_BASE = (window.location.protocol === 'file:') 
    ? 'http://127.0.0.1:8001/api' 
    : window.location.origin + '/api';


let pollingInterval;
let globalFailures = [];

async function executeBackendCommand(endpoint, bodyData = {}) {
    const errorMsg = document.getElementById('error-msg');
    const statusSection = document.getElementById('status-section');
    const btnNext = document.getElementById('btn-next');
    const btnPrev = document.getElementById('btn-prev');
    const btnScrape = document.getElementById('btn-scrape');
    
    errorMsg.classList.add('hidden');
    statusSection.classList.remove('hidden');
    
    if (endpoint === 'browser/start') {
        globalFailures = [];
        const failedCard = document.getElementById('failed-articles-card');
        if (failedCard) failedCard.style.display = 'none';
        const failedList = document.getElementById('failed-articles-list');
        if (failedList) failedList.textContent = 'None';
    }
    
    btnNext.disabled = true;
    if (btnPrev) btnPrev.disabled = true;
    btnScrape.disabled = true;
    const btnScrapeSingle = document.getElementById('btn-scrape-single');
    if (btnScrapeSingle) btnScrapeSingle.disabled = true;
    const btnQuit = document.getElementById('btn-quit');
    if (btnQuit) btnQuit.disabled = false;
    const btnCurate = document.getElementById('btn-curate');
    if (btnCurate) btnCurate.disabled = true;
    
    document.getElementById('status-text').textContent = 'Connecting to Server...';
    document.getElementById('progress-bar').style.width = '5%';
    
    try {
        const response = await fetch(`${API_BASE}/${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(bodyData)
        });

        if (!response.ok) throw new Error('Failed backend command: ' + endpoint);
        
        const data = await response.json();
        pollStatus(data.job_id); 
    } catch (err) {
        statusSection.classList.add('hidden');
        errorMsg.textContent = err.message;
        errorMsg.classList.remove('hidden');
        window.currentCuratingIdx = null;
        btnNext.disabled = false;
        if (btnPrev) btnPrev.disabled = false;
        btnScrape.disabled = false;
        const btnScrapeSingle = document.getElementById('btn-scrape-single');
        if (btnScrapeSingle) btnScrapeSingle.disabled = false;
        const btnQuit = document.getElementById('btn-quit');
        if (btnQuit) btnQuit.disabled = true;
        const btnCurate = document.getElementById('btn-curate');
        if (btnCurate) btnCurate.disabled = false;
    }
}

document.getElementById('btn-start').addEventListener('click', () => {
    const term = document.getElementById('search-term').value.trim();
    if (!term) return alert('Please enter a search term!');
    executeBackendCommand('browser/start', { search_term: term });
});

document.getElementById('btn-scrape').addEventListener('click', () => {
    const term = document.getElementById('search-term').value.trim();
    let pages = parseInt(document.getElementById('pages-to-scrape').value);
    if (isNaN(pages) || pages < 1 || pages > 5) {
        alert("Please set pages between 1 and 5.");
        return;
    }
    if (!term) return alert('Please enter a search term!');
    executeBackendCommand('browser/scrape_current', { search_term: term, pages: pages });
});

document.getElementById('btn-next').addEventListener('click', () => {
    executeBackendCommand('browser/swipe_next', {});
});

document.getElementById('btn-prev')?.addEventListener('click', () => {
    executeBackendCommand('browser/swipe_prev', {});
});

document.getElementById('btn-scrape-single')?.addEventListener('click', () => {
    const term = document.getElementById('search-term').value.trim();
    if (!term) return alert('Please enter a search term!');
    let rowId = parseInt(document.getElementById('single-row-id').value);
    if (isNaN(rowId) || rowId < 1 || rowId > 10) {
        alert("Please specify a row id strictly between 1 and 10 (inclusive).");
        return;
    }
    window.currentCuratingRow = rowId;
    executeBackendCommand('browser/scrape_single', { search_term: term, row_id: rowId });
});

document.getElementById('btn-curate')?.addEventListener('click', () => {
    const term = document.getElementById('search-term').value.trim();
    if (!term) return alert('Please enter a search term!');
    const targetIdx = document.getElementById('curate-idx').value.trim();
    if (!targetIdx) return alert('Please enter the exact HTML ID/Index of the article to curate.');
    
    // Attempting to deduce row based on last digit for UI tracking
    const lastChar = targetIdx.slice(-1);
    let deducedRow = parseInt(lastChar);
    if (isNaN(deducedRow)) deducedRow = 1;
    if (deducedRow === 0) deducedRow = 10;
    window.currentCuratingRow = deducedRow;

    executeBackendCommand('browser/curate', { search_term: term, idx: targetIdx });
});

document.getElementById('btn-quit')?.addEventListener('click', async () => {
    document.getElementById('status-text').textContent = "Requesting loop termination...";
    try {
        const res = await fetch(`${API_BASE}/browser/stop`, { method: 'POST' });
        if (!res.ok) throw new Error('Failed to send stop command');
        document.getElementById('btn-quit').disabled = true;
    } catch (err) {
        console.error(err);
        alert('Could not stop loop: ' + err.message);
    }
});

function pollStatus(jobId) {
    if (pollingInterval) clearInterval(pollingInterval);
    
    pollingInterval = setInterval(async () => {
        try {
            const res = await fetch(`${API_BASE}/status/${jobId}`);
            if (!res.ok) throw new Error('Status check failed');
            
            const status = await res.json();
            updateUI(status, jobId);
            
            if (status.done || status.error) {
                clearInterval(pollingInterval);
                document.getElementById('btn-next').disabled = false;
                const pBtn = document.getElementById('btn-prev');
                if (pBtn) pBtn.disabled = false;
                document.getElementById('btn-scrape').disabled = false;
                const sBtn = document.getElementById('btn-scrape-single');
                if (sBtn) sBtn.disabled = false;
                const qBtn = document.getElementById('btn-quit');
                if (qBtn) qBtn.disabled = true;
                const cBtn = document.getElementById('btn-curate');
                if (cBtn) cBtn.disabled = false;
                if (!status.error) {
                    fetchDatabaseSummary();
                }
            }
        } catch (err) {
            console.error(err);
            clearInterval(pollingInterval);
            document.getElementById('btn-next').disabled = false;
            const pBtn = document.getElementById('btn-prev');
            if (pBtn) pBtn.disabled = false;
            document.getElementById('btn-scrape').disabled = false;
            const sBtn = document.getElementById('btn-scrape-single');
            if (sBtn) sBtn.disabled = false;
            const qBtn = document.getElementById('btn-quit');
            if (qBtn) qBtn.disabled = true;
            const cBtn = document.getElementById('btn-curate');
            if (cBtn) cBtn.disabled = false;
        }
    }, 1000);
}

function updateUI(status, jobId) {
    const statusText = document.getElementById('status-text');
    const progressBar = document.getElementById('progress-bar');
    const scrapedCount = document.getElementById('scraped-count');
    const errorMsg = document.getElementById('error-msg');
    const lastScrapedId = document.getElementById('last-scraped-id');

    statusText.textContent = status.message;
    scrapedCount.innerHTML = `${status.scraped} <span class="dim">/ ${status.total}</span>`;
    
    if (status.last_scraped_id && status.last_scraped_id !== "None") {
        lastScrapedId.textContent = status.last_scraped_id;
    }
    
    if (status.total > 0) {
        const percent = Math.min((status.scraped / status.total) * 100, 100);
        progressBar.style.width = `${percent}%`;
    } else if (status.done && status.total === 0) {
        progressBar.style.width = `100%`;
    }

    if (status.error) {
        errorMsg.textContent = status.message;
        errorMsg.classList.remove('hidden');
        document.getElementById('status-section').classList.add('hidden');
    }

    if (status.unrecoverable_failures && status.unrecoverable_failures.length > 0) {
        status.unrecoverable_failures.forEach(fail => {
            if (!globalFailures.find(gf => String(gf.idx) === String(fail.idx))) {
                globalFailures.push(fail);
            }
        });
    }

    if (status.done && !status.error) {
        progressBar.style.width = '100%';
        progressBar.style.backgroundColor = '#2ecc71';
        statusText.classList.remove('glow');
        
        if (window.currentCuratingRow) {
            globalFailures = globalFailures.filter(f => String(f.row) !== String(window.currentCuratingRow));
            window.currentCuratingRow = null; 
        }
        
        const failedCard = document.getElementById('failed-articles-card');
        const failedList = document.getElementById('failed-articles-list');
        
        if (failedCard && failedList) {
            if (globalFailures.length > 0) {
                failedCard.style.display = 'flex';
                failedList.innerHTML = globalFailures.map(f => `Row ${f.row} (ID: ${f.idx})`).join('<br>');
            } else {
                failedCard.style.display = 'none';
            }
        }
    }
}

// DATABASE MANAGER LOGIC
async function fetchDatabaseSummary() {
    try {
        const res = await fetch(`${API_BASE}/database/summary`);
        if (!res.ok) throw new Error('Failed to fetch DB summary');
        const data = await res.json();
        renderDatabaseList(data.summary);
    } catch (err) {
        console.error("DB Fetch Error:", err);
        const statusText = document.getElementById('status-text');
        if (statusText) {
            statusText.textContent = "Error: Cannot connect to Backend (Port 8001 is closed or crashing).";
            statusText.style.color = "red";
            statusText.classList.remove('glow');
        }
    }
}

function renderDatabaseList(summary) {
    const dbList = document.getElementById('db-list');
    dbList.innerHTML = '';

    if (Object.keys(summary).length === 0) {
        dbList.innerHTML = '<p class="empty-db">Database is currently empty.</p>';
        return;
    }

    for (const [term, data] of Object.entries(summary)) {
        const item = document.createElement('div');
        item.className = 'db-item';
        
        item.innerHTML = `
            <div class="db-item-info">
                <strong>${term}</strong> 
                <span class="badge ${data.fully_ai_processed ? 'badge-ai' : 'badge-raw'}">${data.count} items</span>
            </div>
            <div class="db-item-actions">
                <button class="btn neutral-btn download-json-btn" style="padding: 6px 12px; font-size: 0.8rem;" data-term="${term}" title="Download Raw JSON">
                    <i class="fas fa-file-code"></i> JSON
                </button>
                <button class="btn success-btn download-csv-btn" style="padding: 6px 12px; font-size: 0.8rem;" data-term="${term}" title="Download Raw CSV">
                    <i class="fas fa-file-csv"></i> CSV
                </button>
                <button class="btn danger-btn delete-btn" style="padding: 6px 12px; font-size: 0.8rem;" data-term="${term}" title="Delete Term">
                    <i class="fas fa-trash-alt"></i> Delete
                </button>
            </div>
        `;
        dbList.appendChild(item);
    }

    document.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const term = e.currentTarget.getAttribute('data-term');
            deleteTerm(term);
        });
    });

    document.querySelectorAll('.download-json-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const term = e.currentTarget.getAttribute('data-term');
            downloadRawJSON(term);
        });
    });

    document.querySelectorAll('.download-csv-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const term = e.currentTarget.getAttribute('data-term');
            downloadRawCSV(term);
        });
    });
}

function downloadRawJSON(term) {
    const aJson = document.createElement('a');
    aJson.href = `${API_BASE}/database/${encodeURIComponent(term)}`;
    aJson.download = `${term}_raw.json`;
    document.body.appendChild(aJson);
    aJson.click();
    document.body.removeChild(aJson);
}

function downloadRawCSV(term) {
    const aCsv = document.createElement('a');
    aCsv.href = `${API_BASE}/database/csv/${encodeURIComponent(term)}`;
    aCsv.download = `${term}_raw.csv`;
    document.body.appendChild(aCsv);
    aCsv.click();
    document.body.removeChild(aCsv);
}

async function deleteTerm(term) {
    if (!confirm(`Are you sure you want to completely delete all data for '${term}'?`)) return;

    try {
        const res = await fetch(`${API_BASE}/database/${encodeURIComponent(term)}`, {
            method: 'DELETE'
        });
        if (!res.ok) throw new Error('Failed to delete term');
        fetchDatabaseSummary();
    } catch (err) {
        alert(err.message);
    }
}

document.getElementById('refresh-db-btn').addEventListener('click', fetchDatabaseSummary);

window.addEventListener('DOMContentLoaded', fetchDatabaseSummary);
