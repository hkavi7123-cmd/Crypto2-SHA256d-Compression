with open('bench_shani_interleave.c', 'r') as f:
    text = f.read()

# Replace the run_call
old_bench = '''--- Hand-Scheduled 4-Way (Zero-Spill Goal) ---'''
pos = text.find(old_bench)
if pos != -1:
    # rollback to before old_bench
    p_main = text.find('int main()')
    p_opt = text.find('__declspec(noinline) uint32_t test_shani_opt_regs2')
    text = text[:p_opt] + text[p_main:]

with open('test_opt_regs2.c', 'r') as f:
    opt2_code = f.read()

pos = text.find('int main()')
new_text = text[:pos] + opt2_code + '\n' + text[pos:]

run_call = '''
    printf("\\n--- Hand-Scheduled 4-Way (Zero-Spill Goal) ---\\n");
    SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1);
    for (int t = 0; t < 3; ++t) {
        double t0 = get_time_sec();
        uint32_t h = test_shani_opt_regs2(count);
        total_hits += h;
        double t1 = get_time_sec();
        double el = t1 - t0;
        printf("P-Core Hand-Scheduled 4-Way: %.2f Mnonces/sec (best: %.4fs)\\n", (double)count / el / 1e6, el);
    }
    SetThreadAffinityMask(GetCurrentThread(), ((DWORD_PTR)1 << 8));
    for (int t = 0; t < 3; ++t) {
        double t0 = get_time_sec();
        uint32_t h = test_shani_opt_regs2(count);
        total_hits += h;
        double t1 = get_time_sec();
        double el = t1 - t0;
        printf("E-Core Hand-Scheduled 4-Way: %.2f Mnonces/sec (best: %.4fs)\\n", (double)count / el / 1e6, el);
    }
'''
new_text = new_text.replace('printf("\\nAccumulated hits check: %u\\n", total_hits);', run_call + '\n    printf("\\nAccumulated hits check: %u\\n", total_hits);')

with open('bench_shani_interleave.c', 'w') as f:
    f.write(new_text)

print("Fixed bench_shani_interleave.c!")
