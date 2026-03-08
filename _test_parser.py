from medical_parser import parse_medical_text
from abnormality_detector import detect_abnormalities

# Simulate exactly the multi-line / columnar format produced by OCR on real PDFs
sample = """
PATIENT NAME: Test Patient
AGE: 45
GENDER: Female
DATE: 2026-03-08

WBC Count
7500
cells/uL
4000 - 11000

Platelet Count
180000
cells/uL
150000 - 450000

Total Cholesterol
220
mg/dL
< 200

HDL Cholesterol
40
mg/dL
> 50

LDL Cholesterol
150
mg/dL
< 130

Triglycerides
190
mg/dL
< 150

Doctor Notes: Patient may have mild anemia. Diet improvement suggested. Follow-up recommended.
"""

parsed = parse_medical_text(sample)
print(f"Parsed {len(parsed)} tests:")
for r in parsed:
    print(f"  {r['test_name']} | {r['value']} | {r['unit']} | ref: {r['ref_range']}")

print()
analyzed = detect_abnormalities(parsed)
print("After abnormality detection:")
for r in analyzed:
    print(f"  {r['test_name']} | {r['value']} {r['unit']} | ref: {r['reference']} | status: {r['status']}")
