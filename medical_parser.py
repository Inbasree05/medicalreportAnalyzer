import re

# Known blood test keywords for fallback column-based detection
BLOOD_TEST_KEYWORDS = [
    'hemoglobin', 'hgb', 'hb',
    'wbc', 'white blood', 'leukocyte',
    'rbc', 'red blood', 'erythrocyte',
    'platelet', 'plt',
    'glucose', 'fasting glucose',
    'cholesterol', 'total cholesterol',
    'hdl', 'hdl cholesterol',
    'ldl', 'ldl cholesterol',
    'triglyceride', 'triglycerides',
    'urea', 'creatinine', 'uric acid',
    'bilirubin', 'sgot', 'sgpt', 'alt', 'ast',
    'sodium', 'potassium', 'chloride',
    'hba1c', 'esr', 'mcv', 'mch', 'mchc', 'rdw',
    'neutrophil', 'lymphocyte', 'monocyte', 'eosinophil', 'basophil',
]

# Units that are valid in lab reports
VALID_UNITS = [
    'g/dl', 'mg/dl', 'mmol/l', 'g/l',
    'cells/ul', 'cells/µl', 'k/ul', 'k/µl',
    'million cells/ul', 'million/ul', '/ul', '/µl',
    'iu/l', 'u/l', 'meq/l', 'mmeq/l',
    'mm/hr', '%', 'fl', 'pg',
    'umol/l', 'nmol/l', 'pmol/l',
    'ng/ml', 'ug/ml', 'mg/l',
    'units', 'unit',
]

UNIT_PATTERN = re.compile(
    r'\b(' +
    '|'.join(re.escape(u) for u in sorted(VALID_UNITS, key=len, reverse=True)) +
    r')\b',
    re.IGNORECASE
)

REF_RANGE_PATTERN = re.compile(
    r'(?:ref(?:erence)?\.?\s*(?:range|interval)?:?\s*)?'
    r'((?:<|>|≤|≥)?\s*\d+[\.,]?\d*\s*(?:[-–]\s*\d+[\.,]?\d*)?)',
    re.IGNORECASE
)


def _is_test_keyword(text):
    """Return True if the line/phrase contains a known blood test name."""
    t = text.lower().strip()
    return any(kw in t for kw in BLOOD_TEST_KEYWORDS)


def _extract_number(text):
    """Extract the first standalone numeric value from a string."""
    m = re.search(r'\b(\d{1,7}(?:\.\d+)?)\b', text)
    if m:
        return float(m.group(1))
    return None


def _extract_unit(text):
    """Extract the first recognised unit token from a string."""
    m = UNIT_PATTERN.search(text)
    return m.group(0) if m else None


def _extract_ref(text):
    """Extract a reference-range token from a string."""
    # Handle symbolic forms: < 200, > 50, < 130, 4000 – 11000
    m = re.search(
        r'(?:ref(?:erence)?\.?\s*(?:range)?:?\s*)?'
        r'((?:<|>|≤|≥|less than|greater than)\s*\d+[\.,]?\d*'
        r'|\d+[\.,]?\d*\s*[-–—]\s*\d+[\.,]?\d*)',
        text, re.IGNORECASE
    )
    return m.group(1).strip() if m else None


# ---------------------------------------------------------------------------
# Primary parser: single-line format
# e.g.  "Hemoglobin: 13.5 g/dL (12.0-15.0)"
# ---------------------------------------------------------------------------
_ONELINE_PATTERN = re.compile(
    r'(?P<name>[A-Za-z][A-Za-z0-9 \-/\.]{2,40}?)'
    r'[\s:]{0,3}'
    r'(?P<value>\d{1,7}(?:\.\d+)?)'
    r'\s*'
    r'(?P<unit>[A-Za-z%/µ][A-Za-z0-9/%µ\.]*)?'
    r'\s*'
    r'[\[\(](?:Ref(?:erence)?:?\s*)?(?P<ref>[<>≤≥]?\s*\d[\d\s\-–.,<>≤≥]*)[\]\)]',
)


def _parse_oneline(text):
    results = []
    for m in _ONELINE_PATTERN.finditer(text):
        name = m.group('name').strip().rstrip(':').strip()
        # Remove noisy prefixes
        name = re.sub(
            r'^(BLOOD|PATIENT|LAB|REPORT|TEST|SAMPLE|RESULT|TOTAL TEST)\s+',
            '', name, flags=re.IGNORECASE
        ).strip()
        name = name.split('\n')[-1].strip()
        if len(name) < 3 or name.replace('.', '').isdigit():
            continue
        if not _is_test_keyword(name):
            continue

        value = float(m.group('value'))
        unit = (m.group('unit') or '').strip()
        ref = m.group('ref').strip()

        results.append({
            'test_name': name,
            'value': value,
            'unit': unit or 'unit',
            'ref_range': ref,
        })
    return results


