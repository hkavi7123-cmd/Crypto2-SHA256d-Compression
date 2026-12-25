# Experiment 8: DAG Representation Size (Common Subexpression Sharing) for Backward e61 Expansion

class DAGNode:
    _nodes = {}
    
    @classmethod
    def reset(cls):
        cls._nodes.clear()
        
    @classmethod
    def get(cls, op, args):
        key = (op, tuple(args))
        if key not in cls._nodes:
            cls._nodes[key] = len(cls._nodes)
        return cls._nodes[key]

def test_dag_growth():
    print("=" * 70)
    print("EXPERIMENT 8: DAG NODE COUNT (WITH SUBEXPRESSION SHARING) FOR e61")
    print("=" * 70)
    
    # Measure unique DAG nodes when identical operations share nodes
    for rounds_back in range(1, 21):
        DAGNode.reset()
        t_start = 61 - rounds_back
        state = [DAGNode.get('var', (f"a_{t_start}",)),
                 DAGNode.get('var', (f"b_{t_start}",)),
                 DAGNode.get('var', (f"c_{t_start}",)),
                 DAGNode.get('var', (f"d_{t_start}",)),
                 DAGNode.get('var', (f"e_{t_start}",)),
                 DAGNode.get('var', (f"f_{t_start}",)),
                 DAGNode.get('var', (f"g_{t_start}",)),
                 DAGNode.get('var', (f"h_{t_start}",))]
                 
        for step in range(rounds_back):
            t = t_start + step
            wt = DAGNode.get('var', (f"W_{t}",))
            kt = DAGNode.get('const', (0x12345678,))
            
            # Sigma1(e):
            r6 = DAGNode.get('rotr', (state[4], 6))
            r11 = DAGNode.get('rotr', (state[4], 11))
            r25 = DAGNode.get('rotr', (state[4], 25))
            sig1 = DAGNode.get('xor', (DAGNode.get('xor', (r6, r11)), r25))
            
            # Ch(e, f, g): (e & f) ^ (~e & g)
            ef = DAGNode.get('and', (state[4], state[5]))
            not_e = DAGNode.get('not', (state[4],))
            not_eg = DAGNode.get('and', (not_e, state[6]))
            ch = DAGNode.get('xor', (ef, not_eg))
            
            # T1 = h + sig1 + ch + kt + wt
            t1_1 = DAGNode.get('add', (state[7], sig1))
            t1_2 = DAGNode.get('add', (t1_1, ch))
            t1_3 = DAGNode.get('add', (t1_2, kt))
            T1 = DAGNode.get('add', (t1_3, wt))
            
            # Sigma0(a):
            ra2 = DAGNode.get('rotr', (state[0], 2))
            ra13 = DAGNode.get('rotr', (state[0], 13))
            ra22 = DAGNode.get('rotr', (state[0], 22))
            sig0 = DAGNode.get('xor', (DAGNode.get('xor', (ra2, ra13)), ra22))
            
            # Maj(a, b, c): (a & b) ^ (a & c) ^ (b & c)
            ab = DAGNode.get('and', (state[0], state[1]))
            ac = DAGNode.get('and', (state[0], state[2]))
            bc = DAGNode.get('and', (state[1], state[2]))
            maj = DAGNode.get('xor', (DAGNode.get('xor', (ab, ac)), bc))
            
            T2 = DAGNode.get('add', (sig0, maj))
            
            a_next = DAGNode.get('add', (T1, T2))
            b_next = state[0]
            c_next = state[1]
            d_next = state[2]
            e_next = DAGNode.get('add', (state[3], T1))
            f_next = state[4]
            g_next = state[5]
            h_next = state[6]
            state = [a_next, b_next, c_next, d_next, e_next, f_next, g_next, h_next]
            
        print(f"Rounds back r = {rounds_back:2d} (from round {t_start:2d} to 61): Unique DAG Nodes = {len(DAGNode._nodes):8,d}")

if __name__ == "__main__":
    test_dag_growth()
