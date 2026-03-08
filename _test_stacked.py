import re
from medical_parser import BLOOD_TEST_KEYWORDS, UNIT_PATTERN, _is_test_keyword, _extract_number, _extract_unit, _extract_ref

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
    # In a stacked columnar format we might see: N names, N values, N units, N refs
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
        
    # Find a name block of length >= 2
    for b_idx, (b_type, b_items) in enumerate(blocks):
        if b_type == 'name' and len(b_items) >= 2:
            n_len = len(b_items)
            
            # Look for following blocks of about the same length
            # Could be value mixed with other things, but let's just look ahead 
            # for the next n_len 'value' records
            
            names = [x[1] for x in b_items]
            start_idx = b_items[-1][2] + 1
            
            # extract next N values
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
                # We found exactly matching N values!
                # Now lets find units for them
                for k in range(n_len):
                    u_idx_start = vals[k][1] + 1
                    # limit lookahead
                    
                # To be simpler: just zip the next N values, N units, N refs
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
                    
                # ZIP them
                for k in range(n_len):
                    results.append({
                        'test_name': names[k],
                        'value': vals[k][0],
                        'unit': units[k] if k < len(units) else 'unit',
                        'ref_range': refs[k] if k < len(refs) else 'Not Found'
                    })
                break
                
    return results

sample = '''
WBC Count
Platelet Count
Total Cholesterol
HDL Cholesterol
LDL Cholesterol
Triglycerides
7500
180000
220
40
150
190
cells/uL
cells/uL
mg/dL
mg/dL
mg/dL
mg/dL
4000 - 11000
150000 - 450000
< 200
> 50
< 130
< 150
'''

print(_parse_stacked_columns(sample))