# ---------------------------------------------------------------------------
# Secondary parser: multi-line / columnar format
# Handles PDFs where each column appears as a separate line block, e.g.:
#
#   WBC Count                   Platelet Count
#   7500                        180000
#   cells/uL                    cells/uL
#   4000 – 11000                150000 – 450000
# ---------------------------------------------------------------------------
def _parse_multiline(text):
    """
    Tries to reassemble columnar lab data produced by OCR on multi-column PDFs.

    Strategy:
      1. Split into lines and label each line as: name | value | unit | ref | mixed
      2. Use a sliding window to group (name → value → unit → ref) quadruples.
      3. Also handle the case where values / units / refs are packed on the same line
         but the name is on the preceding line.
    """
    results = []
    lines = [l.strip() for l in text.splitlines()]
    lines = [l for l in lines if l]  # drop blanks

    # Tag every line
    tagged = []  # list of (tag, raw_line)
    for line in lines:
        line_lower = line.lower()

        is_kw = _is_test_keyword(line_lower)
        has_num = bool(re.search(r'\d', line))
        unit_m = _extract_unit(line)
        ref_m = _extract_ref(line)
        single_num = bool(re.fullmatch(r'[\s\d,\.]+', line))

        if is_kw and not has_num:
            tagged.append(('name', line))
        elif is_kw and has_num:
            tagged.append(('mixed', line))
        elif single_num and has_num and not unit_m and not ref_m:
            tagged.append(('value', line))
        elif unit_m and not ref_m and not is_kw:
            tagged.append(('unit', line))
        elif ref_m and not is_kw:
            tagged.append(('ref', line))
        elif has_num and not is_kw:
            tagged.append(('misc', line))
        else:
            tagged.append(('skip', line))

    # Build results by scanning for name → value → unit → ref windows
    i = 0
    used = set()
    while i < len(tagged):
        tag, line = tagged[i]

        # --- Case A: keyword name line followed by separate value/unit/ref lines ---
        if tag == 'name' and i not in used:
            name = line
            j = i + 1
            val, unit_str, ref_str = None, 'unit', 'Not Found'

            while j < min(i + 8, len(tagged)):
                jtag, jline = tagged[j]
                if jtag == 'value' and val is None:
                    val = _extract_number(jline)
                    used.add(j)
                elif jtag == 'unit' and unit_str == 'unit':
                    unit_str = jline.strip()
                    used.add(j)
                elif jtag == 'ref' and ref_str == 'Not Found':
                    ref_str = _extract_ref(jline) or jline.strip()
                    used.add(j)
                elif jtag == 'mixed':
                    # Value+unit on the next line
                    v2 = _extract_number(jline)
                    u2 = _extract_unit(jline)
                    r2 = _extract_ref(jline)
                    if v2 is not None and val is None:
                        val = v2
                        used.add(j)
                    if u2 and unit_str == 'unit':
                        unit_str = u2
                        used.add(j)
                    if r2 and ref_str == 'Not Found':
                        ref_str = r2
                        used.add(j)
                elif jtag == 'name':
                    break  # next test name reached
                j += 1

            if val is not None:
                results.append({
                    'test_name': name.strip(),
                    'value': val,
                    'unit': unit_str,
                    'ref_range': ref_str,
                })

        # --- Case B: keyword + value + optional unit all on one line ---
        elif tag == 'mixed' and i not in used:
            val = _extract_number(line)
            unit_str = _extract_unit(line) or 'unit'
            ref_str = _extract_ref(line)

            # Try to get name from context: look 1-2 lines back
            name = None
            for back in range(1, 3):
                if i - back >= 0:
                    btag, bline = tagged[i - back]
                    if btag == 'name':
                        name = bline.strip()
                        break
                    elif btag in ('skip',):
                        if _is_test_keyword(bline):
                            name = bline.strip()
                            break

            if name is None:
                # Try to extract name from the current mixed line (text before the number)
                num_m = re.search(r'\d', line)
                if num_m:
                    candidate = line[:num_m.start()].strip().rstrip(':').strip()
                    if len(candidate) >= 3 and _is_test_keyword(candidate):
                        name = candidate

            if name and val is not None:
                # Look forward for ref if not found on this line
                if ref_str is None:
                    j = i + 1
                    while j < min(i + 4, len(tagged)) and ref_str is None:
                        if tagged[j][0] == 'ref':
                            ref_str = _extract_ref(tagged[j][1]) or tagged[j][1].strip()
                            used.add(j)
                        j += 1

                results.append({
                    'test_name': name,
                    'value': val,
                    'unit': unit_str,
                    'ref_range': ref_str or 'Not Found',
                })

        i += 1

    return results


