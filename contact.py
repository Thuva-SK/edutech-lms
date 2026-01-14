"""
Contact Routes
Handles contact form submissions and inquiries
"""

from flask import Blueprint, request, jsonify
from models import db
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime

# Create a blueprint for contact routes
contact_bp = Blueprint("contact", __name__)


# Contact Message Model
class ContactMessage(db.Model):
    """
    Store contact form submissions
    """

    __tablename__ = "contact_messages"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), nullable=False)
    phone = Column(String(20), nullable=True)
    subject = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(20), default="new")  # new, read, replied
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        """Convert to dictionary for JSON response"""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "subject": self.subject,
            "message": self.message,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


@contact_bp.route("/api/contact", methods=["POST"])
def submit_contact():
    """
    Handle contact form submission
    """
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ["name", "email", "subject", "message"]
        for field in required_fields:
            if not data.get(field):
                return (
                    jsonify(
                        {"success": False, "error": f"{field.capitalize()} is required"}
                    ),
                    400,
                )

        # Create new contact message
        contact_message = ContactMessage(
            name=data["name"],
            email=data["email"],
            phone=data.get("phone", ""),
            subject=data["subject"],
            message=data["message"],
        )

        # Save to database
        db.session.add(contact_message)
        db.session.commit()

        # TODO: Send email notification to admin
        # You can add email sending functionality here later

        return (
            jsonify(
                {
                    "success": True,
                    "message": "Thank you for contacting us! We will get back to you soon.",
                    "contact_id": contact_message.id,
                }
            ),
            201,
        )

    except Exception:
        db.session.rollback()
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Failed to submit contact form. Please try again.",
                }
            ),
            500,
        )


@contact_bp.route("/api/contact/messages", methods=["GET"])
def get_contact_messages():
    """
    Get all contact messages (admin only)
    This should be protected with admin authentication
    """
    try:
        # TODO: Add admin authentication check here

        messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()

        return (
            jsonify({"success": True, "messages": [msg.to_dict() for msg in messages]}),
            200,
        )

    except Exception:
        return (
            jsonify({"success": False, "error": "Failed to fetch contact messages"}),
            500,
        )


@contact_bp.route("/api/contact/messages/<int:message_id>", methods=["GET"])
def get_contact_message(message_id):
    """
    Get a specific contact message (admin only)
    """
    try:
        # TODO: Add admin authentication check here

        message = ContactMessage.query.get(message_id)

        if not message:
            return jsonify({"success": False, "error": "Message not found"}), 404

        # Mark as read
        if message.status == "new":
            message.status = "read"
            db.session.commit()

        return jsonify({"success": True, "message": message.to_dict()}), 200

    except Exception:
        return jsonify({"success": False, "error": "Failed to fetch message"}), 500


@contact_bp.route("/api/contact/messages/<int:message_id>/status", methods=["PUT"])
def update_message_status(message_id):
    """
    Update contact message status (admin only)
    """
    try:
        # TODO: Add admin authentication check here

        data = request.get_json()
        new_status = data.get("status")

        if new_status not in ["new", "read", "replied"]:
            return jsonify({"success": False, "error": "Invalid status"}), 400

        message = ContactMessage.query.get(message_id)

        if not message:
            return jsonify({"success": False, "error": "Message not found"}), 404

        message.status = new_status
        db.session.commit()

        return jsonify({"success": True, "message": "Status updated successfully"}), 200

    except Exception:
        db.session.rollback()
        return jsonify({"success": False, "error": "Failed to update status"}), 500
