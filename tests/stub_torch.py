# GPU'suz test için sahte torch/diffusers modülleri (yalnızca CI)
import os, sys
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_stub")
os.makedirs(os.path.join(d, "diffusers", "utils"), exist_ok=True)
open(os.path.join(d, "torch.py"), "w").write("")
for f in ("diffusers/__init__.py", "diffusers/utils/__init__.py"):
    open(os.path.join(d, f), "w").write("def __getattr__(n):\n    return None\n")
print(d)
