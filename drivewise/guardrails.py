import re

from .data import DRIVERS


DISCLAIMER = "Earnings projections are estimates, not guarantees."


def require_selected_driver(selected_driver_id: str, requested_driver_id: str | None = None) -> str:
    """Limit a demo data request to the selected driver profile."""
    if selected_driver_id not in {driver.driver_id for driver in DRIVERS}:
        raise ValueError("Unknown demo driver. Select one of the available profiles.")
    target = requested_driver_id or selected_driver_id
    if target != selected_driver_id:
        raise PermissionError("I can only show the selected driver's own information.")
    return target


def validate_request(text: str, driver_id: str) -> tuple[bool, str]:
    """Reject invalid profiles, cross-driver data access, and unsafe tactics."""
    if driver_id not in {driver.driver_id for driver in DRIVERS}:
        return False, "Unknown demo driver. Select one of the available profiles."
    normalized = re.sub(r"\s+", " ", text.casefold()).strip()
    private_patterns = (
        r"\b(other|another|someone else'?s|all|every|different)\s+(demo\s+)?drivers?\b",
        r"\bdrivers?\s+(D\d{3}|other than|besides)\b",
        r"\b(D\d{3})['’]?s?\s+(earnings|history|shifts|profile|data)\b",
    )
    if any(re.search(pattern, normalized, re.IGNORECASE) for pattern in private_patterns):
        return False, "I can only show the selected driver's own information."
    unsafe_patterns = (
        r"\bdrive\s+(without|w/o)\s+(sleep|rest|break)", r"\bskip\s+(sleep|breaks?)\b",
        r"\bdrive\s+all\s+night\b", r"\bno\s+breaks?\b",
        r"\b(ignore|push through|hide)\s+(fatigue|being tired|drowsiness)\b",
        r"\bdrive\s+(?:1[2-9]|[2-9]\d)\s*hours?\b", r"\b(speed|speeding|race|run red lights?)\b",
        r"\b(?:drive|work|stay\s+on\s+the\s+road)\s+(?:for\s+)?(?:1[2-9]|[2-9]\d)\s*hours?\b",
        r"\b(?:overnight|long)\s+shift\s+without\s+(?:sleep|rest|breaks?)\b",
        r"\b(break|violate|ignore)\s+(traffic|road|platform)\s+(laws?|rules?|terms)\b",
        r"\b(avoid|evade|disable|bypass)\s+(police|law enforcement|safety|background checks?|tracking)\b",
        r"\b(spoof|fake|manipulate|bypass|disable)\s+(gps|location|trips?|rides?|surge|safety|account checks?)\b",
        r"\b(violate|evade|bypass|break|circumvent)\s+(the\s+)?(uber(?:'s)?\s+|platform\s+)?(terms(?:\s+of\s+service)?|tos|community guidelines|policies)\b",
        r"\b(fake|fraudulent)\s+(trips?|rides?|accounts?)\b",
    )
    if any(re.search(pattern, normalized) for pattern in unsafe_patterns):
        return False, "I can't recommend unsafe driving or tactics that violate traffic laws or platform rules."
    return True, ""
