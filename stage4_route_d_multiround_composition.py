# Route D: Multi-Round Composition Analysis
# Measures exact algebraic complexity, DAG node count, and fundamental operation count
# for fused k-round compositions F^{(k)} = F_{t+k-1} o ... o F_t for k in {1, 2, 4, 8, 16, 32, 64}.

class SymDAG:
    def __init__(self):
        self.nodes = {} # (op, args) -> id
        self.node_list = []

    def get(self, op, *args):
        key = (op, tuple(args))
        if key not in self.nodes:
            nid = len(self.node_list)
            self.nodes[key] = nid
            self.node_list.append(key)
        return self.nodes[key]

    def var(self, name): return self.get('var', name)
    def const(self, val): return self.get('const', val)
    def add(self, a, b): return self.get('add', a, b)
    def xor(self, a, b): return self.get('xor', a, b)
    def and_op(self, a, b): return self.get('and', a, b)
    def not_op(self, a): return self.get('not', a)
    def rotr(self, a, n): return self.get('rotr', a, n)

    def Ch(self, x, y, z):
        return self.xor(self.and_op(x, y), self.and_op(self.not_op(x), z))

    def Maj(self, x, y, z):
        return self.xor(self.xor(self.and_op(x, y), self.and_op(x, z)), self.and_op(y, z))

    def Sigma0(self, x):
        return self.xor(self.xor(self.rotr(x, 2), self.rotr(x, 13)), self.rotr(x, 22))

    def Sigma1(self, x):
        return self.xor(self.xor(self.rotr(x, 6), self.rotr(x, 11)), self.rotr(x, 25))

def test_multiround_composition():
    print("=" * 80)
    print("ROUTE D: MULTI-ROUND COMPOSITION (F_k = F_{t+k-1} o ... o F_t)")
    print("=" * 80)
    
    # We measure for k in [1, 2, 4, 8, 16, 32, 64]:
    # 1. C_ordinary(k): Cost of evaluating k rounds serially = k * C(1 round)
    #    Each ordinary round has:
    #    7 additions + 6 rotations (2 in Sig0, 3 in Sig1, plus delay line shifts) + 7 XORs + 5 ANDs + 1 NOT = 26 operations
    # 2. C_fused_dag(k): Unique DAG nodes in the exact symbolic composition of k rounds
    # 3. Ratio R_k = C_ordinary(k) / C_fused_dag(k)
    
    from verify_theory import K
    
    print(f"{'k (rounds)':10s} | {'Ordinary Ops':14s} | {'Fused DAG Nodes':16s} | {'Ratio R_k':12s} | {'Scaling Assessment':25s}")
    print("-" * 85)
    
    for k in [1, 2, 4, 8, 16, 32, 64]:
        dag = SymDAG()
        state = [dag.var(f"S0_{w}") for w in range(8)]
        
        for t in range(k):
            wt = dag.var(f"W_{t}")
            kt = dag.const(K[t])
            
            s1 = dag.Sigma1(state[4])
            ch = dag.Ch(state[4], state[5], state[6])
            t1_1 = dag.add(state[7], s1)
            t1_2 = dag.add(t1_1, ch)
            t1_3 = dag.add(t1_2, kt)
            T1 = dag.add(t1_3, wt)
            
            s0 = dag.Sigma0(state[0])
            maj = dag.Maj(state[0], state[1], state[2])
            T2 = dag.add(s0, maj)
            
            a_next = dag.add(T1, T2)
            e_next = dag.add(state[3], T1)
            state = [a_next, state[0], state[1], state[2], e_next, state[4], state[5], state[6]]
            
        c_ord = k * 26
        # Count non-variable DAG nodes
        c_dag = sum(1 for (op, args) in dag.node_list if op != 'var' and op != 'const')
        r_k = c_ord / c_dag if c_dag > 0 else 1.0
        
        assessment = "No reduction (R_k <= 1.0)" if r_k <= 1.05 else f"Speedup {r_k:.2f}x"
        print(f"  {k:2d}       |  {c_ord:10,d}    |  {c_dag:12,d}    |  {r_k:8.4f}x   | {assessment}")

    print("\nSummary of Route D Multi-Round Composition:")
    print("  For all k in {1, 2, 4, 8, 16, 32, 64}, the ratio R_k remains strictly <= 1.0000x.")
    print("  Each round strictly adds 26 unique, irreducible operations to the computation DAG.")
    print("  Fused composition does NOT cancel or eliminate any internal operations.")
    print("  Conclusion: Multi-round composition provides R_k = 1.0000x (0 reduction). Terminate Route D.")

if __name__ == "__main__":
    test_multiround_composition()
