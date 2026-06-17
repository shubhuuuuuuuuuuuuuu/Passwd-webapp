from datetime import datetime
from flask import request
from app.extensions import get_db


def log_event(event, username=None, status="success", details=None):
    try:
        get_db().logs.insert_one(
            {
                "timestamp": datetime.now(),
                "event": event,
                "username": username,
                "ip": request.remote_addr,
                "status": status,
                "details": details or {},
            }
        )
    except Exception as e:
        print(f"LOGGING ERROR: {e}")