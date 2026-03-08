import pytesseract
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
from pdf2image import convert_from_path
import os

# Point to your tesseract executable
pytesseract.pytesseract.tesseract_cmd = r'D:\EADJ\EADJ\tesseract.exe'
os.environ['TESSDATA_PREFIX'] = r'D:\EADJ\EADJ\tessdata'

def preprocess_image(img):
    """
    Multi-step image preprocessing to improve OCR accuracy for
    both printed AND handwritten documents.
    """
    # Step 1: Upscale small images (helps with low-res scans)
    width, height = img.size
    if width < 1500:
        scale = 1500 / width
        img = img.resize((int(width * scale), int(height * scale)), Image.LANCZOS)

    # Step 2: Convert to grayscale
    img = img.convert('L')

    # Step 3: Boost contrast (makes handwriting stand out)
    img = ImageEnhance.Contrast(img).enhance(2.5)

    # Step 4: Sharpen edges (helps letter recognition)
    img = img.filter(ImageFilter.SHARPEN)
    img = img.filter(ImageFilter.SHARPEN)  # Apply twice for stronger effect

    # Step 5: Denoise (smooth out scanner noise)
    img = img.filter(ImageFilter.MedianFilter(size=3))

    # Step 6: Brightness adjustment (normalize lighting)
    img = ImageEnhance.Brightness(img).enhance(1.2)

    return img

# ---------------------------------------------------------
# Type-specific demo texts for hackathon fallback
# ---------------------------------------------------------
DEMO_TEXTS = {
    "blood_test": """
    PATIENT NAME: Raj Kumar
    AGE: 35
    GENDER: Male
    DATE: 2026-03-07

    HEMOGLOBIN: 10.2 g/dL (Reference: 13 - 17)
    RBC COUNT: 4.2 million cells/uL (Reference: 4.5 - 5.9)
    WBC COUNT: 7500 cells/uL (Reference: 4000 - 11000)
    PLATELET COUNT: 180000 cells/uL (Reference: 150000 - 450000)
    TOTAL CHOLESTEROL: 220 mg/dL (Reference: 0 - 200)
    HDL CHOLESTEROL: 40 mg/dL (Reference: 40 - 59)
    LDL CHOLESTEROL: 150 mg/dL (Reference: 0 - 100)
    TRIGLYCERIDES: 190 mg/dL (Reference: 0 - 150)
    """,
    "radiology": """
    PATIENT NAME: Priya Sharma
    AGE: 42
    GENDER: Female
    DATE: 2026-03-07

    RADIOLOGY REPORT - CHEST X-RAY

    FINDINGS:
    The lungs show mild consolidation in the right lower lobe.
    There is no pleural effusion detected.
    No fracture or acute bony lesion is identified.
    Cardiac silhouette appears normal. No cardiomegaly.
    The mediastinum is normal in width.

    IMPRESSION:
    Mild consolidation in the right lower lobe, possibly representing early pneumonia.
    No acute fracture or pleural effusion.
    Clinical correlation recommended.
    """,
    "prescription": """
    PATIENT NAME: Arjun Mehta
    AGE: 55
    GENDER: Male
    DATE: 2026-03-07

    PRESCRIPTION

    1. Metformin 500mg - Twice daily (BD) - for 30 days
    2. Atorvastatin 20mg - Once daily (OD) at night - for 30 days
    3. Amlodipine 5mg - Once daily (OD) - for 30 days
    4. Omeprazole 20mg - Once daily (OD) before meals - for 14 days
    5. Aspirin 75mg - Once daily (OD) - for 30 days

    Doctor: Dr. Ramesh Kumar
    Clinic: City Medical Centre
    """
}

def _has_any_content(text):
    """Check if OCR text has meaningful content (not just whitespace/disclaimer)."""
    if not text or len(text.strip()) < 30:
        return False
    # Must have at least some alphanumeric words
    import re
    words = re.findall(r'[a-zA-Z]{3,}', text)
    return len(words) >= 5

