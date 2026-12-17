"""Loads one solved case with an explicit standalone response into the final220 engine (per-process cache)."""
from best220 import *
C = {}
def load(case, stand):
    if (case, stand) not in C:
        C.clear(); real = ss._prepare_case; ss._prepare_case = lambda p: real(p, horn_response=Path(stand))
        try: C[(case, stand)] = Best(case)
        finally: ss._prepare_case = real
    return C[(case, stand)]
