import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Central configuration for the Speech-to-Text application."""

    # Flask
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key-in-production")
    DEBUG = True

    # Folders
    BASE_DIR = BASE_DIR
    DATABASE_DIR = os.path.join(BASE_DIR, "database")
    DATABASE_PATH = os.path.join(DATABASE_DIR, "speech.db")

    RECORDINGS_FOLDER = os.path.join(BASE_DIR, "recordings")
    UPLOADS_FOLDER = os.path.join(BASE_DIR, "uploads")
    TRANSCRIPTS_FOLDER = os.path.join(BASE_DIR, "transcripts")

    # Upload constraints
    ALLOWED_EXTENSIONS = {"wav", "mp3", "m4a", "ogg", "webm", "flac", "aac"}
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB

    # Speech recognition
    DEFAULT_LANGUAGE = "en-US"
    SUPPORTED_LANGUAGES = {
        "en-US": "English (US)",
        "en-IN": "English (India)",
        "hi-IN": "Hindi",
        "es-ES": "Spanish",
        "fr-FR": "French",
        "de-DE": "German",
    }

    @staticmethod
    def ensure_folders():
        for folder in [
            Config.DATABASE_DIR,
            Config.RECORDINGS_FOLDER,
            Config.UPLOADS_FOLDER,
            Config.TRANSCRIPTS_FOLDER,
        ]:
            os.makedirs(folder, exist_ok=True)
