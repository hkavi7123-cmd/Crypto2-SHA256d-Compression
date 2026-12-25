import sys

# Experiment 7: Symbolic Backward Expansion of e61
# Measure the symbolic algebraic size of e61 as a function of round (61 - r) states

class SymNode:
    def __init__(self, op, children, name=""):
        self.op = op # 'var', 'const', 'add', 'sub', 'xor', 'and', 'or', 'not', 'rotr'
        self.children = children
        self.name = name
        self._size = None

    def size(self):
        if self._size is None:
            self._size = 1 + sum(c.size() for c in self.children)
        return self._size

    def __repr__(self):
        return self.name if self.op == 'var' else f"{self.op}({len(self.children)})"

def var(name):
    return SymNode('var', [], name)

def const(val):
    return SymNode('const', [], hex(val))

def sym_add(a, b):
    return SymNode('add', [a, b])

def sym_xor(a, b):
    return SymNode('xor', [a, b])

def sym_and(a, b):
    return SymNode('and', [a, b])

def sym_or(a, b):
    return SymNode('or', [a, b])

def sym_not(a):
    return SymNode('not', [a])

def sym_rotr(a, n):
    return SymNode('rotr', [a, const(n)])

def sym_Ch(x, y, z):
    # (x & y) ^ (~x & z)
    return sym_xor(sym_and(x, y), sym_and(sym_not(x), z))

def sym_Maj(x, y, z):
    # (x & y) ^ (x & z) ^ (y & z)
    return sym_xor(sym_xor(sym_and(x, y), sym_and(x, z)), sym_and(y, z))

def sym_Sigma0(x):
    return sym_xor(sym_xor(sym_rotr(x, 2), sym_rotr(x, 13)), sym_rotr(x, 22))

def sym_Sigma1(x):
    return sym_xor(sym_xor(sym_rotr(x, 6), sym_rotr(x, 11)), sym_rotr(x, 25))

def test_backward_symbolic_growth():
    print("=" * 70)
    print("EXPERIMENT 7: SYMBOLIC BACKWARD REPRESENTATION EXPANSION (e61)")
    print("=" * 70)
    
    # We want to represent e_{61} in terms of state at round (61 - r):
    # For r = 1: e_{61} in terms of S_{60} = (a_{60}, b_{60}, ..., h_{60}) and W_{60}
    # For r = 2: e_{61} in terms of S_{59} and W_{59}, W_{60}
    # ...
    # We invert the SHA-256 state step:
    # Forward step: S_{t} -> S_{t+1}:
    #   T1 = h_t + Sigma1(e_t) + Ch(e_t, f_t, g_t) + K_t + W_t
    #   T2 = Sigma0(a_t) + Maj(a_t, b_t, c_t)
    #   a_{t+1} = T1 + T2
    #   b_{t+1} = a_t
    #   c_{t+1} = b_t
    #   d_{t+1} = c_t
    #   e_{t+1} = d_t + T1
    #   f_{t+1} = e_t
    #   g_{t+1} = f_t
    #   h_{t+1} = g_t
    
    # To express state at round 61 in terms of round t:
    # Start at round t with 8 symbolic variables: a_t, b_t, c_t, d_t, e_t, f_t, g_t, h_t
    # Step forward to round 61 and measure size(e_{61})!
    
    for rounds_back in range(1, 11):
        t_start = 61 - rounds_back
        state = [var(f"a_{t_start}"), var(f"b_{t_start}"), var(f"c_{t_start}"), var(f"d_{t_start}"),
                 var(f"e_{t_start}"), var(f"f_{t_start}"), var(f"g_{t_start}"), var(f"h_{t_start}")]
                 
        for step in range(rounds_back):
            t = t_start + step
            wt = var(f"W_{t}")
            kt = const(0x12345678) # dummy const
            
            T1 = sym_add(sym_add(sym_add(sym_add(state[7], sym_Sigma1(state[4])),
                                        sym_Ch(state[4], state[5], state[6])),
                                kt), wt)
            T2 = sym_add(sym_Sigma0(state[0]), sym_Maj(state[0], state[1], state[2]))
            
            a_next = sym_add(T1, T2)
            b_next = state[0]
            c_next = state[1]
            d_next = state[2]
            e_next = sym_add(state[3], T1)
            f_next = state[4]
            g_next = state[5]
            h_next = state[6]
            state = [a_next, b_next, c_next, d_next, e_next, f_next, g_next, h_next]
            
        e61_expr = state[4]
        print(f"Rounds back r = {rounds_back:2d} (from round {t_start:2d} to 61): AST Node Count of e_61 = {e61_expr.size():12,d}")

if __name__ == "__main__":
    test_backward_symbolic_growth()
