RED_FLAG_KEYWORDS = [
    "mass", "lesion", "edema", "shift", "effacement", 
    "opacity", "nodule", "fracture", "hemorrhage", "enhancement"
]

ANALOGIES = {
    "mass": "a lump or growth that needs to be checked",
    "lesion": "an area of damaged or abnormal tissue",
    "edema": "swelling caused by fluid trapped in tissues",
    "shift": "body structures being pushed out of their normal place",
    "midline shift": "brain tissue being pushed off-center",
    "effacement": "thinning or narrowing of a space or structure",
    "opacity": "an area that looks 'cloudy' or 'white', possibly fluid or infection",
    "nodule": "a small, solid bump or growth",
    "fracture": "a broken or cracked bone",
    "hemorrhage": "active bleeding inside the body",
    "enhancement": "an area that absorbed contrast dye more than normal, indicating high activity",
    "effusion": "fluid buildup where it shouldn't be",
    "consolidation": "lung tissue filled with fluid instead of air",
    "herniation": "tissue bulging out of its normal position",
    "stenosis": "narrowing of a passage or opening",
    "atrophy": "shrinking or wasting away of tissue",
    "calcification": "hard calcium deposits in soft tissue",
    "cardiomegaly": "an enlarged heart",
}

def parse_radiology_report(text):
    """
    Senior Clinical Data Analyst Parser for Radiology.
    Strictly follows facts, safety protocols, and structured output.
    """
    findings = []
    impressions = []
    section = None
    
    text_lower = text.lower()
    lines = text.split('\n')
    
    # 1. Extract Findings and Impression
    for line in lines:
        line_stripped = line.strip()
        line_lower = line_stripped.lower()
        
        if any(k in line_lower for k in ['finding', 'observations']):
            section = 'findings'
        elif any(k in line_lower for k in ['impression', 'conclusion', 'diagnosis', 'summary']):
            section = 'impression'
        elif section == 'findings' and line_stripped and len(line_stripped) > 5:
            findings.append(line_stripped)
        elif section == 'impression' and line_stripped and len(line_stripped) > 5:
            impressions.append(line_stripped)

    # 2. Detection Check (Red Flags)
    detected_red_flags = [kw for kw in RED_FLAG_KEYWORDS if kw in text_lower]
    has_abnormality = len(detected_red_flags) > 0

    # 3. Step-by-Step Analysis (Mapping Findings to Analogies)
    analysis_steps = []
    for f in findings:
        matched_analogy = None
        f_lower = f.lower()
        for term, analogy in ANALOGIES.items():
            if term in f_lower:
                matched_analogy = analogy
                break
        
        if matched_analogy:
            analysis_steps.append(f"Finding: {f} -> Meaning: {matched_analogy}")
        else:
            analysis_steps.append(f"Finding: {f} -> Meaning: Standard observation")

    # 4. Construct Output Structure
    
    # Impression Section
    impression_text = " ".join(impressions) if impressions else "No clear impression found in report."
    
    summary_parts = []
    summary_parts.append("🔴 CRITICAL FINDINGS (IMPRESSION)")
    summary_parts.append(impression_text)
    summary_parts.append("")
    summary_parts.append("🔍 STEP-BY-STEP ANALYSIS")
    if analysis_steps:
        summary_parts.extend(analysis_steps)
    else:
        summary_parts.append("No specific findings extracted.")
    
    # Conflict Resolution & Safety Warning
    if has_abnormality:
        # Removal of "Normal/Reassuring" would happen here if we were generating free-text, 
        # but since we are following a template, we just ensure we don't ADD them.
        summary_parts.append("")
        summary_parts.append("⚠️ IMPORTANT WARNING")
        summary_parts.append("This report contains significant medical findings that require immediate physician consultation.")

    patient_summary = "\n".join(summary_parts)

    return {
        "type": "radiology",
        "findings": findings,
        "impression": impressions,
        "detected_terms": [{"term": rf.title(), "explanation": ANALOGIES.get(rf, "Medical finding")} for rf in detected_red_flags],
        "severity": "HIGH" if has_abnormality else "NORMAL",
        "patient_summary": patient_summary
    }

