import os
import speech_recognition as sr
from pydub import AudioSegment

from config import Config


class TranscriptionError(Exception):
    """Raised when audio cannot be transcribed."""
    pass


def convert_to_wav(input_path, output_path=None):
    """
    Convert any supported audio file into a 16kHz mono WAV file
    that the SpeechRecognition library can process reliably.
    """
    if output_path is None:
        base, _ = os.path.splitext(input_path)
        output_path = base + "_converted.wav"

    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(output_path, format="wav")
    return output_path


def get_audio_duration(file_path):
    """Return duration of an audio file in seconds."""
    try:
        audio = AudioSegment.from_file(file_path)
        return round(len(audio) / 1000.0, 2)
    except Exception:
        return 0.0


def transcribe_audio_file(file_path, language="en-US"):
    """
    Transcribe an audio file to text using Google's free Web Speech API
    via the SpeechRecognition library.

    Returns a dict: {"text": str, "duration": float}
    Raises TranscriptionError on failure.
    """
    recognizer = sr.Recognizer()
    wav_path = None
    temp_created = False

    try:
        duration = get_audio_duration(file_path)

        # SpeechRecognition needs WAV/AIFF/FLAC - convert everything else
        if not file_path.lower().endswith(".wav"):
            wav_path = convert_to_wav(file_path)
            temp_created = True
        else:
            wav_path = file_path

        with sr.AudioFile(wav_path) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
            audio_data = recognizer.record(source)

        try:
            text = recognizer.recognize_google(audio_data, language=language)
        except sr.UnknownValueError:
            raise TranscriptionError(
                "Could not understand the audio. Please try speaking clearly "
                "or upload a clearer recording."
            )
        except sr.RequestError as e:
            raise TranscriptionError(
                f"Speech recognition service is unavailable right now ({e}). "
                "Please check your internet connection and try again."
            )

        return {"text": text, "duration": duration}

    finally:
        if temp_created and wav_path and os.path.exists(wav_path):
            os.remove(wav_path)
