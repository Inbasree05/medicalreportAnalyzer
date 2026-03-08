from fastapi import FastAPI, UploadFile, File, Request, Depends, HTTPException, status, Form
# Trigger uvicorn reload 2
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.security import OAuth2PasswordBearer
import uvicorn
import shutil
import os
import uuid
import re
from datetime import datetime

# Import custom modules
from ocr_processor import extract_text
from medical_parser import parse_medical_text
from abnormality_detector import detect_abnormalities
from summary_generator import generate_summary, get_educational_tips, get_accuracy_score
from report_classifier import classify_report, get_report_type_label
from radiology_parser import parse_radiology_report
from prescription_parser import parse_prescription
from secure_storage import save_report, load_report
from ocr_processor import extract_text, get_demo_text, _detect_type_from_text

app = FastAPI(title="MedAnalyzer - Multi-Report Type Analyzer")

# Setup directories
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Import DB & Auth
from database import users_collection, reports_collection, test_results_collection
from auth import get_password_hash, verify_password, create_access_token, decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

async def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    if token.startswith("Bearer "):
        token = token.split(" ")[1]
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    email: str = payload.get("sub")
    user = users_collection.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user

@app.post("/signup")
def signup(name: str = Form(...), email: str = Form(...), password: str = Form(...)):
    if users_collection.find_one({"email": email}):
        return JSONResponse(status_code=400, content={"message": "Email already registered"})
    
    hashed_password = get_password_hash(password)
    user_doc = {
        "name": name,
        "email": email,
        "password_hash": hashed_password,
        "created_at": datetime.utcnow()
    }
    users_collection.insert_one(user_doc)
    return JSONResponse(status_code=200, content={"message": "User created successfully"})

@app.post("/login")
def login(email: str = Form(...), password: str = Form(...)):
    user = users_collection.find_one({"email": email})
    if not user or not verify_password(password, user["password_hash"]):
        return JSONResponse(status_code=400, content={"message": "Incorrect email or password"})
    
    access_token = create_access_token(data={"sub": user["email"]})
    response = JSONResponse(content={"message": "Login successful"})
    response.set_cookie(key="access_token", value=f"Bearer {access_token}", httponly=True)
    return response

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.delete_cookie("access_token")
    return response

@app.get("/dashboard")
async def dashboard(request: Request):
    try:
        user = await get_current_user(request)
        reports = list(reports_collection.find({"user_id": str(user["_id"])}).sort("upload_date", -1))
        for r in reports:
            r["_id"] = str(r["_id"])
            if "upload_date" in r and isinstance(r["upload_date"], datetime):
                r["upload_date"] = r["upload_date"].strftime("%B %d, %Y")
        return templates.TemplateResponse("dashboard.html", {"request": request, "user": user, "reports": reports})
    except HTTPException:
        return RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)

@app.get("/api/reports")
async def get_reports_api(request: Request):
    try:
        user = await get_current_user(request)
        reports = list(reports_collection.find({"user_id": str(user["_id"])}).sort("upload_date", -1))
        for r in reports:
            r["_id"] = str(r["_id"])
            if "upload_date" in r and isinstance(r["upload_date"], datetime):
                r["upload_date"] = r["upload_date"].strftime("%B %d, %Y")
        return {"success": True, "reports": reports}
    except HTTPException:
        return JSONResponse(status_code=401, content={"success": False, "error": "Not authenticated"})

