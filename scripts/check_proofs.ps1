# Checks every proof file with the independent checker (same as `make verify`, for Windows).
.venv\Scripts\python verify/check_proof.py (Get-ChildItem results/proofs/*.json).FullName --cache cache/patram
