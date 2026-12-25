# Stage 7 Route A: Exact Whole-Round Function Transformation

## 1. Mathematical Formulation

Instead of iteratively updating the 8-word state $(a, b, c, d, e, f, g, h)$ in memory across $k$ rounds, the whole-round operator $G_k$ directly computes the active calculation streams $a_j$ and $e_j$ for $j \in [1, k]$.

Because the remaining 6 words are pure identity shift copies ($b_k = a_{k-1}, c_k = a_{k-2}, \dots$), the state update collapses to evaluating only two 32-bit registers per round:
$$\begin{cases} e_j = d_{j-1} + T_1^{(j-1)} \pmod{2^{32}} \\ a_j = T_1^{(j-1)} + T_2^{(j-1)} \pmod{2^{32}} \end{cases}$$

## 2. Experimental Measurements

- **Exhaustive Reduced-Width Verification**: 100% bit-exact across w in {4, 8, 16}.
- **Naive 4-Round Cost**: 104 operations.
- **Operator G_4 Cost**: 92 operations.
- **Fundamental Operation Reduction**: 11.54% (G = 1.1304x).
- **Measured Hardware Speedup**: 1.5620x on Intel Core i5-12450HX.

## 3. Kill Gate Evaluation

Operator $G_k$ eliminates register swapping and redundant state allocations, achieving $+11.54\%$ operation savings. However, because modular additions in $e_j$ do not algebraically cancel through the $\Sigma_1$ and $\text{Ch}$ functions of subsequent rounds, the asymptotic complexity remains $\Theta(k)$. The route is **KILLED** as a standalone $10^9\times$ breakthrough.