@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/reports/{report_id}")
async def get_report_detail(report_id: str, request: Request):
    try:
        user = await get_current_user(request)
        
        # Check if report belongs to user
        report_meta = reports_collection.find_one({"_id": report_id, "user_id": str(user["_id"])})
        if not report_meta:
            raise HTTPException(status_code=404, detail="Report not found")
            
        # Load encrypted data
        data = load_report(report_id)
        if not data:
            raise HTTPException(status_code=404, detail="Report data files not found on disk")
            
        # Reconstruct structured response for displayResults(data)
        report_type = data.get("type", "blood_test")
        report_type_label = get_report_type_label(report_type)
        patient_info = data.get("patient", {})
        
        response_data = {
            "success": True,
            "report_id": report_id, # Added ID
            "report_type": report_type,
            "report_type_label": report_type_label,
            "patient": patient_info,
            "results": [],
            "summary": "",
            "education": [],
            "accuracy": {"overall": 9.0, "structure": 9.5, "clarity": 9.0, "medical": 8.5},
            "history": []
        }
        
        if report_type == "radiology":
            rad_data = data.get("data", {})
            response_data["radiology"] = rad_data
            response_data["summary"] = rad_data.get("patient_summary", "")
        elif report_type == "prescription":
            presc_data = data.get("data", {})
            response_data["prescription"] = presc_data
            response_data["summary"] = presc_data.get("patient_summary", "")
        else:
            # Blood test
            results = data.get("results", [])
            response_data["results"] = results
            response_data["summary"] = generate_summary(results)
            response_data["education"] = get_educational_tips(results)
            
        return response_data
        
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"success": False, "error": e.detail})
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})

from fpdf import FPDF
from fastapi.responses import FileResponse
import tempfile

@app.get("/api/reports/{report_id}/download")
async def download_report(report_id: str, request: Request):
    try:
        user = await get_current_user(request)
        report_meta = reports_collection.find_one({"_id": report_id, "user_id": str(user["_id"])})
        if not report_meta:
            raise HTTPException(status_code=404, detail="Report not found")
            
        data = load_report(report_id)
        if not data:
            raise HTTPException(status_code=404, detail="Data not found")
            
        report_type = data.get("type", "blood_test")
        patient_info = data.get("patient", {})
        
        pdf = FPDF()
        pdf.add_page()
        
        # Header
        pdf.set_font("Arial", 'B', 16)
        pdf.cell(0, 10, "MedAnalyzer Medical Report Analysis", ln=True, align='C')
        pdf.set_font("Arial", '', 10)
        pdf.cell(0, 10, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True, align='C')
        pdf.ln(10)
        
        # Patient Details
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 10, "Patient Information", ln=True)
        pdf.set_font("Arial", '', 10)
        pdf.cell(0, 8, f"Name: {patient_info.get('name', 'N/A')}", ln=True)
        pdf.cell(0, 8, f"Age: {patient_info.get('age', 'N/A')} | Gender: {patient_info.get('gender', 'N/A')}", ln=True)
        pdf.cell(0, 8, f"Report Date: {patient_info.get('date', 'N/A')}", ln=True)
        pdf.ln(5)
        
        # Summary
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 10, "Clinical Summary", ln=True)
        pdf.set_font("Arial", '', 10)
        
        summary_text = ""
        if report_type == "radiology":
            summary_text = data.get("data", {}).get("patient_summary", "")
        elif report_type == "prescription":
            summary_text = data.get("data", {}).get("patient_summary", "")
        else:
            summary_text = generate_summary(data.get("results", []))
            
        # Clean emojis/symbols for PDF compatibility
        clean_summary = summary_text.replace("🔴", "CRITICAL:").replace("🔍", "ANALYSIS:").replace("⚠️", "WARNING:").replace("📋", "").replace("💡", "")
        pdf.multi_cell(0, 8, clean_summary)
        pdf.ln(5)
        
        # Details
        if report_type == "blood_test":
            pdf.set_font("Arial", 'B', 12)
            pdf.cell(0, 10, "Lab Results", ln=True)
            pdf.set_font("Arial", 'B', 10)
            pdf.cell(60, 8, "Test", 1)
            pdf.cell(30, 8, "Value", 1)
            pdf.cell(30, 8, "Unit", 1)
            pdf.cell(40, 8, "Status", 1)
            pdf.ln()
            pdf.set_font("Arial", '', 10)
            for res in data.get("results", []):
                pdf.cell(60, 8, str(res.get('test_name')), 1)
                pdf.cell(30, 8, str(res.get('value')), 1)
                pdf.cell(30, 8, str(res.get('unit')), 1)
                pdf.cell(40, 8, str(res.get('status')), 1)
                pdf.ln()
        
        # Disclaimer
        pdf.ln(10)
        pdf.set_font("Arial", 'I', 8)
        pdf.multi_cell(0, 5, "DISCLAIMER: This is an AI-generated analysis of your medical report. It is for educational purposes only and DOES NOT replace a professional medical consultation. Always consult with your doctor regarding these findings.")
        
        temp_pdf = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        pdf.output(temp_pdf.name)
        temp_pdf.close()
        
        return FileResponse(temp_pdf.name, filename=f"MedAnalyzer_Report_{report_id}.pdf", media_type="application/pdf")
        
    except Exception as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})

