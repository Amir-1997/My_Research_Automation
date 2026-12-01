# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'paths.py'
# Bytecode version: 3.11a7e (3495)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

import os
import sys
def get_app_root():
    """Get the root directory of the application."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def get_backend_dir():
    """Get the backend source directory (for internal assets)."""
    if getattr(sys, 'frozen', False):
        for sub in ['', '_internal']:
            path = os.path.join(sys._MEIPASS, sub, 'backend') if sub else os.path.join(sys._MEIPASS, 'backend')
            if os.path.exists(path):
                return path
        return os.path.join(sys._MEIPASS, 'backend')
    else:
        return os.path.join(get_app_root(), 'backend')
def get_frontend_dir():
    """Get the frontend source directory."""
    if getattr(sys, 'frozen', False):
        for sub in ['', '_internal']:
            path = os.path.join(sys._MEIPASS, sub, 'frontend') if sub else os.path.join(sys._MEIPASS, 'frontend')
            if os.path.exists(path):
                return path
        return os.path.join(sys._MEIPASS, 'frontend')
    else:
        return os.path.join(get_app_root(), 'frontend')
def get_data_dir():
    """Get the directory where user data should be stored."""
    data_dir = os.path.join(get_app_root(), 'user_data')
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)
    return data_dir
def get_db_path():
    return os.path.join(get_data_dir(), 'yargitay_database.json')
def get_schema_path():
    return os.path.join(get_data_dir(), 'ai_schema.json')
def get_exports_dir():
    path = os.path.join(get_data_dir(), 'exports')
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)
    return path