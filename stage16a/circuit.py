"""Stage 16A: Exact Reversible Circuit Simulator, DAG & Quantum Resource Tracker."""

from typing import List, Tuple, Dict, Any, Optional, Set
import copy


class ReversibleGate:
    """Represents a reversible quantum/classical gate."""
    def __init__(self, name: str, controls: List[int], targets: List[int]):
        self.name = name
        self.controls = list(controls)
        self.targets = list(targets)

    def inverse(self) -> 'ReversibleGate':
        # Self-inverse gates: X, CNOT, Toffoli
        return ReversibleGate(self.name, self.controls, self.targets)

    def __repr__(self):
        return f"{self.name}(c={self.controls}, t={self.targets})"


class ReversibleCircuit:
    """Manages exact reversible circuits, state simulation, and quantum resource metrics."""

    def __init__(self, num_qubits: int = 0):
        self.num_qubits = num_qubits
        self.gates: List[ReversibleGate] = []
        self.ancillae: Set[int] = set()
        self.qubit_names: Dict[int, str] = {}

    def allocate_qubit(self, name: str = "", is_ancilla: bool = False) -> int:
        q = self.num_qubits
        self.num_qubits += 1
        if name:
            self.qubit_names[q] = name
        if is_ancilla:
            self.ancillae.add(q)
        return q

    def allocate_register(self, width: int, prefix: str = "", is_ancilla: bool = False) -> List[int]:
        reg = []
        for i in range(width):
            name = f"{prefix}_{i}" if prefix else ""
            reg.append(self.allocate_qubit(name=name, is_ancilla=is_ancilla))
        return reg

    def x(self, target: int):
        assert 0 <= target < self.num_qubits
        self.gates.append(ReversibleGate("X", [], [target]))

    def cnot(self, control: int, target: int):
        assert 0 <= control < self.num_qubits
        assert 0 <= target < self.num_qubits
        assert control != target
        self.gates.append(ReversibleGate("CNOT", [control], [target]))

    def toffoli(self, control1: int, control2: int, target: int):
        assert 0 <= control1 < self.num_qubits
        assert 0 <= control2 < self.num_qubits
        assert 0 <= target < self.num_qubits
        assert len({control1, control2, target}) == 3
        self.gates.append(ReversibleGate("Toffoli", [control1, control2], [target]))

    def append_circuit(self, other: 'ReversibleCircuit', qubit_map: Optional[Dict[int, int]] = None):
        """Appends all gates from another circuit, optionally remapping qubit indices."""
        for g in other.gates:
            if qubit_map is not None:
                c = [qubit_map[q] for q in g.controls]
                t = [qubit_map[q] for q in g.targets]
            else:
                c = list(g.controls)
                t = list(g.targets)
            self.gates.append(ReversibleGate(g.name, c, t))

    def inverse(self) -> 'ReversibleCircuit':
        """Constructs exact inverse circuit."""
        inv = ReversibleCircuit(self.num_qubits)
        inv.ancillae = set(self.ancillae)
        inv.qubit_names = dict(self.qubit_names)
        for g in reversed(self.gates):
            inv.gates.append(g.inverse())
        return inv

    def execute(self, initial_state: List[int]) -> List[int]:
        """Simulates reversible circuit on a classical bitvector [0 or 1 for each qubit]."""
        assert len(initial_state) == self.num_qubits
        state = list(initial_state)

        for g in self.gates:
            if g.name == "X":
                t = g.targets[0]
                state[t] ^= 1
            elif g.name == "CNOT":
                c = g.controls[0]
                t = g.targets[0]
                if state[c] == 1:
                    state[t] ^= 1
            elif g.name == "Toffoli":
                c1, c2 = g.controls
                t = g.targets[0]
                if state[c1] == 1 and state[c2] == 1:
                    state[t] ^= 1
            else:
                raise ValueError(f"Unknown gate: {g.name}")

        return state

    def count_resources(self) -> Dict[str, Any]:
        """Calculates exact, itemized reversible and quantum resources."""
        num_x = 0
        num_cnot = 0
        num_toffoli = 0

        # Depth calculation per qubit
        qubit_layer = [0] * self.num_qubits
        t_depth_layer = [0] * self.num_qubits

        for g in self.gates:
            affected = g.controls + g.targets
            current_max_layer = max(qubit_layer[q] for q in affected) if affected else 0
            new_layer = current_max_layer + 1
            for q in affected:
                qubit_layer[q] = new_layer

            if g.name == "X":
                num_x += 1
            elif g.name == "CNOT":
                num_cnot += 1
            elif g.name == "Toffoli":
                num_toffoli += 1
                # Toffoli contributes 3 T-depth layers in standard Clifford+T decomposition
                current_t_max = max(t_depth_layer[q] for q in affected)
                new_t_layer = current_t_max + 3
                for q in affected:
                    t_depth_layer[q] = new_t_layer

        circuit_depth = max(qubit_layer) if qubit_layer else 0
        circuit_t_depth = max(t_depth_layer) if t_depth_layer else 0
        total_gates = num_x + num_cnot + num_toffoli

        # Standard Clifford+T decomposition without ancilla: 1 Toffoli = 7 T gates, 7 CNOTs, 2 H
        t_count = num_toffoli * 7

        return {
            "total_qubits": self.num_qubits,
            "logical_qubits": self.num_qubits - len(self.ancillae),
            "ancilla_qubits": len(self.ancillae),
            "total_gates": total_gates,
            "not_gates": num_x,
            "cnot_gates": num_cnot,
            "toffoli_gates": num_toffoli,
            "non_clifford_gates": num_toffoli,
            "t_count": t_count,
            "t_depth": circuit_t_depth,
            "circuit_depth": circuit_depth,
        }
