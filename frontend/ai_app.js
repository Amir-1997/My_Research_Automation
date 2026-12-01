const API_BASE = (window.location.protocol === 'file:') 
    ? 'http://localhost:8001/api' 
    : window.location.origin + '/api';

let pollingInterval;
let currentFile = null;

const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const fileInfo = document.getElementById('file-info');
const fileNameDisplay = document.getElementById('file-name');
const btnProcess = document.getElementById('btn-process');
const statusSection = document.getElementById('status-section');
const errorMsg = document.getElementById('error-msg');
const downloadSection = document.getElementById('download-section');
const downloadBtn = document.getElementById('download-btn');
let currentJobId = null;

// Schema modal elements
const btnConfig = document.getElementById('btn-config');
const configModal = document.getElementById('config-modal');
const btnCloseModal = document.getElementById('btn-close-modal');
const btnAddParam = document.getElementById('btn-add-param');
const btnSaveSchema = document.getElementById('btn-save-schema');
const schemaContainer = document.getElementById('schema-container');

uploadZone.addEventListener('click', () => fileInput.click());

uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.style.backgroundColor = 'rgba(59, 130, 246, 0.1)';
});

uploadZone.addEventListener('dragleave', () => {
    uploadZone.style.backgroundColor = 'transparent';
});

uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.style.backgroundColor = 'transparent';
    if (e.dataTransfer.files.length) {
        handleFileSelection(e.dataTransfer.files[0]);
    }
});

fileInput.addEventListener('change', (e) => {
    if (e.target.files.length) {
        handleFileSelection(e.target.files[0]);
    }
});

function handleFileSelection(file) {
    if (!file.name.endsWith('.json') && !file.name.endsWith('.csv')) {
        alert("Please upload a .json or .csv file.");
        return;
    }
    currentFile = file;
    fileNameDisplay.textContent = file.name;
    fileInfo.classList.remove('hidden');
    statusSection.classList.add('hidden');
    errorMsg.classList.add('hidden');
}

