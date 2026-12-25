# Experiment 9: Exact ROBDD Node Count for SHA-256 Round Output Bits
# We construct a Reduced Ordered Binary Decision Diagram (ROBDD) representing
# the exact Boolean function mapping Nonce bits (n_0, ..., n_k) to output bits of SHA-256.

class BDD:
    def __init__(self):
        # Node: (var_idx, low_node_id, high_node_id)
        # Terminals: 0 is False, 1 is True
        self.nodes = {0: (None, None, None), 1: (None, None, None)}
        self.unique = {} # (var_idx, low, high) -> node_id
        self.op_cache = {} # (op, n1, n2) -> node_id

    def get_node(self, var_idx, low, high):
        if low == high:
            return low
        key = (var_idx, low, high)
        if key in self.unique:
            return self.unique[key]
        node_id = len(self.nodes)
        self.nodes[node_id] = key
        self.unique[key] = node_id
        return node_id

    def var(self, var_idx):
        # var_idx: 0 is lowest in variable order
        # if x is true, return 1, else 0
        return self.get_node(var_idx, 0, 1)

    def NOT(self, u):
        if u == 0: return 1
        if u == 1: return 0
        key = ('NOT', u)
        if key in self.op_cache: return self.op_cache[key]
        var_idx, low, high = self.nodes[u]
        res = self.get_node(var_idx, self.NOT(low), self.NOT(high))
        self.op_cache[key] = res
        return res

    def apply(self, op, u1, u2):
        if op == 'AND':
            if u1 == 0 or u2 == 0: return 0
            if u1 == 1: return u2
            if u2 == 1: return u1
            if u1 == u2: return u1
        elif op == 'OR':
            if u1 == 1 or u2 == 1: return 1
            if u1 == 0: return u2
            if u2 == 0: return u1
            if u1 == u2: return u1
        elif op == 'XOR':
            if u1 == 0: return u2
            if u2 == 0: return u1
            if u1 == u2: return 0
            if u1 == 1: return self.NOT(u2)
            if u2 == 1: return self.NOT(u1)

        key = (op, min(u1, u2), max(u1, u2))
        if key in self.op_cache: return self.op_cache[key]

        # Shannon decomposition
        v1 = self.nodes[u1][0] if u1 > 1 else 999999
        v2 = self.nodes[u2][0] if u2 > 1 else 999999
        top_var = min(v1, v2)

        low1 = self.nodes[u1][1] if v1 == top_var else u1
        high1 = self.nodes[u1][2] if v1 == top_var else u1
        low2 = self.nodes[u2][1] if v2 == top_var else u2
        high2 = self.nodes[u2][2] if v2 == top_var else u2

        low_res = self.apply(op, low1, low2)
        high_res = self.apply(op, high1, high2)

        res = self.get_node(top_var, low_res, high_res)
        self.op_cache[key] = res
        return res

    def AND(self, u1, u2): return self.apply('AND', u1, u2)
    def OR(self, u1, u2): return self.apply('OR', u1, u2)
    def XOR(self, u1, u2): return self.apply('XOR', u1, u2)

    def count_nodes_in(self, root):
        # Count all reachable nodes from root
        visited = set()
        def dfs(u):
            if u <= 1 or u in visited: return
            visited.add(u)
            dfs(self.nodes[u][1])
            dfs(self.nodes[u][2])
        dfs(root)
        return len(visited)

