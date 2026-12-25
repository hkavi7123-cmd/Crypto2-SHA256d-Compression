import re

with open("sha256_scanner.asm", "r", encoding="utf-8", errors="ignore") as f:
    lines = f.readlines()

def analyze_function(fn_name):
    start = -1
    end = -1
    for i, line in enumerate(lines):
        if fn_name in line and "PROC" in line:
            start = i
            break
    if start == -1:
        print(f"Function {fn_name} not found!")
        return
    for i in range(start + 1, len(lines)):
        if "ENDP" in lines[i]:
            end = i
            break
    
    fn_lines = lines[start:end]
    total_spills = 0
    hot_loop_spills = 0
    in_hot_loop = False
    rsp_sub = None
    
    # Check for loop labels and stack refs
    for l in fn_lines:
        m_rsp = re.search(r'sub\s+rsp,\s*([0-9a-fA-Fh]+)', l)
        if m_rsp:
            rsp_sub = m_rsp.group(1)
        
        # Look for hot loop start / end
        if "$LL" in l and ":" in l:
            in_hot_loop = True
        
        # Count memory refs to [rsp]
        if re.search(r'\[rsp[\s\+\-]', l):
            total_spills += 1
            if in_hot_loop:
                hot_loop_spills += 1

    print(f"=== {fn_name} ===")
    print(f"  Frame stack alloc (sub rsp): {rsp_sub}")
    print(f"  Total [rsp] references in function: {total_spills}")
    print(f"  Hot loop [rsp] references: {hot_loop_spills}")
    return total_spills, hot_loop_spills

print("Analyzing assembly spills in sha256_scanner.asm:")
analyze_function("shani_h7_scan_range")
analyze_function("shani_opt_gueron_scan_range")
analyze_function("shani_opt_tree_scan_range")
analyze_function("shani_opt_regs_scan_range")
analyze_function("shani_opt_all_scan_range")
