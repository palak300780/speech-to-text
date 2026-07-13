import os
import uuid
from datetime import datetime

from config import Config


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS
    )


def generate_unique_filename(original_filename):
    ext = original_filename.rsplit(".", 1)[1].lower() if "." in original_filename else "wav"
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    return unique_name


def format_datetime(iso_string, fmt="%d %b %Y, %I:%M %p"):
    try:
        dt = datetime.fromisoformat(iso_string)
        return dt.strftime(fmt)
    except (ValueError, TypeError):
        return iso_string


def format_duration(seconds):
    try:
        seconds = float(seconds)
    except (TypeError, ValueError):
        return "0:00"
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"


def word_count(text):
    if not text:
        return 0
    return len(text.split())


def save_transcript_txt(transcript_id, title, text):
    """Save a plain-text copy of the transcript to the transcripts folder."""
    Config.ensure_folders()
    filename = f"transcript_{transcript_id}.txt"
    path = os.path.join(Config.TRANSCRIPTS_FOLDER, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"Title: {title}\n")
        f.write("-" * 40 + "\n\n")
        f.write(text or "")
    return filename
