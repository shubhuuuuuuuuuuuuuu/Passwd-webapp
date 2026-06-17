from flask_login import UserMixin
from app.extensions import bcrypt, get_db, login_manager
from bson import ObjectId
from pymongo.errors import DuplicateKeyError, PyMongoError
from time import monotonic


DEFAULT_COMMON_PASSWORDS = [
    "123456",
    "password",
    "123456789",
    "12345678",
    "qwerty",
    "abc123",
    "password1",
    "111111",
    "123123",
    "admin",
    "letmein",
    "welcome",
    "iloveyou",
    "monkey",
    "dragon",
    "football",
    "baseball",
    "sunshine",
]

DEFAULT_COMMON_PASSWORD_SET = set(DEFAULT_COMMON_PASSWORDS)
DB_RETRY_DELAY_SECONDS = 30
_db_retry_after = 0.0


def _remember_db_failure():
    global _db_retry_after
    _db_retry_after = monotonic() + DB_RETRY_DELAY_SECONDS


def _recent_db_failure():
    return monotonic() < _db_retry_after


def init_db(app):
    """Create indexes and seed starter common-password data."""
    if not app.config.get("MONGO_READY"):
        app.logger.warning("MongoDB setup skipped: %s", app.config.get("MONGO_ERROR"))
        return False

    try:
        with app.app_context():
            db = get_db()
            db.users.create_index("email", unique=True)
            db.users.create_index("username", unique=True)
            db.common_passwords.create_index("password", unique=True)

            if db.common_passwords.count_documents({}) == 0:
                db.common_passwords.insert_many(
                    [{"password": password} for password in DEFAULT_COMMON_PASSWORDS],
                    ordered=False,
                )
    except PyMongoError as exc:
        _remember_db_failure()
        app.logger.warning("MongoDB setup skipped: %s", exc)
        return False

    return True


class User(UserMixin):
    def __init__(self, user_doc):
        self.id = str(user_doc["_id"])
        self.username = user_doc["username"]
        self.email = user_doc["email"]
        self.password_hash = user_doc["password"]

    @staticmethod
    def find_by_email(email):
        return get_db().users.find_one({"email": email.lower()})

    @staticmethod
    def find_by_username(username):
        return get_db().users.find_one({"username": username})

    @staticmethod
    def find_by_id(user_id):
        if not ObjectId.is_valid(user_id):
            return None
        return get_db().users.find_one({"_id": ObjectId(user_id)})

    @staticmethod
    def create_user(username, email, password):
        password_hash = bcrypt.generate_password_hash(password).decode("utf-8")
        user_doc = {
            "username": username,
            "email": email.lower(),
            "password": password_hash,
        }
        try:
            result = get_db().users.insert_one(user_doc)
            return result.inserted_id
        except DuplicateKeyError:
            return None

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    try:
        user_doc = User.find_by_id(user_id)
    except PyMongoError:
        return None

    if user_doc:
        return User(user_doc)
    return None


def is_common_password(password, use_database=True):
    """Check if password exists in the common_passwords collection."""
    if not password:
        return False

    normalized = password.strip().lower()
    if normalized in DEFAULT_COMMON_PASSWORD_SET:
        return True

    if not use_database or _recent_db_failure():
        return False

    try:
        result = get_db().common_passwords.find_one(
            {"password": normalized}
        )
        return result is not None
    except PyMongoError:
        _remember_db_failure()
        return False


def load_common_passwords(filepath="common_passwords.txt"):
    """
    One-time loader — run this once to populate the DB.
    Call from Flask shell: from app.models import load_common_passwords; load_common_passwords()
    """
    db = get_db()
    count = db.common_passwords.count_documents({})
    if count > 0:
        print(f"Already loaded {count} common passwords. Skipping.")
        return

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        passwords = [line.strip().lower() for line in f if line.strip()]

    if passwords:
        docs = [{"password": p} for p in passwords]
        db.common_passwords.insert_many(docs)
        db.common_passwords.create_index("password")
        print(f"Loaded {len(docs)} common passwords into MongoDB.")
