import secrets
import string
import zxcvbn


STRENGTH_LABELS = {
    0: ("Very Weak", "danger"),
    1: ("Weak", "warning"),
    2: ("Fair", "info"),
    3: ("Strong", "primary"),
    4: ("Very Strong", "success"),
}


def check_strength(password):
    """
    Returns a dict with score, label, color, feedback, and crack time.
    Uses zxcvbn for realistic scoring.
    """
    if not password:
        return {
            "score": 0,
            "label": "No password",
            "color": "danger",
            "suggestions": [],
            "crack_time": "instantly",
        }

    result = zxcvbn.zxcvbn(password)
    score = result["score"]
    label, color = STRENGTH_LABELS[score]

    suggestions = result["feedback"]["suggestions"]
    warning = result["feedback"].get("warning", "")
    if warning:
        suggestions = [warning] + suggestions

    crack_time = result["crack_times_display"][
        "offline_slow_hashing_1e4_per_second"
    ]

    return {
        "score": score,
        "label": label,
        "color": color,
        "suggestions": suggestions,
        "crack_time": crack_time,
        "percent": (score + 1) * 20,  # 20/40/60/80/100 for meter width
    }


def generate_password(length=16, use_upper=True, use_digits=True, use_symbols=True):
    """
    Generates a cryptographically secure random password.
    Always includes at least one character from each chosen set.
    """
    length = max(8, min(length, 64))  # clamp between 8 and 64

    charset = list(string.ascii_lowercase)
    guaranteed = [secrets.choice(string.ascii_lowercase)]

    if use_upper:
        charset += list(string.ascii_uppercase)
        guaranteed.append(secrets.choice(string.ascii_uppercase))

    if use_digits:
        charset += list(string.digits)
        guaranteed.append(secrets.choice(string.digits))

    if use_symbols:
        symbols = "!@#$%^&*()-_=+[]{}|;:,.<>?"
        charset += list(symbols)
        guaranteed.append(secrets.choice(symbols))

    remaining_length = length - len(guaranteed)
    rest = [secrets.choice(charset) for _ in range(remaining_length)]

    password_list = guaranteed + rest
    secrets.SystemRandom().shuffle(password_list)

    return "".join(password_list)