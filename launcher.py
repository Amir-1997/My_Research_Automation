# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'launcher.py'
# Bytecode version: 3.11a7e (3495)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
import sys
import webbrowser
import threading
import time
import shutil
import multiprocessing
import urllib.request
import traceback
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
def initialize_data():
    """Copy default data files if they don\'t exist in user_data."""
    from backend.paths import get_data_dir, get_db_path, get_schema_path, get_backend_dir
    data_dir = get_data_dir()
    backend_src = get_backend_dir()
    files_to_sync = {'ai_schema.json': get_schema_path(), 'yargitay_database.json': get_db_path(), 'test_json.json': os.path.join(data_dir, 'test_json.json')}
    for filename, target_path in files_to_sync.items():
        if not os.path.exists(target_path):
            src_path = os.path.join(backend_src, filename)
            if os.path.exists(src_path):
                print(f'Initializing {filename}...')
                shutil.copy2(src_path, target_path)
def start_server():
    try:
        import uvicorn
        from backend.main import app
        print('Starting backend server on http://127.0.0.1:8001')
        uvicorn.run(app, host='127.0.0.1', port=8001, log_level='info', access_log=False)
    except Exception as e:
        print(f'\n[CRITICAL ERROR] Backend failed to start: {e}')
        with open('launcher_crash.log', 'w') as f:
            f.write(traceback.format_exc())
        input('\nPress Enter to exit...')
        sys.exit(1)
def is_server_ready(url, timeout=30):
    # irreducible cflow, using cdg fallback
    """Wait for the server to respond to a GET request."""
    # ***<module>.is_server_ready: Failure: Compilation Error
    start_time = time.time()
    while time.time() - start_time < timeout:
        with urllib.request.urlopen(url) as response:
            if response.status == 200:
                return True
                        except Exception:
                            time.sleep(1)
                                    return False
if __name__ == '__main__':
    multiprocessing.freeze_support()
    print('============================================================')
    print('  Yargitay Scraper & AI Engine - Starting...')
    print('============================================================')
    try:
        initialize_data()
    except Exception as e:
        print(f'Warning: Data initialization failed: {e}')
    from backend.paths import get_frontend_dir
    frontend_dir = get_frontend_dir()
    if not os.path.exists(os.path.join(frontend_dir, 'index.html')):
        print(f'\n[ERROR] Frontend files not found at: {frontend_dir}')
        print('Please ensure the \'frontend\' folder is in the same directory as the EXE.')
        input('\nPress Enter to exit...')
        sys.exit(1)
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    print('Waiting for engine to initialize (this may take 10-20 seconds)...')
    if is_server_ready('http://127.0.0.1:8001'):
        print('Engine ready! Opening browser...')
        webbrowser.open('http://127.0.0.1:8001')
    else:
        print('\n[ERROR] Engine timed out or failed to start.')
        print('Please check launcher_crash.log if it exists.')
        input('\nPress Enter to exit...')
        sys.exit(1)
    print('\n============================================================')
    print('  APPLICATION IS RUNNING')
    print('  - Keep this window open while using the app.')
    print('  - You can close the app by closing this window.')
    print('============================================================\n')
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print('Shutting down...')
        sys.exit(0)