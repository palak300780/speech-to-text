# 🎙️ VoiceScript — Speech-to-Text Transcription Web App

A full-stack web application that converts audio recordings into text using
the `SpeechRecognition` Python library. Built as an AI Internship project.

## ✨ Features

- **User accounts** — register/login with hashed passwords (session-based auth)
- **Live browser recording** — record straight from your microphone with a
  live waveform visualizer, timer, and playback before submitting
- **File upload** — upload WAV / MP3 / M4A / OGG / FLAC / AAC files for transcription
- **Multi-language support** — English, Hindi, Spanish, French, German
- **Dashboard** — quick stats (total transcriptions, duration, word count)
- **History & search** — browse and search all past transcripts
- **Transcript detail view** — copy to clipboard, download as `.txt`, delete
- **Profile & settings** — update account info, default language, change password
- **Clean, modern, responsive UI** — no page feels cluttered; minimal buttons per screen

## 🗂️ Project Structure

```
speech_to_text_project/
│   app.py                # Main Flask app & routes
│   auth.py                # Login / register / logout blueprint
│   config.py               # Central configuration
│   database.py              # SQLite connection & schema
│   speech.py               # Speech-to-text logic (SpeechRecognition + pydub)
│   utils.py                # Helper functions
│   requirement.txt
│   README.md
│
├───database/          → speech.db (SQLite, auto-created)
├───recordings/        → saved browser recordings
├───uploads/            → uploaded audio files
├───transcripts/         → saved .txt transcripts
├───static/            → CSS & JS
└───templates/          → HTML (Jinja2)
```

## ⚙️ Setup Instructions

### 1. Install Python dependencies
```bash
pip install -r requirement.txt
```

### 2. Install FFmpeg (required by pydub for audio conversion)

- **Windows**: Download from https://ffmpeg.org/download.html, extract, and
  add the `bin` folder to your system PATH.
- **macOS**: `brew install ffmpeg`
- **Linux**: `sudo apt install ffmpeg`

Verify with:
```bash
ffmpeg -version
```

### 3. Run the application
```bash
python app.py
```

Then open **http://localhost:5000** in your browser.

> ⚠️ The Google Web Speech API (used via `recognize_google`) requires an
> active **internet connection** to transcribe audio — it is free but not
> unlimited, so avoid extremely high request volumes.

## 🔑 How It Works

1. **Register/Login** to create your account.
2. Go to **Record** to capture audio via your microphone, or **Upload** to
   submit an existing audio file.
3. The audio is converted to 16kHz mono WAV (via `pydub`) and sent to
   `SpeechRecognition`'s `recognize_google()` function.
4. The resulting transcript is saved to the SQLite database and a `.txt`
   copy is stored in `transcripts/`.
5. View, search, copy, download, or delete transcripts anytime from
   **History**.

## 🛠️ Tech Stack

- **Backend**: Python, Flask
- **Database**: SQLite
- **Speech Recognition**: `SpeechRecognition` (Google Web Speech API), `pydub`
- **Frontend**: HTML5, CSS3 (custom design system), Vanilla JavaScript
- **Audio Capture**: Browser `MediaRecorder` API

## 📌 Notes

- Passwords are hashed using Werkzeug's `generate_password_hash`.
- All audio/transcript access is scoped to the logged-in user.
- Default credentials are not seeded — register a new account to begin.
