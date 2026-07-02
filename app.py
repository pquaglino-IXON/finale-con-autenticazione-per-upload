import hmac
import os
from functools import wraps
from flask import (
    Flask,
    render_template,
    send_file,
    abort,
    request,
    redirect,
    url_for,
    flash,
    Response,
)
from werkzeug.utils import secure_filename

app = Flask(__name__)

# Necessaria per i messaggi flash (upload/eliminazione riusciti o falliti).
# In produzione impostala tramite variabile d'ambiente SECRET_KEY.
# Per generare una chiave:
# python3 -c "import secrets; print(secrets.token_hex(32))"
app.secret_key = os.environ.get("SECRET_KEY", "cambia-questa-chiave")

# Cartella dove risiedono i video (montata come volume separato dal container)
VIDEO_DIR = os.environ.get("VIDEO_DIR", "/videos")

# Estensioni video supportate, in ordine di preferenza
ALLOWED_EXTENSIONS = [".mp4", ".webm", ".ogg"]

MIME_TYPES = {
    ".mp4": "mp4",
    ".webm": "webm",
    ".ogg": "ogg",
}

# Limite dimensione upload (default 2 GB, sovrascrivibile via env var)
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "2048"))
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

# Credenziali per l'autenticazione di base (proteggono upload/eliminazione
# e la pagina di gestione). Da impostare sempre tramite variabili
# d'ambiente in un deployment reale.
AUTH_USERNAME = os.environ.get("AUTH_USERNAME", "admin")
AUTH_PASSWORD = os.environ.get("AUTH_PASSWORD", "admin")


def check_auth(username, password):
    """Confronta le credenziali fornite con quelle configurate, usando un
    confronto a tempo costante per evitare timing attack."""
    return hmac.compare_digest(username, AUTH_USERNAME) and hmac.compare_digest(
        password, AUTH_PASSWORD
    )


def authenticate():
    return Response(
        "Autenticazione richiesta per accedere a quest'area.",
        401,
        {"WWW-Authenticate": 'Basic realm="Area riservata"'},
    )


def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)

    return decorated


def find_video_file(name):
    """Cerca un file video il cui nome (senza estensione) corrisponde a `name`."""
    # Evita path traversal (es. name = "../../etc/passwd")
    if "/" in name or "\\" in name or name in ("", ".", ".."):
        return None

    for ext in ALLOWED_EXTENSIONS:
        path = os.path.join(VIDEO_DIR, name + ext)
        if os.path.isfile(path):
            return path, ext
    return None, None


@app.route("/")
@requires_auth
def index():
    """Pagina indice con l'elenco dei video disponibili (utile per debug)."""
    videos = []
    if os.path.isdir(VIDEO_DIR):
        for f in os.listdir(VIDEO_DIR):
            base, ext = os.path.splitext(f)
            if ext.lower() in ALLOWED_EXTENSIONS:
                videos.append(base)
    return render_template("index.html", videos=sorted(videos))


@app.route("/upload", methods=["POST"])
@requires_auth
def upload_video():
    """Carica un nuovo file video nella cartella VIDEO_DIR."""
    file = request.files.get("video")

    if file is None or file.filename == "":
        flash("Nessun file selezionato.", "error")
        return redirect(url_for("index"))

    filename = secure_filename(file.filename)
    ext = os.path.splitext(filename)[1].lower()

    if ext not in ALLOWED_EXTENSIONS:
        flash(
            f"Formato non supportato ({ext or 'sconosciuto'}). "
            f"Estensioni ammesse: {', '.join(ALLOWED_EXTENSIONS)}.",
            "error",
        )
        return redirect(url_for("index"))

    if not os.path.isdir(VIDEO_DIR):
        os.makedirs(VIDEO_DIR, exist_ok=True)

    dest_path = os.path.join(VIDEO_DIR, filename)
    file.save(dest_path)

    flash(f"Video '{filename}' caricato correttamente.", "success")
    return redirect(url_for("index"))


@app.route("/delete/<name>", methods=["POST"])
@requires_auth
def delete_video(name):
    """Elimina un video esistente dalla cartella VIDEO_DIR."""
    path, _ext = find_video_file(name)
    if path is None:
        flash(f"Video '{name}' non trovato.", "error")
        return redirect(url_for("index"))

    try:
        os.remove(path)
        flash(f"Video '{name}' eliminato.", "success")
    except OSError as e:
        flash(f"Impossibile eliminare '{name}': {e}", "error")

    return redirect(url_for("index"))


@app.route("/<name>/")
def show_video(name):
    """Pagina HTML che mostra il video corrispondente in loop."""
    path, ext = find_video_file(name)
    if path is None:
        abort(404)
    return render_template(
        "player.html",
        video_name=name,
        video_mime=MIME_TYPES.get(ext, "mp4"),
    )


@app.route("/<name>/stream")
def stream_video(name):
    """Serve il file video vero e proprio, con supporto alle richieste range
    (necessario per il seek e per una riproduzione fluida nel <video> tag)."""
    path, _ext = find_video_file(name)
    if path is None:
        abort(404)
    return send_file(path, conditional=True)


@app.errorhandler(404)
def not_found(_e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
