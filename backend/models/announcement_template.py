from extensions import db


class AnnouncementTemplate(db.Model):
    __tablename__ = "announcement_templates"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    header = db.Column(db.Text, nullable=False, default="")
    footer = db.Column(db.Text, nullable=False, default="")