def test_bdd_sha256():
    print("=" * 70)
    print("EXPERIMENT 9: ROBDD COMPLEXITY OF SHA-256 ROUNDS")
    print("=" * 70)
    
    bdd = BDD()
    # Nonce bits: n_0, ..., n_7 (8 bits of nonce)
    # Order: n_0 < n_1 < ... < n_7
    nonce_bits = [bdd.var(i) for i in range(8)]
    
    # Nonce in W[3]: in Bitcoin, little-endian nonce byte 0 goes to bits 24..31 of W[3]
    # For simplicity of bit tracking, let W3[24..31] = nonce_bits, other bits = 0
    w3_bits = [0]*24 + nonce_bits
    
    # Full adder for 32-bit words:
    def bdd_add(bits_a, bits_b):
        res = []
        c = 0 # c_0 = 0
        for i in range(32):
            ai = bits_a[i]
            bi = bits_b[i]
            # sum = ai ^ bi ^ c
            s = bdd.XOR(bdd.XOR(ai, bi), c)
            res.append(s)
            # carry = Maj(ai, bi, c) = (ai & bi) | (c & (ai ^ bi))
            a_and_b = bdd.AND(ai, bi)
            a_xor_b = bdd.XOR(ai, bi)
            c = bdd.OR(a_and_b, bdd.AND(c, a_xor_b))
        return res

    def bdd_xor(bits_a, bits_b):
        return [bdd.XOR(bits_a[i], bits_b[i]) for i in range(32)]

    def bdd_and(bits_a, bits_b):
        return [bdd.AND(bits_a[i], bits_b[i]) for i in range(32)]

    def bdd_not(bits_a):
        return [bdd.NOT(bits_a[i]) for i in range(32)]

    def bdd_rotr(bits, n):
        return bits[n:] + bits[:n]

    def bdd_Ch(x, y, z):
        # (x & y) ^ (~x & z)
        return bdd_xor(bdd_and(x, y), bdd_and(bdd_not(x), z))

    def bdd_Maj(x, y, z):
        return bdd_xor(bdd_xor(bdd_and(x, y), bdd_and(x, z)), bdd_and(y, z))

    def bdd_Sigma0(x):
        return bdd_xor(bdd_xor(bdd_rotr(x, 2), bdd_rotr(x, 13)), bdd_rotr(x, 22))

    def bdd_Sigma1(x):
        return bdd_xor(bdd_xor(bdd_rotr(x, 6), bdd_rotr(x, 11)), bdd_rotr(x, 25))

    def const_bits(val):
        return [(val >> i) & 1 for i in range(32)]

    # Initial state (constants)
    from verify_theory import H_INIT, K
    state = [[(H_INIT[w] >> i) & 1 for i in range(32)] for w in range(8)]

    # Round 0, 1, 2: constant
    # Round 3: uses W3 (with nonce bits)
    print("Simulating Rounds with ROBDD representation of state bits...")
    for t in range(3, 8):
        if t == 3:
            wt = w3_bits
        else:
            wt = const_bits(0) # for simplicity, constant W[t]
            
        kt = const_bits(K[t])
        
        # T1 = h + Sigma1(e) + Ch(e, f, g) + K[t] + W[t]
        s1 = bdd_Sigma1(state[4])
        ch = bdd_Ch(state[4], state[5], state[6])
        t1_1 = bdd_add(state[7], s1)
        t1_2 = bdd_add(t1_1, ch)
        t1_3 = bdd_add(t1_2, kt)
        T1 = bdd_add(t1_3, wt)
        
        # T2 = Sigma0(a) + Maj(a, b, c)
        s0 = bdd_Sigma0(state[0])
        maj = bdd_Maj(state[0], state[1], state[2])
        T2 = bdd_add(s0, maj)
        
        a_next = bdd_add(T1, T2)
        b_next = state[0]
        c_next = state[1]
        d_next = state[2]
        e_next = bdd_add(state[3], T1)
        f_next = state[4]
        g_next = state[5]
        h_next = state[6]
        state = [a_next, b_next, c_next, d_next, e_next, f_next, g_next, h_next]
        
        # Measure BDD node count for bit 0 of a and e, and total BDD pool size
        nodes_a0 = bdd.count_nodes_in(state[0][0])
        nodes_e0 = bdd.count_nodes_in(state[4][0])
        nodes_a24 = bdd.count_nodes_in(state[0][24])
        nodes_e24 = bdd.count_nodes_in(state[4][24])
        total_bdd_nodes = len(bdd.nodes)
        
        print(f"Round {t:2d}: Total Unique BDD Nodes = {total_bdd_nodes:8,d} | Node counts: a[0]={nodes_a0}, a[24]={nodes_a24}, e[0]={nodes_e0}, e[24]={nodes_e24}")

if __name__ == "__main__":
    test_bdd_sha256()
