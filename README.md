# BB84 Qubit Simulation

BB84 quantum key distribution simulated with real single-qubit circuits in Qiskit.
Eve always performs an intercept-resend attack.

## What it shows
- QBER with and without Eve (about 0 vs about 0.25)
- Fraction of bits kept (about 0.5)
- Probability of detecting Eve
- The circuit for one exchange (X gate = bit, H gate = basis)

## Files
- `app.py` – Streamlit dashboard
- `bb84_core.py` – Qiskit simulation code
- `bb84.ipynb` – Colab notebook with all graphs

## Run it
pip install -r requirements.txt
python -m streamlit run app.py

## Formulas
- QBER = mismatches / kept bits
- Kept fraction = kept bits / qubits sent
- Detection = 1 − (1 − QBER)^k, for k compared bits
## Live Demo
https://bb84qubitsimulation-dcekcewu7ihywb44vvx65p.streamlit.app/
