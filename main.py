from fastapi import FastAPI
from app.router.webhook_routers import router as webhook_router
import app.log as log_module
from app.log import log

app = FastAPI(title="WhatsApp Webhook API")

# Register the webhook routes
app.include_router(webhook_router)
log_module.init()
log.info("Bot started")

@app.get("/")
def root():
    return {"message": "FastAPI WhatsApp Webhook running!"}

