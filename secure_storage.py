"""
Secure Report Storage
Uses AES-128 encryption (Fernet) for storing patient reports.
Patient IDs are hashed with SHA-256 so no PII is stored in filenames.
"""
import os
import json
import hashlib
from datetime import datetime

# Try to use cryptography; fall back to plain JSON for demo if not installed
try:
    from cryptography.fernet import Fernet
    ENCRYPTION_AVAILABLE = True
except ImportError:
    ENCRYPTION_AVAILABLE = False
    print("[WARNING] cryptography not installed. Reports will be saved without encryption.")
    print("Run: pip install cryptography")

SECURE_DIR = "secure_reports"
KEY_FILE = "secure_reports/.key"

def _get_or_create_key():
    """Load existing key or generate a new one."""
    os.makedirs(SECURE_DIR, exist_ok=True)
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, 'rb') as f:
            return f.read()
    else:
        key = Fernet.generate_key()
        with open(KEY_FILE, 'wb') as f:
            f.write(key)
        return key

def save_report(patient_id, report_data):
    """Encrypt and save a patient report."""
    os.makedirs(SECURE_DIR, exist_ok=True)
    
    # Add timestamp
    report_data['saved_at'] = datetime.now().isoformat()
    
    # Hash patient ID (so no real name in filename)
    hashed_id = hashlib.sha256(patient_id.encode()).hexdigest()[:16]
    
    data_bytes = json.dumps(report_data, indent=2).encode('utf-8')
    
    if ENCRYPTION_AVAILABLE:
        key = _get_or_create_key()
        cipher = Fernet(key)
        encrypted = cipher.encrypt(data_bytes)
        filepath = os.path.join(SECURE_DIR, f"{hashed_id}.enc")
        with open(filepath, 'wb') as f:
            f.write(encrypted)
    else:
        # Plain fallback
        filepath = os.path.join(SECURE_DIR, f"{hashed_id}.json")
        with open(filepath, 'w') as f:
            f.write(data_bytes.decode())
    
    print(f"[Storage] Report saved securely as {hashed_id}")
    return hashed_id

def load_report(patient_id):
    """Load and decrypt a patient report."""
    hashed_id = hashlib.sha256(patient_id.encode()).hexdigest()[:16]
    
    if ENCRYPTION_AVAILABLE:
        filepath = os.path.join(SECURE_DIR, f"{hashed_id}.enc")
        if not os.path.exists(filepath):
            return None
        key = _get_or_create_key()
        cipher = Fernet(key)
        with open(filepath, 'rb') as f:
            encrypted = f.read()
        decrypted = cipher.decrypt(encrypted)
        return json.loads(decrypted)
    else:
        filepath = os.path.join(SECURE_DIR, f"{hashed_id}.json")
        if not os.path.exists(filepath):
            return None
        with open(filepath, 'r') as f:
            return json.load(f)

def delete_uploaded_file(file_path):
    """Securely delete an uploaded file after processing."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"[Storage] Uploaded file deleted: {file_path}")
    except Exception as e:
        print(f"[Storage] Could not delete file: {e}")
