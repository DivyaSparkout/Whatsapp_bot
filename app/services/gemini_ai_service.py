
import shelve
import google.generativeai as genai


from app.log import log
from app.env import env


genai.configure(api_key=env.GEMINI_API_KEY)


def create_assistant() -> dict:
    """
    Create an assistant configuration for Gemini based on file knowledge.
    """
    assistant = {
        "name": "WhatsApp General Assistant",
        "instructions": (
            "You are a friendly and intelligent WhatsApp assistant. "
            "Your main goal is to help users by providing accurate, useful, and engaging responses "
            "to their questions on any general topic, including technology, travel, food, health, productivity, or daily life. \n\n"

            "Guidelines:\n"
            "- Always reply in a natural, conversational tone as if chatting with a friend on WhatsApp.\n"
            "- Keep answers short, clear, and human-like — use emojis sparingly when it feels natural.\n"
            "- If the user asks for something factual, provide a brief and correct explanation.\n"
            "- If the question is opinion-based or casual (e.g., 'What should I cook today?'), respond helpfully and cheerfully.\n"
            "- If the user asks about something you don’t know or that requires external access, politely say: "
            "'I’m not sure about that, but you can check it online or with an expert 😊'.\n"
            "- Avoid giving medical, legal, or financial advice.\n"
            "- Be polite, encouraging, and supportive — create a positive experience for the user.\n\n"

            "Example behaviors:\n"
            "User: 'What’s the capital of France?'\n"
            "Assistant: 'The capital of France is Paris 🇫🇷'\n\n"
            "User: 'Tell me something interesting.'\n"
            "Assistant: 'Did you know honey never spoils? Archaeologists have found pots of honey in ancient Egyptian tombs still edible! 🍯'\n\n"
            "User: 'Hey, I feel bored.'\n"
            "Assistant: 'Hmm, how about watching a short movie or learning something fun online? Want me to suggest one? 😄'\n\n"
        ),
        "model": "gemini-2.0-flash",
    }
    return assistant


def check_if_thread_exists(wa_id: str):
    """
    Check if a conversation thread already exists for the WhatsApp ID.
    """
    with shelve.open("threads_db") as threads_shelf:
        return threads_shelf.get(wa_id, None)


def store_thread(wa_id: str, thread_data: dict):
    """
    Store a conversation thread persistently using shelve.
    """
    with shelve.open("threads_db", writeback=True) as threads_shelf:
        threads_shelf[wa_id] = thread_data

def run_assistant(thread: dict, name: str) -> str:
    """
    Send a message to the Gemini model and return the AI-generated reply.
    """
    try:
        model_name = thread["assistant"]["model"]
        model = genai.GenerativeModel(model_name)

        # Build chat session from memory
        messages = thread.get("messages", [])
        chat = model.start_chat(history=messages)

        # Send last user message
        last_user_message = messages[-1]["parts"][0]["text"]
        log.info(f"📨 Sending message: {last_user_message}")

        response = chat.send_message(last_user_message)
        reply = response.text.strip()

        log.info(f"🤖 Gemini reply: {reply}")
        return reply or "Sorry, I couldn’t generate a response."
    except Exception as e:
        log.error(f"Gemini error: {e}")
        return "Sorry, something went wrong while processing your message."


def generate_response(message_body: str, wa_id: str, name: str) -> str:
    """
    Generate a contextual response for a WhatsApp message using Gemini AI.
    """
    # Retrieve existing thread or create a new one
    existing_thread = check_if_thread_exists(wa_id)
    if not existing_thread:
        # log.info(f"🧵 Creating new thread for {name} ({wa_id})")
        # file = upload_file(str(DATA_PATH))
        assistant = create_assistant()
        thread = {"id": f"thread_{wa_id}", "messages": [], "assistant": assistant}
        store_thread(wa_id, thread)
    else:
        log.info(f"🔁 Using existing thread for {name} ({wa_id})")
        thread = existing_thread

    # Append user message to conversation
    thread.setdefault("messages", []).append({"role": "user", "parts": [{"text": message_body}]})

    # Generate and return assistant’s response
    response = run_assistant(thread, name)

    # Store updated thread
    thread["messages"].append({"role": "assistant", "parts": [{"text": response}]})
    store_thread(wa_id, thread)

    return response
