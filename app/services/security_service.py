
import hashlib
import hmac
from fastapi import Request, HTTPException, status, Depends

from app.log import log
from app.env import env

def validate_signature(payload: str, signature: str) -> bool:
    """
    Validate the incoming payload's signature against our expected signature.
    """
    expected_signature = hmac.new(
        bytes(env.APP_SECRET, "latin-1"),
        msg=payload.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).hexdigest()

    # Compare safely
    return hmac.compare_digest(expected_signature, signature)


async def signature_required(request: Request):
    """
    FastAPI dependency that validates the X-Hub-Signature-256 header for incoming webhook requests.
    Raises an HTTPException if the signature is invalid.
    """
    signature_header = request.headers.get("X-Hub-Signature-256", "")

    if not signature_header.startswith("sha256="):
        log.warning("Missing or invalid signature format in headers.")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing signature format.",
        )

    signature = signature_header[7:]  # remove 'sha256=' prefix

    # Read raw request body (it can only be read once)
    raw_body = await request.body()
    payload = raw_body.decode("utf-8")

    if not validate_signature(payload, signature):
        log.warning("Signature verification failed!")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid signature",
        )

    log.info("Signature verification succeeded.")
    return True  
