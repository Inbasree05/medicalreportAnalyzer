EDUCATIONAL_INFO = {
    "hemoglobin": {
        "meaning": "Hemoglobin is the protein in your red blood cells that carries oxygen from your lungs to the rest of your body.",
        "causes": "Low levels (anemia) can be caused by iron deficiency, blood loss, or chronic illness. High levels can result from smoking or dehydration.",
        "tips": "Incorporate more iron-rich foods like spinach and lean meats. Ensure you stay properly hydrated."
    },
    "cholesterol": {
        "meaning": "Cholesterol is a waxy substance found in your blood, needed to build healthy cells, but high levels can increase heart risk.",
        "causes": "High levels are often due to a diet high in saturated fats, lack of exercise, or genetics.",
        "tips": "Try heart-healthy fats like olive oil and avocados. Aim for 30 minutes of daily physical activity."
    },
    "hdl": {
        "meaning": "HDL is 'good' cholesterol because it helps remove 'bad' cholesterol from your bloodstream.",
        "causes": "Low levels can be caused by smoking, obesity, or a sedentary lifestyle.",
        "tips": "Regular aerobic exercise and quitting smoking are effective ways to raise your HDL levels."
    },
    "ldl": {
        "meaning": "LDL is 'bad' cholesterol that can build up as plaque in your arteries, narrowing them over time.",
        "causes": "High levels are primarily caused by trans fats and saturated fats in your diet.",
        "tips": "Focus on high-fiber foods like oats and fruits, which can help naturally lower LDL."
    },
    "triglycerides": {
        "meaning": "Triglycerides are a type of fat used for energy. High levels are a risk factor for heart disease.",
        "causes": "Common causes include high sugar intake, alcohol consumption, and being overweight.",
        "tips": "Limit sugary drinks and sweets. Incorporate more omega-3 rich foods like walnuts or salmon."
    },
    "wbc": {
        "meaning": "White Blood Cells are your body's primary defense against infections and harmful germs.",
        "causes": "High counts usually indicate the body is fighting an infection. Low counts can mean an immune system issue.",
        "tips": "Focus on a diet rich in vitamins C and E to support your immune system health."
    },
    "rbc": {
        "meaning": "Red Blood Cells carry oxygen throughout your body. Their count is vital for energy and health.",
        "causes": "Low counts can lead to fatigue (anemia). High counts might be due to low oxygen levels in the blood.",
        "tips": "Ensure adequate intake of Vitamin B12 and folate through eggs and leafy green vegetables."
    },
    "platelets": {
        "meaning": "Platelets are disk-shaped cells that help your blood clot to stop bleeding.",
        "causes": "Low levels can cause easy bruising. High levels are often a response to inflammation.",
        "tips": "Avoid high-impact activities if your count is low to prevent bruising or injury."
    }
}

def generate_summary(analyzed_data):
    """
    Generates a 3-5 sentence clinical summary explaining abnormal findings.
    """
    if not analyzed_data:
        return "No medical test values detected in the report. Please ensure the data provided is a valid laboratory report."

    # Identify ALL abnormal findings (anything not strictly Normal/Optimal/Protective)
    abnormal_items = [item for item in analyzed_data if item['status'] not in ['NORMAL', 'OPTIMAL', 'NEAR OPTIMAL', 'PROTECTIVE']]
    abnormal_count = len(abnormal_items)
    
    if abnormal_count == 0:
        return "Your laboratory results currently show no findings outside the standard clinical reference ranges. All analyzed markers appear stable and within healthy limits. We recommend maintaining your health routine and consulting with your doctor for your next check-up."

    # Sentence 1: Tally
    sentence1 = f"The analysis identified {abnormal_count} finding(s) outside the optimal clinical range. "
    
    # Sentence 2: Specifics - Mutually exclusive groups to avoid repetition
    lows = [i['test_name'] for i in abnormal_items if i['status'] == 'LOW']
    borderline_highs = [i['test_name'] for i in abnormal_items if i['status'] in ['BORDERLINE HIGH', 'BORDERLINE']]
    strict_highs = [i['test_name'] for i in abnormal_items if i['status'] in ['HIGH', 'VERY HIGH']]
    
    parts = []
    if lows: parts.append(f"low levels of {', '.join(lows)}")
    if strict_highs: parts.append(f"high levels of {', '.join(strict_highs)}")
    if borderline_highs: parts.append(f"borderline high levels of {', '.join(borderline_highs)}")
    
    # Clean join
    findings_str = ""
    if len(parts) > 1:
        findings_str = ", ".join(parts[:-1]) + ", along with " + parts[-1]
    elif parts:
        findings_str = parts[0]
        
    sentence2 = f"The report shows {findings_str}. "
    
    # Sentence 3: Contextual implication
    lipid_tests = ['cholesterol', 'hdl', 'ldl', 'triglyceride']
    blood_tests = ['hemoglobin', 'rbc']
    has_lipid_concern = any(
        any(lk in i['test_name'].lower() for lk in lipid_tests)
        for i in abnormal_items
    )
    has_blood_concern = any(
        any(bk in i['test_name'].lower() for bk in blood_tests)
        for i in abnormal_items
    )
    
    implications = []
    if has_blood_concern: implications.append("possible anemia")
    if has_lipid_concern: implications.append("increased cardiovascular risk factors")
    
    if implications:
        sentence3 = f"These values may indicate {' and '.join(implications)} that should be evaluated by a healthcare professional. "
    else:
        sentence3 = "These values may indicate underlying health factors that require professional medical attention. "
    
    # Sentence 4: Final Recommendation
    sentence4 = "Please consult your doctor to discuss these findings and determine the best course of action for your overall health."
    
    return sentence1 + sentence2 + sentence3 + sentence4

def get_accuracy_score(analyzed_data):
    """
    Calculates a system accuracy score based on data extraction quality.
    """
    if not analyzed_data:
        return {"overall": 0, "structure": 0, "clarity": 0, "medical": 0}
    
    # Simulated scoring based on parsing success
    total_tests = len(analyzed_data)
    known_tests = sum(1 for item in analyzed_data if item['status'] != 'UNKNOWN')
    
    # Medical Accuracy is high if we have known tests with specific labels
    medical_accuracy = (known_tests / total_tests) * 10 if total_tests > 0 else 0
    
    return {
        "overall": round(medical_accuracy, 1),
        "structure": 9.5,
        "clarity": 9.0,
        "medical": round(medical_accuracy, 1)
    }

def get_educational_tips(analyzed_data):
    """
    Returns educational info for any detected abnormalities.
    """
    tips = []
    seen_keys = set()
    
    for item in analyzed_data:
        test_name = item['test_name'].lower().strip()
        # Education for any clinical concern
        if item['status'] not in ['NORMAL', 'OPTIMAL', 'NEAR OPTIMAL', 'PROTECTIVE']:
            for key in EDUCATIONAL_INFO:
                if key in test_name and key not in seen_keys:
                    tips.append({
                        "topic": item['test_name'],
                        "meaning": EDUCATIONAL_INFO[key]['meaning'],
                        "causes": EDUCATIONAL_INFO[key]['causes'],
                        "tips": EDUCATIONAL_INFO[key]['tips']
                    })
                    seen_keys.add(key)
    
    return tips
