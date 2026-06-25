from app import db
from datetime import datetime


class URL(db.Model):
    __tablename__ = "urls"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    short_code = db.Column(db.String(10), unique=True, nullable=True, index=True)
    long_url = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    click_count = db.Column(db.Integer, default=0)
    created_by = db.Column(db.String(100), nullable=True)

    def __repr__(self):
        return f"<URL {self.short_code} -> {self.long_url[:50]}>"
