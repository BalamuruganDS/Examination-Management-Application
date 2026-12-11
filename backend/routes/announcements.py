from datetime import timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import and_, or_

from extensions import db
from models import Announcement, AnnouncementTemplate, Role, User
from routes.decorators import role_required


announcements_bp = Blueprint("announcements", __name__, url_prefix="/api/announcements")
GROUP_AUDIENCES = ("public", "students", "examiners")


def serialize_announcement(announcement, include_recipient=False):
    data = {
        "id": announcement.id,
        "subject": announcement.subject,
        "body": announcement.body,
        "audience": announcement.audience,
        "created_at": announcement.created_at.replace(tzinfo=timezone.utc).isoformat()
    }
    if include_recipient and announcement.recipient:
        recipient = announcement.recipient
        data["recipient"] = {"name": recipient.name, "email": recipient.email}
    return data


@announcements_bp.get("")
@role_required("Admin", "Student", "Examiner")
def list_announcements():
    user = db.session.get(User, int(get_jwt_identity()))
    is_admin = user.role.name == "Admin"
    query = Announcement.query
    if not is_admin:
        group = "students" if user.role.name == "Student" else "examiners"
        query = query.filter(or_(
            and_(
                Announcement.audience.in_(("public", group)),
                Announcement.recipient_id.is_(None)
            ),
            and_(Announcement.audience == "direct", Announcement.recipient_id == user.id)
        ))
    messages = query.order_by(Announcement.id.desc()).all()
    return jsonify(announcements=[
        serialize_announcement(message, include_recipient=is_admin) for message in messages
    ])


@announcements_bp.get("/recipients")
@role_required("Admin")
def list_recipients():
    users = (User.query.join(Role)
             .filter(Role.name.in_(("Student", "Examiner")), User.is_active.is_(True))
             .order_by(User.name, User.id).all())
    return jsonify(recipients=[
        {"id": user.id, "name": user.name, "email": user.email, "role": user.role.name}
        for user in users
    ])


def serialize_template(template):
    return {
        "id": template.id,
        "name": template.name,
        "header": template.header,
        "footer": template.footer
    }


@announcements_bp.get("/templates")
@role_required("Admin")
def list_templates():
    templates = AnnouncementTemplate.query.order_by(
        AnnouncementTemplate.name, AnnouncementTemplate.id
    ).all()
    return jsonify(templates=[serialize_template(template) for template in templates])


@announcements_bp.post("/templates")
@role_required("Admin")
def create_template():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="A template is required."), 400

    name = data.get("name")
    header = data.get("header", "")
    footer = data.get("footer", "")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
        return jsonify(message="Enter a template name of up to 100 characters."), 400
    if not all(isinstance(part, str) and len(part.strip()) <= 1000 for part in (header, footer)):
        return jsonify(message="The header and footer can each be up to 1000 characters."), 400
    if not (header.strip() or footer.strip()):
        return jsonify(message="Add a header, a footer, or both."), 400

    template = AnnouncementTemplate(name=name.strip(), header=header.strip(), footer=footer.strip())
    db.session.add(template)
    db.session.commit()
    return jsonify(template=serialize_template(template)), 201


@announcements_bp.post("")
@role_required("Admin")
def create_announcement():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(message="An announcement is required."), 400

    subject, body = data.get("subject"), data.get("body")
    if not isinstance(subject, str) or not 1 <= len(subject.strip()) <= 120:
        return jsonify(message="Enter a subject of up to 120 characters."), 400
    if not isinstance(body, str) or not 1 <= len(body.strip()) <= 5000:
        return jsonify(message="Enter a message of up to 5000 characters."), 400

    audience, recipient_id = data.get("audience"), data.get("recipient_id")
    recipient = None
    if audience == "direct":
        if type(recipient_id) is not int or not 1 <= recipient_id <= 2**63 - 1:
            return jsonify(message="Select a recipient."), 400
        recipient = (User.query.join(Role)
                     .filter(User.id == recipient_id, User.is_active.is_(True),
                             Role.name.in_(("Student", "Examiner"))).first())
        if recipient is None:
            return jsonify(message="The selected recipient is unavailable."), 404
    elif audience not in GROUP_AUDIENCES or recipient_id is not None:
        return jsonify(message="Select a valid audience."), 400

    announcement = Announcement(
        subject=subject.strip(), body=body.strip(), audience=audience, recipient=recipient
    )
    db.session.add(announcement)
    db.session.commit()
    return jsonify(announcement=serialize_announcement(announcement, include_recipient=True)), 201
