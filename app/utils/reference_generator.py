import secrets
from datetime import datetime, timezone


def generate_reference(prefix: str) -> str:
    """Generate a readable unique reference like HX-20261202-A1B2C3."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = secrets.token_hex(3).upper()
    return f"{prefix}-{stamp}-{suffix}"


def generate_booking_reference() -> str:
    return generate_reference("HX")


def generate_invoice_number() -> str:
    return generate_reference("INV")


def generate_payment_reference() -> str:
    return generate_reference("PAY")


def generate_order_number() -> str:
    return generate_reference("ORD")


def generate_po_number() -> str:
    return generate_reference("PO")
