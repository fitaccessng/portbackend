import os
import smtplib
from email.message import EmailMessage

from flask import Flask, jsonify, request
from flask_cors import CORS
from pydantic import BaseModel, EmailStr, Field, ValidationError

app = Flask(__name__)

allowed_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")]
CORS(
    app,
    origins=allowed_origins,
    supports_credentials=True,
    methods=["POST"],
    allow_headers=["Content-Type"],
)


class ContactPayload(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    company: str | None = Field(default=None, max_length=120)
    message: str = Field(min_length=10, max_length=1200)


def send_email(payload: ContactPayload) -> None:
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    to_email = os.getenv("CONTACT_TO_EMAIL", smtp_user)
    from_email = os.getenv("CONTACT_FROM_EMAIL", smtp_user)

    if not smtp_host or not smtp_user or not smtp_pass:
        raise RuntimeError("SMTP configuration is missing.")

    msg = EmailMessage()
    msg["Subject"] = f"New portfolio contact from {payload.name}"
    msg["From"] = from_email
    msg["To"] = to_email
    msg.set_content(
        "\n".join(
            [
                f"Name: {payload.name}",
                f"Email: {payload.email}",
                f"Company: {payload.company or 'N/A'}",
                "",
                payload.message,
            ]
        )
    )

    with smtplib.SMTP(smtp_host, smtp_port) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)


@app.post("/api/contact")
def contact():
    try:
        payload = ContactPayload(**(request.get_json(silent=True) or {}))
        send_email(payload)
    except ValidationError as exc:
        return jsonify({"detail": exc.errors()}), 422
    except RuntimeError as exc:
        return jsonify({"detail": str(exc)}), 500
    except Exception:
        return jsonify({"detail": "Email delivery failed."}), 500

    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True)
