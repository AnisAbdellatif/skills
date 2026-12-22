import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from choose_model import infer_complexity

for task, want in {
    "Review the authentication and cryptography code": "critical",
    "Fix the authorization bypass vulnerabilities": "critical",
    "Refactoring the storage layer": "complex",
    "Add the author field to the page": "standard",
    "fix lint": "trivial",
}.items():
    assert infer_complexity(task) == want, (task, infer_complexity(task), want)
print("ok")
