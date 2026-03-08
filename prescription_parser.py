"""
Prescription Document Parser
Extracts medicines, dosage, frequency from typed AND handwritten prescriptions.
Uses fuzzy matching to handle OCR errors from handwritten text.
"""
import re

# Expanded medicine dictionary - 50+ common medicines
MEDICINE_INFO = {
    # Diabetes
    "metformin": {"use": "Controls blood sugar in type 2 diabetes.", "tip": "Take with meals to reduce stomach upset.", "category": "Diabetes"},
    "glipizide": {"use": "Stimulates the pancreas to produce more insulin.", "tip": "Take 30 minutes before meals.", "category": "Diabetes"},
    "glimepiride": {"use": "Lowers blood sugar by stimulating insulin release.", "tip": "Take with first meal of the day.", "category": "Diabetes"},
    "sitagliptin": {"use": "Helps control blood sugar levels.", "tip": "Can be taken with or without food.", "category": "Diabetes"},
    "insulin": {"use": "Controls blood sugar in diabetes.", "tip": "Rotate injection sites. Store in refrigerator.", "category": "Diabetes"},

    # Heart / Blood Pressure
    "amlodipine": {"use": "Lowers high blood pressure and relieves chest pain.", "tip": "Take at the same time every day.", "category": "Heart / BP"},
    "atenolol": {"use": "Treats high blood pressure and chest pain.", "tip": "Do not stop suddenly without doctor advice.", "category": "Heart / BP"},
    "lisinopril": {"use": "Relaxes blood vessels to lower blood pressure.", "tip": "May cause a dry cough — inform your doctor.", "category": "Heart / BP"},
    "losartan": {"use": "Lowers blood pressure by relaxing blood vessels.", "tip": "Stay hydrated. Avoid potassium supplements.", "category": "Heart / BP"},
    "ramipril": {"use": "Lowers blood pressure and protects the heart.", "tip": "Take at bedtime to reduce dizziness risk.", "category": "Heart / BP"},
    "telmisartan": {"use": "Controls blood pressure and reduces stroke risk.", "tip": "Can be taken with or without food.", "category": "Heart / BP"},
    "nifedipine": {"use": "Relaxes blood vessels and reduces chest pain.", "tip": "Avoid grapefruit juice.", "category": "Heart / BP"},
    "propranolol": {"use": "Slows heart rate and reduces blood pressure.", "tip": "Do not stop suddenly — taper dose with doctor.", "category": "Heart / BP"},

    # Cholesterol
    "atorvastatin": {"use": "Lowers bad cholesterol (LDL) levels.", "tip": "Best taken at night. Avoid grapefruit.", "category": "Cholesterol"},
    "rosuvastatin": {"use": "Lowers bad cholesterol and triglycerides.", "tip": "Can be taken at any time of day.", "category": "Cholesterol"},
    "simvastatin": {"use": "Reduces cholesterol and heart disease risk.", "tip": "Take in the evening for maximum effect.", "category": "Cholesterol"},

    # Blood Thinners
    "aspirin": {"use": "Prevents blood clots, reduces heart attack risk.", "tip": "Take with food to protect the stomach.", "category": "Blood Thinner / Pain"},
    "clopidogrel": {"use": "Prevents blood clots and reduces stroke risk.", "tip": "Do not stop without consulting your doctor.", "category": "Blood Thinner"},
    "warfarin": {"use": "Prevents blood clots (blood thinner).", "tip": "Regular INR blood tests required. Avoid vitamin K rich foods.", "category": "Blood Thinner"},

    # Pain / Fever
    "paracetamol": {"use": "Relieves mild to moderate pain and fever.", "tip": "Do not exceed 4 doses in 24 hours.", "category": "Pain / Fever"},
    "ibuprofen": {"use": "Reduces inflammation, pain, and fever.", "tip": "Always take with food to protect stomach.", "category": "Pain / Anti-Inflammatory"},
    "diclofenac": {"use": "Reduces pain and inflammation.", "tip": "Apply gel externally or take with food (tablets).", "category": "Pain / Anti-Inflammatory"},
    "tramadol": {"use": "Treats moderate to severe pain.", "tip": "May cause drowsiness. Do not drive after taking.", "category": "Pain Relief"},
    "codeine": {"use": "Relieves pain and suppresses cough.", "tip": "May cause constipation. Avoid alcohol.", "category": "Pain Relief"},

    # Antibiotics
    "amoxicillin": {"use": "Antibiotic for bacterial infections (ear, throat, chest).", "tip": "Complete the full course even if feeling better.", "category": "Antibiotic"},
    "azithromycin": {"use": "Antibiotic for respiratory, skin, and ear infections.", "tip": "Take on an empty stomach for better absorption.", "category": "Antibiotic"},
    "ciprofloxacin": {"use": "Antibiotic for urinary, respiratory, and skin infections.", "tip": "Drink plenty of water. Avoid antacids within 2 hours.", "category": "Antibiotic"},
    "doxycycline": {"use": "Antibiotic and anti-malarial medicine.", "tip": "Take with a full glass of water. Avoid lying down after.", "category": "Antibiotic"},
    "amoxicillin clavulanate": {"use": "Broad-spectrum antibiotic for harder-to-treat infections.", "tip": "Take with food to reduce stomach upset.", "category": "Antibiotic"},
    "augmentin": {"use": "Broad-spectrum antibiotic (amoxicillin + clavulanate).", "tip": "Take with food. Complete the full course.", "category": "Antibiotic"},
    "metronidazole": {"use": "Antibiotic for gut, dental, and anaerobic infections.", "tip": "Avoid alcohol completely while taking this medicine.", "category": "Antibiotic"},
    "cloxacillin": {"use": "Antibiotic for skin and bone infections.", "tip": "Take on an empty stomach 30–60 minutes before food.", "category": "Antibiotic"},
    "cefixime": {"use": "Antibiotic for urinary and respiratory infections.", "tip": "Can be taken with or without food.", "category": "Antibiotic"},
    "levofloxacin": {"use": "Broad-spectrum antibiotic.", "tip": "Avoid antacids. Stay hydrated.", "category": "Antibiotic"},

    # Digestive / Stomach
    "omeprazole": {"use": "Reduces stomach acid and treats acid reflux.", "tip": "Take 30 minutes before the first meal.", "category": "Digestive"},
    "pantoprazole": {"use": "Reduces stomach acid and treats acid reflux.", "tip": "Take 30–60 minutes before meals.", "category": "Digestive"},
    "ranitidine": {"use": "Reduces stomach acid production.", "tip": "Can be taken with or without food.", "category": "Digestive"},
    "domperidone": {"use": "Reduces nausea and vomiting.", "tip": "Take 15–30 minutes before meals.", "category": "Digestive"},
    "ondansetron": {"use": "Prevents nausea and vomiting.", "tip": "Can be dissolved under the tongue.", "category": "Digestive"},

    # Allergy / Respiratory
    "cetirizine": {"use": "Relieves allergy symptoms, hay fever, and hives.", "tip": "May cause drowsiness. Best taken at bedtime.", "category": "Allergy"},
    "loratadine": {"use": "Non-drowsy antihistamine for allergies.", "tip": "Takes 1–3 hours to work. Safe for daytime use.", "category": "Allergy"},
    "fexofenadine": {"use": "Non-drowsy antihistamine for allergy symptoms.", "tip": "Avoid fruit juice within 4 hours of taking.", "category": "Allergy"},
    "montelukast": {"use": "Controls asthma and relieves allergy symptoms.", "tip": "Take in the evening for best effect.", "category": "Allergy / Asthma"},
    "salbutamol": {"use": "Relieves asthma and breathing difficulty (reliever inhaler).", "tip": "Carry your inhaler at all times.", "category": "Asthma / Respiratory"},
    "budesonide": {"use": "Reduces airway inflammation in asthma (preventer).", "tip": "Rinse mouth after use to prevent thrush.", "category": "Asthma / Respiratory"},

    # Thyroid
    "levothyroxine": {"use": "Replaces thyroid hormone when thyroid is underactive.", "tip": "Take on empty stomach 30–60 mins before breakfast.", "category": "Thyroid"},

    # Vitamins / Supplements
    "vitamin d3": {"use": "Treats vitamin D deficiency; supports bones and immunity.", "tip": "Take with a fatty meal for better absorption.", "category": "Supplement"},
    "vitamin b12": {"use": "Treats B12 deficiency; supports nerves and red blood cells.", "tip": "Can be taken at any time of day.", "category": "Supplement"},
    "folic acid": {"use": "Essential for cell growth; important in pregnancy.", "tip": "Usually taken daily before and during pregnancy.", "category": "Supplement"},
    "calcium": {"use": "Strengthens bones and teeth.", "tip": "Take with vitamin D for better absorption.", "category": "Supplement"},
    "iron": {"use": "Treats iron deficiency anemia.", "tip": "Take with vitamin C (orange juice) to help absorption.", "category": "Supplement"},

    # CNS / Neuro
    "gabapentin": {"use": "Treats nerve pain and certain types of seizures.", "tip": "May cause dizziness. Do not drive until you know how it affects you.", "category": "Nerve / Neuro"},
    "pregabalin": {"use": "Treats nerve pain, fibromyalgia, and anxiety.", "tip": "Avoid alcohol. May cause weight gain.", "category": "Nerve / Neuro"},
    "amitriptyline": {"use": "Treats depression and nerve pain.", "tip": "Take at bedtime — causes drowsiness.", "category": "Antidepressant / Nerve"},

    # Skin
    "prednisolone": {"use": "Reduces inflammation in allergic reactions, asthma, and skin conditions.", "tip": "Take with food. Do not stop suddenly.", "category": "Steroid / Anti-Inflammatory"},
    "hydrocortisone": {"use": "Reduces skin inflammation and itching.", "tip": "Use sparingly. Avoid face unless prescribed.", "category": "Steroid / Skin"},
}

