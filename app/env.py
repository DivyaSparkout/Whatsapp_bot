from dotenv import find_dotenv, load_dotenv
from pydantic_settings import BaseSettings
from typing import List

# Load variables from .env file
load_dotenv(find_dotenv())

class _Settings(BaseSettings):
    APP_SECRET:str
    APP_ID:str
    ACCESS_TOKEN:str
    VERSION:str
    PHONE_NUMBER_ID:str
    VERIFY_TOKEN:str
    GEMINI_API_KEY:str
    RECIPIENT_WAID:str
    class Config:
        env_file = ".env"

env = _Settings()