import json
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from typing import Dict, Any
from starlette.status import HTTP_200_OK, HTTP_400_BAD_REQUEST, HTTP_403_FORBIDDEN, HTTP_404_NOT_FOUND

from app.services.security_service  import signature_required
from app.utils.whatsapp_utils import (
    process_whatsapp_message,
    is_valid_whatsapp_message,
)

from app.log import log
from app.env import env

router = APIRouter(prefix="/webhook", tags=["WhatsApp Webhook"])



@router.get("")
async def verify(request: Request):
    """
    Webhook verification endpoint for WhatsApp API.
    """
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode and token:
        if mode == "subscribe" and token == env.VERIFY_TOKEN:
            log.info("WEBHOOK_VERIFIED")
            return PlainTextResponse(content=challenge, status_code=HTTP_200_OK)
        else:
            log.warning("VERIFICATION_FAILED")
            return JSONResponse(
                {"status": "error", "message": "Verification failed"},
                status_code=HTTP_403_FORBIDDEN,
            )
    else:
        log.warning("MISSING_PARAMETER")
        return JSONResponse(
            {"status": "error", "message": "Missing parameters"},
            status_code=HTTP_400_BAD_REQUEST,
        )


@router.post("", dependencies=[Depends(signature_required)])
async def webhook_post(request: Request):
    """
    Handle incoming webhook POST requests from WhatsApp.
    """
    try:
        body: Dict[str, Any] = await request.json()
    except json.JSONDecodeError:
        log.error("Failed to decode JSON")
        return JSONResponse(
            {"status": "error", "message": "Invalid JSON provided"},
            status_code=HTTP_400_BAD_REQUEST,
        )


    # Check if it's a WhatsApp status update
    if (
        body.get("entry", [{}])[0]
        .get("changes", [{}])[0]
        .get("value", {})
        .get("statuses")
    ):
        log.info("Received a WhatsApp status update.")
        return JSONResponse({"status": "ok"}, status_code=HTTP_200_OK)

    try:
        if is_valid_whatsapp_message(body):
            process_whatsapp_message(body)
            return JSONResponse({"status": "ok"}, status_code=HTTP_200_OK)
        else:
            log.warning("Invalid WhatsApp message received.")
            return JSONResponse(
                {"status": "error", "message": "Not a WhatsApp API event"},
                status_code=HTTP_404_NOT_FOUND,
            )
    except Exception as e:
        log.exception(f"Error handling WhatsApp webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))