# Common OCR errors for medicine names (fuzzy matching)
OCR_CORRECTIONS = {
    "meformin": "metformin", "metfornin": "metformin", "metfomrin": "metformin",
    "amlodipin": "amlodipine", "amlodipln": "amlodipine",
    "atorvastin": "atorvastatin", "atorvastatin": "atorvastatin",
    "pantoprazol": "pantoprazole", "pantoprazole": "pantoprazole",
    "paracetamol": "paracetamol", "paracetomol": "paracetamol", "parcetamol": "paracetamol",
    "amoxycillin": "amoxicillin", "amoxiciliin": "amoxicillin",
    "azithromycin": "azithromycin", "azithromycin": "azithromycin",
    "cetirizin": "cetirizine", "cetrizine": "cetirizine",
    "omeprazol": "omeprazole", "omeprazle": "omeprazole",
    "levothyroxin": "levothyroxine",
    "asprin": "aspirin", "asiprin": "aspirin",
    "ibuprofein": "ibuprofen", "ibupropen": "ibuprofen",
}

FREQUENCY_MAP = {
    "od": "Once daily", "once daily": "Once daily", "once a day": "Once daily", "1-0-0": "Once daily (morning)",
    "bd": "Twice daily", "twice daily": "Twice daily", "twice a day": "Twice daily", "1-0-1": "Twice daily",
    "tds": "Three times daily", "three times": "Three times daily", "1-1-1": "Three times daily",
    "qds": "Four times daily", "four times": "Four times daily",
    "sos": "As needed (when required)", "prn": "As needed",
    "stat": "Immediately (one-time dose)",
    "hs": "At bedtime", "at night": "At bedtime", "nocte": "At bedtime",
    "ac": "Before meals", "before meals": "Before meals", "before food": "Before meals",
    "pc": "After meals", "after meals": "After meals", "after food": "After meals",
}

