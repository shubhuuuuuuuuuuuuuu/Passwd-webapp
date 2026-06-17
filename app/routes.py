from flask import Blueprint, render_template, request, jsonify
from flask_login import current_user, login_required
from app.password_utils import check_strength, generate_password
from app.models import is_common_password
from app.extensions import get_mongo_client, summarize_mongo_error, get_db
from app.logger import log_event
from pymongo.errors import PyMongoError

main = Blueprint("main", __name__)


@main.route("/my-logs")
@login_required
def my_logs():

    logs = list(
        get_db().logs.find(
            {
                "username": current_user.username
            }
        ).sort("timestamp", -1)
    )

    return render_template(
        "my_logs.html",
        logs=logs
    )


@main.route("/")
def index():
    return render_template("index.html")


@main.route("/check", methods=["GET", "POST"])
def check():
    result = None
    checked_password = ""
    common = False

    if request.method == "POST":
        checked_password = request.form.get("password", "")
        result = check_strength(checked_password)
        common = is_common_password(checked_password)

    return render_template(
        "password_check.html",
        result=result,
        password=checked_password,
        is_common=common,
    )


@main.route("/api/check-strength", methods=["POST"])
def api_check_strength():
    """AJAX endpoint for live strength checking as user types."""
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    result = check_strength(password)
    common = is_common_password(password, use_database=False)
    result["is_common"] = common
    return jsonify(result)


@main.route("/health")
def health():
    try:
        get_mongo_client().admin.command("ping")
    except PyMongoError as exc:
        return jsonify(
            {
                "status": "error",
                "database": "disconnected",
                "message": summarize_mongo_error(exc),
            }
        ), 503

    return jsonify({"status": "ok", "database": "connected"})


@main.route("/generate")
def generate():
    return render_template("generate.html")


@main.route("/api/generate", methods=["POST"])
def api_generate():
    """AJAX endpoint for password generation."""
    data = request.get_json(silent=True) or {}

    try:
        length = int(data.get("length", 16))
    except (TypeError, ValueError):
        length = 16

    use_upper = data.get("use_upper", True)
    use_digits = data.get("use_digits", True)
    use_symbols = data.get("use_symbols", True)

    password = generate_password(
        length=length,
        use_upper=use_upper,
        use_digits=use_digits,
        use_symbols=use_symbols,
    )

    strength = check_strength(password)

    # Log generation event (never store the actual password)
    log_event(
        "password_generated",
        username=(
            current_user.username
            if current_user.is_authenticated
            else "guest"
        ),
        details={
            "length": length,
            "use_upper": use_upper,
            "use_digits": use_digits,
            "use_symbols": use_symbols,
        }
    )

    return jsonify(
        {
            "password": password,
            "strength": strength,
        }
    )