import re

# Reference values based on STRICT user requirements for the hackathon.
# Rules for Status:
# LOW -> below range
# HIGH / VERY HIGH -> above range
# NORMAL / OPTIMAL / NEAR OPTIMAL / PROTECTIVE -> within range or better
# BORDERLINE / BORDERLINE HIGH -> transitional concerns

REFERENCE_RANGES = {
    "hemoglobin": {"min": 13.0, "max": 17.0, "unit": "g/dL", "label": "13–17"},
    "wbc": {"min": 4000, "max": 11000, "unit": "cells/uL", "label": "4000–11000"},
    "rbc": {"min": 4.5, "max": 5.9, "unit": "million cells/uL", "label": "4.5–5.9"},
    # Platelet stored in raw cells/uL; k/uL values will be multiplied x1000 before comparison
    "platelets": {"min": 150000, "max": 450000, "unit": "cells/uL", "label": "150000–450000"},
}

def detect_abnormalities(extracted_data):
    """
    Compares extracted values with reference ranges using strict numeric comparison.
    Handles multi-tier Lipid ranges specifically based on user feedback.
    """
    analyzed_results = []
    
    for item in extracted_data:
        test_name = item['test_name'].lower().strip()
        value = item['value']
        unit = item['unit'].lower().strip()
        status = "NORMAL"
        ref_info = "Not Found"
        
        # 1. Check Standard Multi-Tier Tests (Lipids)
        if any(k in test_name for k in ["total cholesterol", "cholesterol"]) and "hdl" not in test_name and "ldl" not in test_name:
            ref_info = "<200"
            if value >= 240: status = "HIGH"
            elif value >= 200: status = "BORDERLINE HIGH"
            else: status = "NORMAL"
            
        elif "hdl" in test_name:
            ref_info = "40–59" # User requested exact display
            if value < 40: status = "LOW"
            elif value >= 60: status = "PROTECTIVE"
            else: status = "NORMAL" # 40-59 is Normal
            
        elif "ldl" in test_name:
            ref_info = "<100 optimal"
            if value >= 190: status = "VERY HIGH"
            elif value >= 160: status = "HIGH"
            elif value >= 130: status = "BORDERLINE HIGH"
            elif value >= 100: status = "NEAR OPTIMAL"
            else: status = "OPTIMAL" # Under 100 is Optimal
            
        elif any(k in test_name for k in ["triglyceride", "tri-glyceride"]):
            ref_info = "<150"
            if value >= 500: status = "VERY HIGH"
            elif value >= 200: status = "HIGH"
            elif value >= 150: status = "BORDERLINE HIGH"
            else: status = "NORMAL"
            
        # 2. Check Standard Basic Tests (Hemoglobin, WBC, RBC)
        elif "hemoglobin" in test_name:
            ref = REFERENCE_RANGES["hemoglobin"]
            if value < ref['min']: status = "LOW"
            elif value > ref['max']: status = "HIGH"
            else: status = "NORMAL"
            ref_info = ref['label']
            item['unit'] = "g/dL"

        elif "wbc" in test_name or "white blood" in test_name:
            ref = REFERENCE_RANGES["wbc"]
            # Conversion for comparison
            check_val = value * 1000 if "k/ul" in unit else value
            if check_val < ref['min']: status = "LOW"
            elif check_val > ref['max']: status = "HIGH"
            else: status = "NORMAL"
            ref_info = ref['label']
            item['unit'] = "cells/uL"

        elif "rbc" in test_name or "red blood" in test_name:
            ref = REFERENCE_RANGES["rbc"]
            if value < ref['min']: status = "LOW"
            elif value > ref['max']: status = "HIGH"
            else: status = "NORMAL"
            ref_info = ref['label']
            item['unit'] = "million cells/uL"
            item['test_name'] = "RBC Count"

        elif "platelet" in test_name or "plt" in test_name:
            ref = REFERENCE_RANGES["platelets"]
            # Accept k/uL (e.g. 180) or raw cells/uL (e.g. 180000)
            check_val = value * 1000 if value < 1000 and "k/ul" in unit else value
            if check_val < ref['min']: status = "LOW"
            elif check_val > ref['max']: status = "HIGH"
            else: status = "NORMAL"
            ref_info = "150000–450000"
            item['unit'] = "cells/uL"

        else:
            # Fallback to OCR parsed ranges
            if item.get('ref_range') and '-' in item['ref_range']:
                try:
                    clean_range = re.sub(r'[^0-9\-\.]', '', item['ref_range'])
                    parts = clean_range.split('-')
                    if len(parts) >= 2:
                        low = float(parts[0])
                        high = float(parts[1])
                        if value < low: status = "LOW"
                        elif value > high: status = "HIGH"
                        else: status = "NORMAL"
                        ref_info = f"{low}–{high}"
                except:
                    status = "NORMAL"
            else:
                status = "NORMAL"
                ref_info = item.get('ref_range', 'Not Found')
        
        analyzed_results.append({
            **item,
            "status": status,
            "reference": ref_info
        })
        
    return analyzed_results
