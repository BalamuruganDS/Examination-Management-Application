from datetime import datetime, timezone

from extensions import db


class Announcement(db.Model):
    __tablename__ = "announcements"

    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(120), nullable=False)
    body = db.Column(db.Text, nullable=False)
    audience = db.Column(db.String(20), nullable=False, index=True)
    recipient_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    created_at = db.Column(
        db.DateTime, nullable=False,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )

    recipient = db.relationship(
        "User", backref=db.backref("direct_announcements", cascade="all, delete-orphan")
    )