def _parse_stacked_columns(text):
    """
    Parses stacked OCR format where all test names are listed,
    then all values, then all units, then all references.
    """
    results = []
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    
    tagged = []  # list of (tag, raw_line)
    for line in lines:
        line_lower = line.lower()
        is_kw = _is_test_keyword(line_lower)
        has_num = bool(re.search(r'\d', line))
        unit_m = _extract_unit(line)
        ref_m = _extract_ref(line)
        single_num = bool(re.fullmatch(r'[\s\d,\.]+', line))

        if is_kw and not has_num:
            tagged.append(('name', line))
        elif is_kw and has_num:
            tagged.append(('mixed', line))
        elif single_num and has_num and not unit_m and not ref_m:
            tagged.append(('value', line))
        elif unit_m and not ref_m and not is_kw:
            tagged.append(('unit', line))
        elif ref_m and not is_kw:
            tagged.append(('ref', line))
        elif has_num and not is_kw:
            tagged.append(('misc', line))
        else:
            tagged.append(('skip', line))
            
    # Find longest block of consecutive names
    blocks = []
    cur_block = []
    
    for i, (tag, line) in enumerate(tagged):
        if not cur_block:
            cur_block.append((tag, line, i))
        else:
            if tag == cur_block[-1][0]:
                cur_block.append((tag, line, i))
            else:
                blocks.append((cur_block[0][0], cur_block))
                cur_block = [(tag, line, i)]
    if cur_block:
        blocks.append((cur_block[0][0], cur_block))
        
    for b_idx, (b_type, b_items) in enumerate(blocks):
        if b_type == 'name' and len(b_items) >= 2:
            n_len = len(b_items)
            names = [x[1] for x in b_items]
            start_idx = b_items[-1][2] + 1
            
            vals = []
            units = []
            refs = []
            
            v_idx = start_idx
            while v_idx < len(tagged) and len(vals) < n_len:
                t, l = tagged[v_idx]
                if t in ('value', 'misc', 'mixed') and _extract_number(l) is not None:
                    vals.append((_extract_number(l), v_idx))
                v_idx += 1
                
            if len(vals) == n_len:
                u_idx = vals[-1][1] + 1 if vals else start_idx
                while u_idx < len(tagged) and len(units) < n_len:
                    t, l = tagged[u_idx]
                    if _extract_unit(l):
                        units.append(_extract_unit(l))
                    u_idx += 1
                    
                r_idx = u_idx
                while r_idx < len(tagged) and len(refs) < n_len:
                    t, l = tagged[r_idx]
                    if _extract_ref(l):
                        refs.append(_extract_ref(l) or l)
                    r_idx += 1
                    
                for k in range(n_len):
                    results.append({
                        'test_name': names[k],
                        'value': vals[k][0],
                        'unit': units[k] if k < len(units) else 'unit',
                        'ref_range': refs[k] if k < len(refs) else 'Not Found'
                    })
                break
                
    return results


def parse_medical_text(text):
    """
    Main entry point.  Tries single-line regex first; if fewer than 3
    results are found, falls back to the stacked columnar parser and multi-line columnar parser.
    Deduplicates by test name (case-insensitive).
    """
    results = _parse_oneline(text)

    if len(results) < 3:
        stacked_results = _parse_stacked_columns(text)
        existing_names = {r['test_name'].lower() for r in results}
        for r in stacked_results:
            if r['test_name'].lower() not in existing_names:
                results.append(r)
                existing_names.add(r['test_name'].lower())

    if len(results) < 3:
        ml_results = _parse_multiline(text)
        existing_names = {r['test_name'].lower() for r in results}
        for r in ml_results:
            if r['test_name'].lower() not in existing_names:
                results.append(r)
                existing_names.add(r['test_name'].lower())

    # If still very few results, try a last-resort keyword scan
    if len(results) < 2:
        results = _last_resort_parse(text)

    return results


def _last_resort_parse(text):
    """
    Very permissive keyword-based scan: looks for lines with a known
    keyword and at least one number after it (anywhere on the same line
    or the next line).
    """
    results = []
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        ll = line.lower()
        if not _is_test_keyword(ll):
            continue
        val = _extract_number(line)
        if val is None and idx + 1 < len(lines):
            val = _extract_number(lines[idx + 1])
        if val is None:
            continue

        unit_m = UNIT_PATTERN.search(line)
        if not unit_m and idx + 1 < len(lines):
            unit_m = UNIT_PATTERN.search(lines[idx + 1])
        unit_str = unit_m.group(0) if unit_m else 'unit'

        ref_str = _extract_ref(line)
        if not ref_str and idx + 1 < len(lines):
            ref_str = _extract_ref(lines[idx + 1])
        if not ref_str and idx + 2 < len(lines):
            ref_str = _extract_ref(lines[idx + 2])

        # Clean name
        num_pos = line.find(str(int(val)) if val == int(val) else str(val))
        name = (line[:num_pos].strip() if num_pos > 0 else line).rstrip(':').strip()
        name = re.sub(
            r'^(BLOOD|PATIENT|LAB|REPORT|TEST|SAMPLE)\s+',
            '', name, flags=re.IGNORECASE
        ).strip()
        if not name or len(name) < 3:
            # use keyword itself
            for kw in BLOOD_TEST_KEYWORDS:
                if kw in ll:
                    name = kw.title()
                    break

        results.append({
            'test_name': name,
            'value': val,
            'unit': unit_str,
            'ref_range': ref_str or 'Not Found',
        })

    return results
