"""Conversation APIs with ownership enforced in every database query."""

from __future__ import annotations

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import desc, select

from campusdesk.extensions import db
from campusdesk.models import Conversation, ImageAttachment, Message
from campusdesk.services.private_storage import remove_private_file


conversations_bp = Blueprint("conversations", __name__, url_prefix="/api/conversations")


@conversations_bp.after_request
def disable_private_response_caching(response):
    response.headers["Cache-Control"] = "private, no-store"
    return response


def _serialize_message(message: Message) -> dict:
    return {
        "id": message.id,
        "role": message.role,
        "content": message.content,
        "created_at": message.created_at.isoformat(),
    }


def _serialize_conversation(conversation: Conversation, include_messages=False) -> dict:
    data = {
        "id": conversation.id,
        "title": conversation.title,
        "created_at": conversation.created_at.isoformat(),
        "updated_at": conversation.updated_at.isoformat(),
    }
    if include_messages:
        data["messages"] = [_serialize_message(message) for message in conversation.messages]
    return data


@conversations_bp.get("")
@login_required
def list_conversations():
    items = db.session.scalars(
        select(Conversation)
        .where(Conversation.owner_id == current_user.get_id())
        .order_by(desc(Conversation.updated_at))
        .limit(100)
    ).all()
    return jsonify(conversations=[_serialize_conversation(item) for item in items])


@conversations_bp.post("")
@login_required
def create_conversation():
    payload = request.get_json(silent=True)
    title = payload.get("title", "New conversation") if isinstance(payload, dict) else "New conversation"
    if not isinstance(title, str) or len(title.strip()) > 160:
        return jsonify(error={"code": "invalid_title", "message": "Conversation titles must be 160 characters or fewer."}), 400
    conversation = Conversation(owner_id=current_user.get_id(), title=title.strip() or "New conversation")
    db.session.add(conversation)
    db.session.commit()
    return jsonify(conversation=_serialize_conversation(conversation)), 201


@conversations_bp.get("/<conversation_id>")
@login_required
def get_conversation(conversation_id: str):
    conversation = db.session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.owner_id == current_user.get_id(),
        )
    )
    if conversation is None:
        return jsonify(error={"code": "not_found", "message": "Conversation not found."}), 404
    return jsonify(conversation=_serialize_conversation(conversation, include_messages=True))


@conversations_bp.delete("/<conversation_id>")
@login_required
def delete_conversation(conversation_id: str):
    conversation = db.session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.owner_id == current_user.get_id(),
        )
    )
    if conversation is None:
        return jsonify(error={"code": "not_found", "message": "Conversation not found."}), 404
    image_names = db.session.scalars(select(ImageAttachment.storage_name).where(
        ImageAttachment.owner_id == current_user.get_id(),
        ImageAttachment.conversation_id == conversation.id,
    )).all()
    db.session.delete(conversation)
    db.session.commit()
    for storage_name in image_names:
        remove_private_file("images", storage_name)
    return jsonify(success=True)
