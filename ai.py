import os

from dotenv import load_dotenv

# Read the secret settings from the .env file in the project folder (if there is one).
# The .env file is listed in .gitignore, so it never goes to GitHub.
load_dotenv()

# Model names change over time. If the AI test reports a model problem, put a current
# name in your .env file as GEMINI_MODEL=... (see the list at aistudio.google.com).
DEFAULT_MODEL = "gemini-3.5-flash-lite"
TIMEOUT_MS = 12000


class AIError(Exception):
    """Raised when the AI could not give a usable answer."""


def get_api_key():
    return os.environ.get("GEMINI_API_KEY", "").strip()


def get_model():
    return os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL


def ai_available():
    """True if an API key has been set."""
    return bool(get_api_key())


def build_instruction(tone_name, tone_description):
    """The rules the AI must follow. Only the wording may change."""
    return (
        "You reword short messages for a student exam-planner app. "
        f"Rewrite the message in this tone: {tone_description}. "
        "Rules: keep every number, hour value, score and subject name exactly as written, "
        "and write numbers as digits. Do not add new facts, numbers, advice or promises, "
        "and do not remove any fact. Keep it under 90 words. Tease at most playfully and "
        "never insult the student's intelligence or personal traits. Never suggest skipping "
        "sleep or anything unsafe. Reply with only the rewritten message, with no quotes "
        "and no explanation."
    )


def rewrite_message(text, tone_name, tone_description):
    """Ask the Gemini API to reword text in the given tone. Raises AIError on any problem."""
    key = get_api_key()
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_MS))
        response = client.models.generate_content(
            model=get_model(),
            contents=text,
            config=types.GenerateContentConfig(
                system_instruction=build_instruction(tone_name, tone_description),
                temperature=0.8,
                max_output_tokens=800,
            ),
        )
        reply = (response.text or "").strip()
    except Exception as error:
        message = str(error) or type(error).__name__
        if key:
            message = message.replace(key, "***")   # never show the secret key
        raise AIError(message) from None

    if not reply:
        raise AIError("The AI returned an empty reply.")
    return reply


def test_connection():
    """Try one small request. Returns (worked, message) for the settings menu."""
    if not ai_available():
        return False, "No GEMINI_API_KEY found in your .env file."
    try:
        reply = rewrite_message("Today: Signals 2h.", "casual", "friendly and casual")
    except AIError as error:
        return False, (
            f"The request failed: {error}\n"
            "If this mentions the model, set GEMINI_MODEL in your .env file to a current model name."
        )
    return True, f"Connected using model {get_model()}. Sample reply: {reply}"