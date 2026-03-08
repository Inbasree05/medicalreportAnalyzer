from medical_parser import parse_medical_text
from abnormality_detector import detect_abnormalities
from summary_generator import generate_summary, get_educational_tips

def test_pipeline():
    test_text = """
    PATIENT REPORT: John Doe
    DATE: 2026-03-07
    
    HEMOGLOBIN: 10.5 g/dL (Reference: 13.5 - 17.5)
    BLOOD GLUCOSE: 115 mg/dL (Reference: 70 - 100)
    CHOLESTEROL: 180 mg/dL (Reference: < 200)
    WBC COUNT: 6.5 k/uL (Reference: 4.5 - 11.0)
    """
    
    print("--- STEP 1: PARSING ---")
    extracted = parse_medical_text(test_text)
    for item in extracted:
        print(f"Detected: {item['test_name']} = {item['value']} {item['unit']} (Ref: {item['ref_range']})")
        
    print("\n--- STEP 2: ABNORMALITY DETECTION ---")
    analyzed = detect_abnormalities(extracted)
    for item in analyzed:
        print(f"{item['test_name']}: {item['status']} (Ref: {item['reference']})")
        
    print("\n--- STEP 3: SUMMARY GENERATION ---")
    summary = generate_summary(analyzed)
    print(f"Summary: {summary}")
    
    print("\n--- STEP 4: EDUCATIONAL TIPS ---")
    tips = get_educational_tips(analyzed)
    for tip in tips:
        print(f"Tip for {tip['topic']}: {tip['meaning']}")

if __name__ == "__main__":
    test_pipeline()
