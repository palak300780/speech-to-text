import os

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, jsonify, send_from_directory, abort
)
from werkzeug.utils import secure_filename

from config import Config
from database import init_db, get_db_connection, now_iso
from auth import auth_bp, login_required, current_user
from speech import transcribe_audio_file, TranscriptionError, get_audio_duration
from utils import (
    allowed_file, generate_unique_filename, format_datetime,
    format_duration, word_count, save_transcript_txt
)

app = Flask(__name__)
app.config.from_object(Config)
Config.ensure_folders()
init_db()

app.register_blueprint(auth_bp)

# Make helper functions available inside Jinja templates
app.jinja_env.filters["format_datetime"] = format_datetime
app.jinja_env.filters["format_duration"] = format_duration


# --------------------------------------------------------------------------
# Public pages
# --------------------------------------------------------------------------

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


# --------------------------------------------------------------------------
# Dashboard
# --------------------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()
    user_id = session["user_id"]

    stats = conn.execute(
        """
        SELECT
            COUNT(*) AS total_count,
            COALESCE(SUM(duration_seconds), 0) AS total_duration,
            COALESCE(SUM(word_count), 0) AS total_words
        FROM transcriptions WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()

    recent = conn.execute(
        """
        SELECT * FROM transcriptions
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 5
        """,
        (user_id,),
    ).fetchall()
    conn.close()

    return render_template(
        "dashboard.html", stats=stats, recent=recent, user=current_user()
    )


# --------------------------------------------------------------------------
# Recorder (browser microphone -> transcription)
# --------------------------------------------------------------------------

@app.route("/recorder")
@login_required
def recorder():
    return render_template(
        "recorder.html", languages=Config.SUPPORTED_LANGUAGES, user=current_user()
    )


@app.route("/api/transcribe-recording", methods=["POST"])
@login_required
def api_transcribe_recording():
    if "audio" not in request.files:
        return jsonify({"success": False, "error": "No audio data received."}), 400

    audio_file = request.files["audio"]
    language = request.form.get("language", Config.DEFAULT_LANGUAGE)
    title = request.form.get("title", "").strip() or "Untitled Recording"

    stored_filename = f"{generate_unique_filename('rec.webm')}"
    save_path = os.path.join(Config.RECORDINGS_FOLDER, stored_filename)
    audio_file.save(save_path)

    try:
        result = transcribe_audio_file(save_path, language=language)
    except TranscriptionError as e:
        return jsonify({"success": False, "error": str(e)}), 422
    except Exception as e:
        return jsonify({"success": False, "error": f"Unexpected error: {e}"}), 500

    conn = get_db_connection()
    cur = conn.execute(
        """
        INSERT INTO transcriptions
            (user_id, title, source, original_filename, stored_filename,
             transcript_text, language, duration_seconds, word_count, status, created_at)
        VALUES (?, ?, 'recording', ?, ?, ?, ?, ?, ?, 'completed', ?)
        """,
        (
            session["user_id"], title, stored_filename, stored_filename,
            result["text"], language, result["duration"],
            word_count(result["text"]), now_iso(),
        ),
    )
    transcript_id = cur.lastrowid
    conn.commit()
    conn.close()

    save_transcript_txt(transcript_id, title, result["text"])

    return jsonify({
        "success": True,
        "transcript_id": transcript_id,
        "text": result["text"],
        "redirect_url": url_for("view_transcript", transcript_id=transcript_id),
    })


# --------------------------------------------------------------------------
# Upload (existing audio file -> transcription)
# --------------------------------------------------------------------------

@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        if "audio_file" not in request.files or request.files["audio_file"].filename == "":
            flash("Please choose an audio file to upload.", "danger")
            return redirect(url_for("upload"))

        file = request.files["audio_file"]
        language = request.form.get("language", Config.DEFAULT_LANGUAGE)
        title = request.form.get("title", "").strip() or file.filename

        if not allowed_file(file.filename):
            flash(
                f"Unsupported file type. Allowed: {', '.join(Config.ALLOWED_EXTENSIONS)}",
                "danger",
            )
            return redirect(url_for("upload"))

        original_filename = secure_filename(file.filename)
        stored_filename = generate_unique_filename(original_filename)
        save_path = os.path.join(Config.UPLOADS_FOLDER, stored_filename)
        file.save(save_path)

        try:
            result = transcribe_audio_file(save_path, language=language)
        except TranscriptionError as e:
            flash(str(e), "danger")
            return redirect(url_for("upload"))
        except Exception as e:
            flash(f"Unexpected error while transcribing: {e}", "danger")
            return redirect(url_for("upload"))

        conn = get_db_connection()
        cur = conn.execute(
            """
            INSERT INTO transcriptions
                (user_id, title, source, original_filename, stored_filename,
                 transcript_text, language, duration_seconds, word_count, status, created_at)
            VALUES (?, ?, 'upload', ?, ?, ?, ?, ?, ?, 'completed', ?)
            """,
            (
                session["user_id"], title, original_filename, stored_filename,
                result["text"], language, result["duration"],
                word_count(result["text"]), now_iso(),
            ),
        )
        transcript_id = cur.lastrowid
        conn.commit()
        conn.close()

        save_transcript_txt(transcript_id, title, result["text"])

        flash("Audio transcribed successfully!", "success")
        return redirect(url_for("view_transcript", transcript_id=transcript_id))

    return render_template(
        "upload.html", languages=Config.SUPPORTED_LANGUAGES, user=current_user()
    )


# --------------------------------------------------------------------------
# History / listing
# --------------------------------------------------------------------------

@app.route("/history")
@login_required
def history():
    conn = get_db_connection()
    query = request.args.get("q", "").strip()

    if query:
        rows = conn.execute(
            """
            SELECT * FROM transcriptions
            WHERE user_id = ? AND (title LIKE ? OR transcript_text LIKE ?)
            ORDER BY created_at DESC
            """,
            (session["user_id"], f"%{query}%", f"%{query}%"),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM transcriptions WHERE user_id = ? ORDER BY created_at DESC",
            (session["user_id"],),
        ).fetchall()
    conn.close()

    return render_template("history.html", transcriptions=rows, query=query, user=current_user())


# --------------------------------------------------------------------------
# Single transcript view / delete / download
# --------------------------------------------------------------------------

@app.route("/transcript/<int:transcript_id>")
@login_required
def view_transcript(transcript_id):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM transcriptions WHERE id = ? AND user_id = ?",
        (transcript_id, session["user_id"]),
    ).fetchone()
    conn.close()

    if row is None:
        abort(404)

    return render_template("transcript.html", t=row, user=current_user())


@app.route("/transcript/<int:transcript_id>/delete", methods=["POST"])
@login_required
def delete_transcript(transcript_id):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM transcriptions WHERE id = ? AND user_id = ?",
        (transcript_id, session["user_id"]),
    ).fetchone()

    if row is None:
        conn.close()
        abort(404)

    # remove associated audio file
    for folder in (Config.RECORDINGS_FOLDER, Config.UPLOADS_FOLDER):
        path = os.path.join(folder, row["stored_filename"] or "")
        if row["stored_filename"] and os.path.exists(path):
            os.remove(path)

    # remove transcript txt file
    txt_path = os.path.join(Config.TRANSCRIPTS_FOLDER, f"transcript_{transcript_id}.txt")
    if os.path.exists(txt_path):
        os.remove(txt_path)

    conn.execute("DELETE FROM transcriptions WHERE id = ?", (transcript_id,))
    conn.commit()
    conn.close()

    flash("Transcript deleted.", "success")
    return redirect(url_for("history"))


@app.route("/transcript/<int:transcript_id>/download")
@login_required
def download_transcript(transcript_id):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM transcriptions WHERE id = ? AND user_id = ?",
        (transcript_id, session["user_id"]),
    ).fetchone()
    conn.close()

    if row is None:
        abort(404)

    filename = save_transcript_txt(transcript_id, row["title"], row["transcript_text"])
    return send_from_directory(
        Config.TRANSCRIPTS_FOLDER, filename, as_attachment=True,
        download_name=f"{row['title'] or 'transcript'}.txt",
    )


# --------------------------------------------------------------------------
# Profile & settings
# --------------------------------------------------------------------------

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    conn = get_db_connection()

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()

        if username and email:
            try:
                conn.execute(
                    "UPDATE users SET username = ?, email = ? WHERE id = ?",
                    (username, email, session["user_id"]),
                )
                conn.commit()
                session["username"] = username
                flash("Profile updated successfully.", "success")
            except Exception:
                flash("Username or email already in use.", "danger")
        conn.close()
        return redirect(url_for("profile"))

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()

    stats = conn.execute(
        "SELECT COUNT(*) AS total_count FROM transcriptions WHERE user_id = ?",
        (session["user_id"],),
    ).fetchone()
    conn.close()

    return render_template("profile.html", user=user, stats=stats)


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    conn = get_db_connection()

    if request.method == "POST":
        language = request.form.get("language", Config.DEFAULT_LANGUAGE)
        theme = request.form.get("theme", "light")
        conn.execute(
            "UPDATE users SET language = ?, theme = ? WHERE id = ?",
            (language, theme, session["user_id"]),
        )
        conn.commit()
        flash("Settings saved.", "success")

    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()
    conn.close()

    return render_template("settings.html", user=user, languages=Config.SUPPORTED_LANGUAGES)


@app.route("/settings/change-password", methods=["POST"])
@login_required
def change_password():
    from werkzeug.security import generate_password_hash, check_password_hash

    current_pw = request.form.get("current_password", "")
    new_pw = request.form.get("new_password", "")
    confirm_pw = request.form.get("confirm_new_password", "")

    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()

    if not user or not check_password_hash(user["password_hash"], current_pw):
        flash("Current password is incorrect.", "danger")
    elif len(new_pw) < 6:
        flash("New password must be at least 6 characters.", "danger")
    elif new_pw != confirm_pw:
        flash("New passwords do not match.", "danger")
    else:
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (generate_password_hash(new_pw), session["user_id"]),
        )
        conn.commit()
        flash("Password changed successfully.", "success")

    conn.close()
    return redirect(url_for("settings"))


# --------------------------------------------------------------------------
# Error handlers
# --------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000, use_reloader=False)
