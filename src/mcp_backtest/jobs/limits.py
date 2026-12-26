"""Shared research job timeout bounds (wall-clock seconds)."""
DEFAULT_TIMEOUT = 120
MIN_TIMEOUT = 10
MAX_TIMEOUT = 1800

def validate_timeout(value):
    if type(value) is not int or not MIN_TIMEOUT <= value <= MAX_TIMEOUT:
        raise ValueError(f"timeout_seconds must be an integer from {MIN_TIMEOUT} to {MAX_TIMEOUT}")
    return value
