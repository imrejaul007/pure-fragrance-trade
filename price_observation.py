"""Parse dated USD observations without coercing corrupted or sub-cent prices."""
import re
from decimal import Decimal

def money(value, *, allow_approx=True):
    if not isinstance(value,str) or len(value)>24:
        raise ValueError("Invalid historical USD amount")
    pattern=r"≈?\$(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,2})?"
    if not re.fullmatch(pattern,value) or (not allow_approx and value.startswith("≈")):
        raise ValueError("Invalid historical USD amount")
    cents=int(Decimal(value.removeprefix("≈").removeprefix("$").replace(",",""))*100)
    if not 0<cents<=2**63-1:
        raise ValueError("Historical USD amount out of range")
    return cents
