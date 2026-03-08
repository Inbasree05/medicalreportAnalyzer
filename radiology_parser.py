"""
Radiology Report Parser
Handles X-ray, MRI, CT Scan, Ultrasound reports.
"""

RADIOLOGY_TERMS = {
    "fracture": "a broken or cracked bone",
    "lesion": "an area of abnormal tissue that may need further evaluation",
    "effusion": "fluid buildup in a body cavity (e.g., around the lungs or joints)",
    "consolidation": "an area of lung tissue filled with fluid or pus, often indicating infection",
    "opacity": "an area appearing white on imaging, possibly indicating fluid, infection, or a mass",
    "mass": "a lump or growth that requires further evaluation to determine its nature",
    "inflammation": "swelling or redness in a body area indicating the immune response",
    "herniation": "when tissue bulges out of its normal position (e.g., a slipped disc)",
    "edema": "swelling caused by excess fluid trapped in the body's tissues",
    "atrophy": "a reduction in the size of a body part, often due to disease or lack of use",
    "stenosis": "narrowing of a passage or opening in the body",
    "calcification": "calcium deposits in soft tissue, sometimes a normal finding but may need review",
    "cardiomegaly": "an enlarged heart, which may indicate an underlying heart condition",
    "pleural effusion": "fluid buildup around the lungs, which can cause breathing difficulty",
    "pneumonia": "an infection that inflames the air sacs in one or both lungs",
    "no acute": "nothing urgently abnormal was detected in this scan",
    "normal": "no concerning abnormalities were found in this imaging study",
    "unremarkable": "no significant abnormalities were detected — this is a positive result",
}

SEVERITY_KEYWORDS = {
    "high": ["mass", "fracture", "hemorrhage", "embolism", "rupture", "malignant", "carcinoma", "tumor"],
    "medium": ["effusion", "consolidation", "herniation", "edema", "lesion", "stenosis"],
    "normal": ["no acute", "normal", "unremarkable", "clear"]
}

def parse_radiology_report(text):
    """Extract key sections and terms from a radiology report."""
    findings = []
    impressions = []
    section = None
    
    lines = text.split('\n')
    for line in lines:
        line_stripped = line.strip()
        line_lower = line_stripped.lower()
        
        if 'finding' in line_lower:
            section = 'findings'
        elif any(k in line_lower for k in ['impression', 'conclusion', 'summary']):
            section = 'impression'
        elif section == 'findings' and line_stripped and len(line_stripped) > 5:
            findings.append(line_stripped)
        elif section == 'impression' and line_stripped and len(line_stripped) > 5:
            impressions.append(line_stripped)
    
    # Detect medical terms and their plain-language explanations
    detected_terms = []
    severity = "NORMAL"
    text_lower = text.lower()
    
    for term, explanation in RADIOLOGY_TERMS.items():
        if term in text_lower:
            detected_terms.append({"term": term.title(), "explanation": explanation})
    
    # Determine severity
    for sev, keywords in SEVERITY_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            severity = sev.upper()
            break
    
    # Generate patient-friendly summary
    if not detected_terms or any(t['term'].lower() in ['no acute', 'normal', 'unremarkable'] for t in detected_terms):
        patient_summary = "Your imaging report appears to show no significant abnormalities. This is generally a reassuring result. Always review findings with your doctor for a complete understanding."
    else:
        term_names = ", ".join([t['term'] for t in detected_terms[:3]])
        patient_summary = f"Your imaging report mentions findings including {term_names}. These terms can sound alarming but often require further clinical evaluation to determine their significance. Please review these findings with your doctor, who can explain what they mean for your specific health situation."
    
    return {
        "type": "radiology",
        "findings": findings or ["Findings section not clearly identified in the report."],
        "impression": impressions or ["Impression section not clearly identified in the report."],
        "detected_terms": detected_terms,
        "severity": severity,
        "patient_summary": patient_summary
    }
