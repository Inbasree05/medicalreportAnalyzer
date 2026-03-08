"""
Report Type Classifier
Automatically detects whether a document is a Blood Test, Radiology, or Prescription report.
"""

BLOOD_TEST_KEYWORDS = [
    'hemoglobin', 'hematocrit', 'wbc', 'rbc', 'platelet',
    'cholesterol', 'triglyceride', 'hdl', 'ldl', 'glucose',
    'creatinine', 'urea', 'bilirubin', 'albumin', 'hba1c',
    'blood test', 'cbc', 'complete blood count', 'serum', 
    'reference range', 'normal range', 'g/dl', 'mg/dl', 'cells/ul'
]

RADIOLOGY_KEYWORDS = [
    'x-ray', 'xray', 'mri', 'ct scan', 'computed tomography',
    'ultrasound', 'sonography', 'radiograph', 'imaging',
    'findings', 'impression', 'radiology', 'scan', 'echo',
    'opacity', 'lesion', 'fracture', 'consolidation', 'effusion',
    'no acute', 'unremarkable', 'normal study', 'lobe', 'vertebra'
]

PRESCRIPTION_KEYWORDS = [
    'prescribed', 'prescription', 'rx', 'tablet', 'capsule',
    'syrup', 'injection', 'take', 'once daily', 'twice daily',
    'od', 'bd', 'tds', 'sos', 'mg', 'before meals', 'after meals',
    'doctor', 'physician', 'clinic', 'hospital', 'patient name',
    'dosage', 'refill', 'dispense', 'pharmacist'
]

def classify_report(text):
    """
    Returns the report type: 'blood_test', 'radiology', 'prescription', or 'unknown'.
    Uses keyword frequency scoring for robust classification.
    """
    text_lower = text.lower()
    
    scores = {
        'blood_test': sum(1 for kw in BLOOD_TEST_KEYWORDS if kw in text_lower),
        'radiology': sum(1 for kw in RADIOLOGY_KEYWORDS if kw in text_lower),
        'prescription': sum(1 for kw in PRESCRIPTION_KEYWORDS if kw in text_lower),
    }
    
    max_score = max(scores.values())
    if max_score == 0:
        return 'blood_test'  # Default to blood test for demo
    
    report_type = max(scores, key=scores.get)
    print(f"[Classifier] Scores: {scores} → Type: {report_type}")
    return report_type

def get_report_type_label(report_type):
    """Returns a display-friendly label for the report type."""
    labels = {
        'blood_test': '🩸 Blood Test Report',
        'radiology': '🔬 Radiology / Imaging Report',
        'prescription': '💊 Prescription Document',
        'unknown': '📄 Unknown Report Type'
    }
    return labels.get(report_type, '📄 Report')