def _correct_ocr(word):
    """Correct common OCR mistakes in medicine names."""
    return OCR_CORRECTIONS.get(word.lower(), word.lower())

def _extract_dosage(line):
    """Extract dosage from a line."""
    match = re.search(r'(\d+\.?\d*)\s*(mg|ml|mcg|g|iu|units?)', line, re.IGNORECASE)
    return match.group(0) if match else "Dosage not specified"

def _extract_frequency(line):
    """Extract frequency from a line."""
    line_lower = line.lower()
    for key, readable in sorted(FREQUENCY_MAP.items(), key=lambda x: -len(x[0])):
        if key in line_lower:
            return readable
    return "As prescribed"

def _extract_duration(line):
    """Extract duration from a line."""
    match = re.search(r'(\d+)\s*(day|week|month)s?', line, re.IGNORECASE)
    return match.group(0).capitalize() if match else "As directed by doctor"

def _generic_medicine_extractor(text):
    """
    Fallback: extract ANY word followed by a dosage pattern.
    Catches medicines not in our dictionary.
    """
    pattern = re.compile(
        r'([A-Za-z][\w\s\-]{2,25}?)\s+(\d+\.?\d*\s*(?:mg|ml|mcg|g|iu))',
        re.IGNORECASE
    )
    generics = []
    seen = set()
    for match in pattern.finditer(text):
        name = match.group(1).strip().rstrip('0123456789').strip()
        dose = match.group(2).strip()
        name_clean = re.sub(r'\s+', ' ', name).strip()
        if len(name_clean) >= 3 and name_clean.lower() not in seen:
            seen.add(name_clean.lower())
            generics.append({
                "name": name_clean.capitalize(),
                "dosage": dose,
                "frequency": _extract_frequency(match.group(0)),
                "duration": "As directed by doctor",
                "category": "Medicine",
                "use": "Please consult your pharmacist or doctor for details on this medicine.",
                "tip": "Always follow your doctor's instructions for dosage and timing."
            })
    return generics