btnProcess.addEventListener('click', async () => {
    if (!currentFile) return;
    
    errorMsg.classList.add('hidden');
    statusSection.classList.remove('hidden');
    downloadSection.classList.add('hidden');
    btnProcess.disabled = true;
    
    document.getElementById('status-text').textContent = 'Uploading File...';
    const apiKeyInput = document.getElementById('gemini-api-key').value.trim();
    if (!apiKeyInput) {
        alert("Please provide your Gemini API Key.");
        statusSection.classList.add('hidden');
        btnProcess.disabled = false;
        return;
    }
    
    const formData = new FormData();
    formData.append('file', currentFile);
    formData.append('api_key', apiKeyInput);
    
    const startIdx = document.getElementById('start-idx').value;
    const endIdx = document.getElementById('end-idx').value;
    if (startIdx) formData.append('start_idx', startIdx);
    if (endIdx) formData.append('end_idx', endIdx);
    
    try {
        const response = await fetch(`${API_BASE}/ai/upload`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error('Upload failed.');
        
        const data = await response.json();
        currentJobId = data.job_id;
        pollStatus(currentJobId); 
    } catch (err) {
        statusSection.classList.add('hidden');
        errorMsg.textContent = err.message;
        errorMsg.classList.remove('hidden');
        btnProcess.disabled = false;
    }
});

function pollStatus(jobId) {
    if (pollingInterval) clearInterval(pollingInterval);
    
    pollingInterval = setInterval(async () => {
        try {
            const res = await fetch(`${API_BASE}/status/${jobId}`);
            if (!res.ok) throw new Error('Status check failed');
            
            const status = await res.json();
            updateUI(status);
            
            if (status.done || status.error) {
                clearInterval(pollingInterval);
                btnProcess.disabled = false;
            }
        } catch (err) {
            console.error(err);
            clearInterval(pollingInterval);
            btnProcess.disabled = false;
        }
    }, 1500);
}

function updateUI(status) {
    const statusText = document.getElementById('status-text');
    const progressBar = document.getElementById('progress-bar');
    const scrapedCount = document.getElementById('scraped-count');

    statusText.textContent = status.message;
    scrapedCount.innerHTML = `${status.scraped} <span class="dim">/ ${status.total}</span>`;
    
    if (status.total > 0) {
        const percent = Math.min((status.scraped / status.total) * 100, 100);
        progressBar.style.width = `${percent}%`;
    }

    if (status.error) {
        errorMsg.textContent = status.message;
        errorMsg.classList.remove('hidden');
        document.getElementById('status-section').classList.add('hidden');
    }

    if (status.done && !status.error) {
        progressBar.style.width = '100%';
        progressBar.style.backgroundColor = '#2ecc71';
        statusText.classList.remove('glow');
        downloadSection.classList.remove('hidden');
    }
}

downloadBtn.addEventListener('click', () => {
    if (!currentJobId) return;
    const a = document.createElement('a');
    a.href = `${API_BASE}/download_ai_result/${currentJobId}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
});

// --- SCHEMA MANAGEMENT ---

btnConfig.addEventListener('click', async () => {
    configModal.classList.remove('hidden');
    await loadSchema();
});

btnCloseModal.addEventListener('click', () => {
    configModal.classList.add('hidden');
});

btnAddParam.addEventListener('click', () => {
    addSchemaRow();
});

btnSaveSchema.addEventListener('click', async () => {
    const rows = document.querySelectorAll('.schema-row');
    const schemaList = [];
    rows.forEach(row => {
        const name = row.querySelector('.param-name').value.trim();
        const desc = row.querySelector('.param-desc').value.trim();
        const valsStr = row.querySelector('.param-vals').value.trim();
        const examplesStr = row.querySelector('.param-examples').value.trim();
        const values = valsStr ? valsStr.split(',').map(v => v.trim()).filter(v => v) : [];
        const examples = examplesStr ? examplesStr.split(',').map(v => v.trim()).filter(v => v) : [];
        if (name) {
            schemaList.push({ name, description: desc, values, examples });
        }
    });

    try {
        const res = await fetch(`${API_BASE}/ai/schema`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(schemaList)
        });
        if (!res.ok) throw new Error("Failed to save schema");
        alert("Configuration saved successfully!");
        configModal.classList.add('hidden');
    } catch (err) {
        alert("Error saving configuration: " + err.message);
    }
});

async function loadSchema() {
    schemaContainer.innerHTML = '<p>Loading...</p>';
    try {
        const res = await fetch(`${API_BASE}/ai/schema`);
        const schemaList = await res.json();
        schemaContainer.innerHTML = '';
        if (schemaList && schemaList.length > 0) {
            schemaList.forEach(param => addSchemaRow(param));
        } else {
            addSchemaRow();
        }
    } catch (err) {
        schemaContainer.innerHTML = '<p style="color:red">Error loading schema</p>';
    }
}

function addSchemaRow(param = { name: '', description: '', values: [], examples: [] }) {
    const row = document.createElement('div');
    row.className = 'schema-row';
    row.style = 'display: flex; flex-direction: column; gap: 10px; border: 1px solid rgba(255,255,255,0.1); padding: 15px; border-radius: 8px; background: rgba(0,0,0,0.2);';
    
    const valuesStr = (param.values && param.values.length > 0) ? param.values.join(', ') : '';
    const examplesStr = (param.examples && param.examples.length > 0) ? param.examples.join(', ') : '';
    
    row.innerHTML = `
        <div style="width: 100%; display: flex; flex-direction: column; gap: 10px;">
            <input type="text" class="param-name" placeholder="Variable Name (e.g. city)" value="${param.name}" style="width: 100%; padding: 10px; border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; box-sizing: border-box; font-size: 15px; background: rgba(15,23,42,0.8); color: white;">
            <textarea class="param-desc" placeholder="Description for AI (e.g. The city where it happened)" style="width: 100%; padding: 10px; border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; resize: vertical; box-sizing: border-box; font-size: 15px; background: rgba(15,23,42,0.8); color: white;">${param.description}</textarea>
            <input type="text" class="param-vals" placeholder="Possible Values (comma-separated, e.g. Yes, No). Leave empty for free text." value="${valuesStr}" style="width: 100%; padding: 10px; border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; box-sizing: border-box; font-size: 15px; background: rgba(15,23,42,0.8); color: white;">
            <input type="text" class="param-examples" placeholder="Examples (comma-separated, e.g. Ordu, Samsun). Leave empty if none." value="${examplesStr}" style="width: 100%; padding: 10px; border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; box-sizing: border-box; font-size: 15px; background: rgba(15,23,42,0.8); color: white;">
        </div>
        <div style="display: flex; justify-content: flex-end; width: 100%; margin-top: 5px;">
            <button class="btn danger-btn btn-delete-row" style="padding: 6px 12px; font-size: 13px; width: 50%; box-shadow: none;">
                <i class="fas fa-trash"></i> Delete Parameter
            </button>
        </div>
    `;
    
    row.querySelector('.btn-delete-row').addEventListener('click', () => {
        row.remove();
    });
    
    schemaContainer.appendChild(row);
}
