import requests
import re
from fastapi.responses import JSONResponse
from app.services.gemini_ai_service import generate_response

from app.log import log

from app.env import env

def log_http_response(response):
    log.info(f"Status: {response.status_code}")
    log.info(f"Content-type: {response.headers.get('content-type')}")
    log.info(f"Body: {response.text}")


def get_text_message_input(recipient: str, text: str) -> dict:
    """
    Create the JSON payload to send a text message to WhatsApp API.
    """
    return {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "text",
        "text": {"preview_url": False, "body": text},
    }


def send_message(data: dict):
    """
    Send a message to the WhatsApp Cloud API using the provided payload.
    """
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {env.ACCESS_TOKEN}",
    }

    url = f"https://graph.facebook.com/{env.VERSION}/{env.PHONE_NUMBER_ID}/messages"

    try:
        response = requests.post(url, json=data, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.Timeout:
        log.error("Timeout occurred while sending message")
        return JSONResponse(
            {"status": "error", "message": "Request timed out"}, status_code=408
        )
    except requests.RequestException as e:
        log.error(f"Request failed due to: {e}")
        return JSONResponse(
            {"status": "error", "message": "Failed to send message"}, status_code=500
        )
    else:
        log_http_response(response)
        return response


def process_text_for_whatsapp(text: str) -> str:
    """
    Process text formatting for WhatsApp: remove 【 】and convert **bold** → *bold*.
    """
    # Remove brackets like 【example】
    text = re.sub(r"\【.*?\】", "", text).strip()

    # Replace **word** with *word*
    whatsapp_style_text = re.sub(r"\*\*(.*?)\*\*", r"*\1*", text)

    return whatsapp_style_text


def process_whatsapp_message(body: dict):
    """
    Extract WhatsApp message content, generate AI response, and send it back.
    """
    wa_id = body["entry"][0]["changes"][0]["value"]["contacts"][0]["wa_id"]
    name = body["entry"][0]["changes"][0]["value"]["contacts"][0]["profile"]["name"]

    message = body["entry"][0]["changes"][0]["value"]["messages"][0]
    message_body = message["text"]["body"]

    # Generate response using your AI service
    response = generate_response(message_body, wa_id, name)
    response = process_text_for_whatsapp(response)

    data = get_text_message_input(env.RECIPIENT_WAID, response)
    send_message(data)


def is_valid_whatsapp_message(body: dict) -> bool:
    """
    Validate if incoming webhook payload is a proper WhatsApp message event.
    """
    return (
        body.get("object")
        and body.get("entry")
        and body["entry"][0].get("changes")
        and body["entry"][0]["changes"][0].get("value")
        and body["entry"][0]["changes"][0]["value"].get("messages")
        and body["entry"][0]["changes"][0]["value"]["messages"][0]
    )
