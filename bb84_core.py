import base64
import io
import json
import random
import sys

from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler


# ---- BB84 core: real single-qubit circuits, run with Qiskit ----
def alice(bit, h):
    qc = QuantumCircuit(1, 1)
    if bit == 1:
        qc.x(0)          # X gate = the bit
    if h == 1:
        qc.h(0)          # H gate = the basis
    return qc


def bob(qc, h):
    if h == 1:
        qc.h(0)
    qc.measure(0, 0)
    result = StatevectorSampler().run([qc], shots=1).result()
    return int(list(result[0].data.c.get_counts())[0])


def eve(qc, h):
    eve_bit = bob(qc, h)
    return alice(eve_bit, h)


def run(rounds, with_eve):
    kept = 0
    mismatches = 0
    for i in range(rounds):
        bit = random.randint(0, 1)
        alice_h = random.randint(0, 1)
        bob_h = random.randint(0, 1)

        qc = alice(bit, alice_h)
        if with_eve:
            qc = eve(qc, random.randint(0, 1))
        bob_bit = bob(qc, bob_h)

        if alice_h == bob_h:
            kept += 1
            if bit != bob_bit:
                mismatches += 1
    return kept, mismatches

def exchange(rounds, with_eve):
    """Same as run(), but returns the actual sifted keys."""
    alice_key = []
    bob_key = []
    for i in range(rounds):
        bit = random.randint(0, 1)
        alice_h = random.randint(0, 1)
        bob_h = random.randint(0, 1)

        qc = alice(bit, alice_h)
        if with_eve:
            qc = eve(qc, random.randint(0, 1))
        bob_bit = bob(qc, bob_h)

        if alice_h == bob_h:          # sifting: keep matching bases only
            alice_key.append(bit)
            bob_key.append(bob_bit)
    return alice_key, bob_key

# ---- END OF BB84 CORE ----
def round_circuit(bit, a_h, b_h, e_h=None):
    qc = QuantumCircuit(1, 2)
    if bit == 1:
        qc.x(0)
    if a_h == 1:
        qc.h(0)
    qc.barrier()
    if e_h is not None:
        if e_h == 1:
            qc.h(0)
        qc.measure(0, 0)
        qc.reset(0)
        with qc.if_test((qc.clbits[0], 1)):
            qc.x(0)
        if e_h == 1:
            qc.h(0)
        qc.barrier()
    if b_h == 1:
        qc.h(0)
    qc.measure(0, 1)
    return qc


def kept_errors(rounds):
    errors = []
    for i in range(rounds):
        bit = random.randint(0, 1)
        a_h = random.randint(0, 1)
        b_h = random.randint(0, 1)
        qc = alice(bit, a_h)
        qc = eve(qc, random.randint(0, 1))
        bob_bit = bob(qc, b_h)
        if a_h == b_h:
            errors.append(bit != bob_bit)
    return errors


def main():
    cmd = sys.argv[1]
    if cmd == "run":
        kept, mism = run(int(sys.argv[2]), sys.argv[3] == "1")
        out = {"kept": kept, "mismatches": mism}
    elif cmd == "key":
        a_key, b_key = exchange(int(sys.argv[2]), sys.argv[3] == "1")
        out = {"alice": a_key, "bob": b_key}
    elif cmd == "detect":
        errors = kept_errors(int(sys.argv[2]))
        sizes = list(range(1, 21))
        detect = []
        for k in sizes:
            hits = sum(1 for _ in range(1000) if any(random.sample(errors, k)))
            detect.append(hits / 1000)
        out = {"sizes": sizes, "detect": detect}
    elif cmd == "kvq":
        sizes = [10, 30, 100, 300, 1000]
        out = {"sizes": sizes, "fractions": [run(s, False)[0] / s for s in sizes]}
    elif cmd == "circuit":
        bit, a_h, b_h, e_h = (int(x) for x in sys.argv[2:6])
        import matplotlib
        matplotlib.use("Agg")
        fig = round_circuit(bit, a_h, b_h, None if e_h < 0 else e_h).draw("mpl")
        buf = io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", dpi=150)
        out = {"png": base64.b64encode(buf.getvalue()).decode()}
    else:
        raise SystemExit("unknown command")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