def parse_prescription(text):
    """
    Main prescription parser.
    1. Tries known medicine dictionary (with OCR corrections)
    2. Falls back to generic dosage-pattern extractor
    """
    medicines = []
    seen = set()
    
    lines = text.split('\n')
    for line in lines:
        if not line.strip() or len(line.strip()) < 3:
            continue
        line_lower = line.lower()
        
        # Try each word in the line as a potential medicine name (with OCR correction)
        words = re.findall(r'[a-zA-Z]+', line)
        for word in words:
            corrected = _correct_ocr(word)
            # Also try multi-word combinations (2 words)
            candidates = [corrected]
            
            for candidate in candidates:
                if candidate in MEDICINE_INFO and candidate not in seen:
                    seen.add(candidate)
                    info = MEDICINE_INFO[candidate]
                    medicines.append({
                        "name": candidate.capitalize(),
                        "dosage": _extract_dosage(line),
                        "frequency": _extract_frequency(line),
                        "duration": _extract_duration(line),
                        "category": info["category"],
                        "use": info["use"],
                        "tip": info["tip"]
                    })
                    break
        
        # Also check multi-word medicine names (e.g. "vitamin b12", "folic acid")
        for med_name in MEDICINE_INFO:
            if ' ' in med_name and med_name in line_lower and med_name not in seen:
                seen.add(med_name)
                info = MEDICINE_INFO[med_name]
                medicines.append({
                    "name": med_name.title(),
                    "dosage": _extract_dosage(line),
                    "frequency": _extract_frequency(line),
                    "duration": _extract_duration(line),
                    "category": info["category"],
                    "use": info["use"],
                    "tip": info["tip"]
                })

    # If dictionary lookup found nothing, use generic extractor
    if not medicines:
        print("[Prescription] No known medicines found. Using generic extractor.")
        medicines = _generic_medicine_extractor(text)

    # Generate patient-friendly summary
    if medicines:
        explanations = []
        for m in medicines[:3]:
            explanations.append(f"'{m['name']}' (which is used to {m['use'].lower().rstrip('.')})")
            
        explanation_text = " and ".join(explanations) if len(explanations) <= 2 else ", ".join(explanations[:-1]) + ", and " + explanations[-1]
        
        total = len(medicines)
        summary = (
            f"We found {total} medicine(s) in your prescription. For example, you have been prescribed {explanation_text}. "
            f"Please follow your doctor's instructions carefully for the exact dosage and timing."
        )
    else:
        summary = (
            "No specific medicines could be clearly extracted from this prescription. "
            "This may be due to handwriting clarity. Please consult your pharmacist "
            "for a detailed explanation of your prescribed medicines."
        )

    return {
        "type": "prescription",
        "medicines": medicines,
        "patient_summary": summary
    }