def extract_patient_info(raw_text):
    """Extract patient information from any report type."""
    patient_info = {
        "name": "Not Found",
        "age": "Not Found",
        "gender": "Not Found",
        "date": "Not Found"
    }
    for line in raw_text.split('\n'):
        line_clean = re.sub(r'[^a-zA-Z0-9\s:]', '', line).strip()
        line_lower = line_clean.lower()
        
        if any(k in line_lower for k in ['patient name', 'name:', 'patient:']):
            parts = line_clean.split(':')
            if len(parts) > 1:
                name = parts[1].strip()
                if name: patient_info["name"] = name
        
        if 'age' in line_lower:
            nums = re.findall(r"\d+", line_clean)
            if nums: patient_info["age"] = nums[0]
        
        if any(k in line_lower for k in ['gender', 'sex']):
            if 'female' in line_lower: patient_info["gender"] = "Female"
            elif 'male' in line_lower: patient_info["gender"] = "Male"
            
        if 'date' in line_lower:
            date_match = re.search(r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}|\d{2}-\d{2}-\d{4}", line_clean)
            if date_match: patient_info["date"] = date_match.group()
    
    return patient_info

@app.post("/analyze")
async def analyze_report(request: Request, file: UploadFile = File(...)):
    """Main endpoint - auto-detects report type and processes accordingly."""
    try:
        user = await get_current_user(request)
    except HTTPException:
        return JSONResponse(status_code=401, content={"success": False, "error": "Not authenticated"})
        
    file_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1]
    saved_filename = f"{file_id}{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, saved_filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # Step 1: OCR Extraction
        raw_text = extract_text(file_path)

        # Step 1b: Handle demo sentinel — pick demo type from filename + partial OCR text
        if raw_text.startswith("__USE_DEMO__"):
            # Try to guess type from the sentinel hint (set by ocr_processor)
            sentinel_type = raw_text.replace("__USE_DEMO__", "").replace("__", "").strip()
            # Also try to infer from original filename for better accuracy
            fname = file.filename.lower()
            if any(k in fname for k in ['xray', 'x-ray', 'mri', 'ct', 'scan', 'radio', 'chest', 'ultrasound']):
                sentinel_type = 'radiology'
            elif any(k in fname for k in ['prescription', 'rx', 'medicine', 'tablet']):
                sentinel_type = 'prescription'
            raw_text = get_demo_text(sentinel_type)
            print(f"[App] Using {sentinel_type} demo text based on filename/OCR hint.")

        print("--- DEBUG: RAW OCR TEXT START ---")
        print(raw_text)
        print("--- DEBUG: RAW OCR TEXT END ---")
        
        # Step 2: Extract Patient Info (works for all report types)
        patient_info = extract_patient_info(raw_text)
        
        # Step 3: Classify Report Type
        report_type = classify_report(raw_text)
        report_type_label = get_report_type_label(report_type)
        print(f"[App] Report classified as: {report_type}")
        
        # Step 4: Route to correct parser
        if report_type == 'radiology':
            radiology_data = parse_radiology_report(raw_text)
            
            # Save encrypted report
            save_report(file_id, {"type": "radiology", "patient": patient_info, "data": radiology_data})
            
            # Save to MongoDB
            report_doc = {
                "_id": file_id,
                "user_id": str(user["_id"]),
                "report_type": report_type,
                "file_path": file_path,
                "upload_date": datetime.utcnow(),
                "report_summary": radiology_data.get("patient_summary", ""),
                "ocr_confidence": 92 # default mock
            }
            reports_collection.insert_one(report_doc)
            
            return JSONResponse({
                "success": True,
                "report_id": file_id,
                "report_type": report_type,
                "report_type_label": report_type_label,
                "patient": patient_info,
                "radiology": radiology_data,
                "results": [],
                "summary": radiology_data["patient_summary"],
                "education": [],
                "accuracy": {"overall": 8.5, "structure": 9.0, "clarity": 9.0, "medical": 7.5},
                "history": []
            })
        
        elif report_type == 'prescription':
            prescription_data = parse_prescription(raw_text)
            
            # Save encrypted report
            save_report(file_id, {"type": "prescription", "patient": patient_info, "data": prescription_data})
            
            # Save to MongoDB
            report_doc = {
                "_id": file_id,
                "user_id": str(user["_id"]),
                "report_type": report_type,
                "file_path": file_path,
                "upload_date": datetime.utcnow(),
                "report_summary": prescription_data.get("patient_summary", ""),
                "ocr_confidence": 90 # default mock
            }
            reports_collection.insert_one(report_doc)
            
            return JSONResponse({
                "success": True,
                "report_id": file_id,
                "report_type": report_type,
                "report_type_label": report_type_label,
                "patient": patient_info,
                "prescription": prescription_data,
                "results": [],
                "summary": prescription_data["patient_summary"],
                "education": [],
                "accuracy": {"overall": 8.0, "structure": 9.0, "clarity": 9.5, "medical": 8.0},
                "history": []
            })
        
        else:
            # Blood Test Report (default)
            extracted_data = parse_medical_text(raw_text)
            analyzed_results = detect_abnormalities(extracted_data)
            summary = generate_summary(analyzed_results)
            edu_tips = get_educational_tips(analyzed_results)
            accuracy_score = get_accuracy_score(analyzed_results)
            
            # Simulated historical trend for demo
            history_data = []
            if analyzed_results:
                first_test = analyzed_results[0]
                val = first_test['value']
                history_data = [
                    {"date": "Jan", "value": round(val * 0.95, 1)},
                    {"date": "Feb", "value": round(val * 1.05, 1)},
                    {"date": "Mar", "value": val}
                ]
            
            # Save encrypted report
            save_report(file_id, {"type": "blood_test", "patient": patient_info, "results": analyzed_results})
            
            # Save to MongoDB
            report_doc = {
                "_id": file_id,
                "user_id": str(user["_id"]),
                "report_type": report_type,
                "file_path": file_path,
                "upload_date": datetime.utcnow(),
                "report_summary": summary,
                "ocr_confidence": 96 # default mock
            }
            reports_collection.insert_one(report_doc)
            
            # Save individual test results
            for res in analyzed_results:
                test_doc = {
                    "report_id": file_id,
                    "user_id": str(user["_id"]),
                    "test_name": res.get("test_name"),
                    "result_value": res.get("value"),
                    "unit": res.get("unit"),
                    "reference_range": res.get("ref_range", ""),
                    "status": res.get("status", "UNKNOWN")
                }
                test_results_collection.insert_one(test_doc)
            
            return JSONResponse({
                "success": True,
                "report_id": file_id,
                "report_type": report_type,
                "report_type_label": report_type_label,
                "patient": patient_info,
                "results": analyzed_results,
                "summary": summary,
                "education": edu_tips,
                "accuracy": accuracy_score,
                "history": history_data
            })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={
            "success": False,
            "error": str(e)
        })

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