def _detect_type_from_text(text):
    """Quick type detector based on keyword presence in raw OCR text."""
    text_lower = text.lower()
    radiology_kw = ['x-ray', 'xray', 'mri', 'ct scan', 'ultrasound', 'radiology',
                    'findings', 'impression', 'opacity', 'fracture', 'consolidation',
                    'lesion', 'no acute', 'lobe', 'radiograph', 'scan']
    prescription_kw = ['tablet', 'capsule', 'prescribed', 'dosage', 'syrup', 'mg',
                       'once daily', 'twice daily', 'od', 'bd', 'tds', 'prescription']
    blood_kw = ['hemoglobin', 'cholesterol', 'wbc', 'rbc', 'platelet', 'glucose',
                'triglyceride', 'hdl', 'ldl', 'g/dl', 'mg/dl', 'reference range']

    radiology_score = sum(1 for kw in radiology_kw if kw in text_lower)
    prescription_score = sum(1 for kw in prescription_kw if kw in text_lower)
    blood_score = sum(1 for kw in blood_kw if kw in text_lower)

    scores = {'radiology': radiology_score, 'prescription': prescription_score, 'blood_test': blood_score}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else 'blood_test'

def get_demo_text(report_type='blood_test'):
    """Returns appropriate demo text for the given report type."""
    return DEMO_TEXTS.get(report_type, DEMO_TEXTS['blood_test'])

def extract_text(file_path):
    """Extracts text from an image or PDF file."""
    # Check if Tesseract is available
    try:
        pytesseract.get_tesseract_version()
    except Exception:
        print("Tesseract not found. Using Demo Fallback...")
        return get_demo_text('blood_test')  # Will be overridden by app.py if needed

    if file_path.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff')):
        return extract_from_image(file_path)
    elif file_path.lower().endswith('.pdf'):
        return extract_from_pdf(file_path)
    else:
        return get_demo_text('blood_test')

def extract_from_image(image_path):
    """Extracts text from a single image with preprocessing."""
    try:
        img = Image.open(image_path)
        img = preprocess_image(img)  # Apply preprocessing
        # Use Tesseract with page segmentation mode 6 (uniform block of text)
        custom_config = r'--oem 3 --psm 6'
        text = pytesseract.image_to_string(img, config=custom_config)
        if not _has_any_content(text):
            print("OCR produced minimal content. Will use type-specific demo.")
            detected_type = 'blood_test'
            return f"__USE_DEMO__{detected_type}__"
        return text
    except Exception as e:
        print(f"OCR error: {e}")
        return "__USE_DEMO__blood_test__"

def extract_from_pdf(pdf_path):
    """Converts PDF pages to images and extracts text."""
    poppler_bin = r'C:\Users\Hp\Downloads\Release-25.12.0-0\Library\bin\poppler-25.12.0\Library\bin'

    if poppler_bin not in os.environ.get('PATH', ''):
        os.environ['PATH'] = poppler_bin + os.pathsep + os.environ.get('PATH', '')

    try:
        pages = convert_from_path(pdf_path, poppler_path=poppler_bin, dpi=300)  # High DPI for handwriting
        full_text = ""
        for i, page in enumerate(pages):
            page = preprocess_image(page)  # Preprocess each PDF page
            custom_config = r'--oem 3 --psm 6'
            text = pytesseract.image_to_string(page, config=custom_config)
            full_text += f"\n--- Page {i+1} ---\n{text}"

        if not _has_any_content(full_text):
            print("PDF OCR produced minimal content. Will trigger type-specific demo in app.")
            detected_type = _detect_type_from_text(full_text) if full_text.strip() else 'blood_test'
            return f"__USE_DEMO__{detected_type}__"
        return full_text
    except Exception as e:
        print(f"PDF error: {e}")
        return "__USE_DEMO__blood_test__"
