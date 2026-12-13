import uuid
from datetime import datetime

from sqlalchemy import func

from .config import tenant_dir
from .database import (
    AnswerFeedback, AppointmentRequestRecord, Business, BusinessDocument,
    Conversation, DigitalEmployee, Handoff, SessionLocal, utc_now,
)


def _ensure_business(db, business_id: str) -> None:
    # This validates the demo tenant identifier as well as creating its local vector-store directory.
    tenant_dir(business_id)
    if db.get(Business, business_id) is None:
        db.add(Business(id=business_id, name="Sanjeevani Community Clinic" if business_id == "sanjeevani-demo" else business_id))


def _ensure_employee(db, business_id: str, employee_id: str) -> None:
    key = (business_id, employee_id)
    if db.get(DigitalEmployee, key) is None:
        labels = {
            "receptionist": ("Receptionist", "Business information and customer enquiries"),
            "appointment-helper": ("Appointment helper", "Collect appointment requests for staff review"),
        }
        name, role = labels.get(employee_id, (employee_id.replace("-", " ").title(), "Digital employee"))
        db.add(DigitalEmployee(
            business_id=business_id, id=employee_id, name=name, role=role,
            languages=["English", "Kannada"], active=True,
        ))


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _handoff_dict(row: Handoff) -> dict:
    return {
        "id": row.id, "employee_id": row.employee_id,
        "customer_message": row.customer_message, "assistant_reply": row.assistant_reply,
        "status": row.status, "staff_note": row.staff_note,
        "created_at": _iso(row.created_at), "updated_at": _iso(row.updated_at),
    }


def _appointment_dict(row: AppointmentRequestRecord) -> dict:
    return {
        "id": row.id, "customer_name": row.customer_name, "contact": row.contact,
        "preferred_time": row.preferred_time, "service": row.service,
        "status": row.status, "staff_note": row.staff_note,
        "created_at": _iso(row.created_at), "updated_at": _iso(row.updated_at),
    }


def upsert_document(tenant_id: str, document_id: str, filename: str, text: str, chunks_indexed: int) -> dict:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        row = db.get(BusinessDocument, (tenant_id, document_id))
        if row is None:
            row = BusinessDocument(business_id=tenant_id, id=document_id)
            db.add(row)
        row.filename = filename
        row.extracted_text = text
        row.characters_extracted = len(text)
        row.chunks_indexed = chunks_indexed
        db.commit()
        return {
            "id": row.id, "filename": row.filename,
            "characters_extracted": row.characters_extracted,
            "chunks_indexed": row.chunks_indexed,
        }


def get_document(tenant_id: str, document_id: str) -> dict | None:
    with SessionLocal() as db:
        row = db.get(BusinessDocument, (tenant_id, document_id))
        if row is None:
            return None
        return {"id": row.id, "filename": row.filename, "extracted_text": row.extracted_text}


def list_documents(tenant_id: str) -> list[dict]:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        db.commit()
        rows = db.query(BusinessDocument).filter_by(business_id=tenant_id).order_by(BusinessDocument.created_at.desc()).all()
        return [{
            "id": row.id, "filename": row.filename,
            "characters_extracted": row.characters_extracted,
            "chunks_indexed": row.chunks_indexed,
        } for row in rows]


def add_handoff(tenant_id: str, employee_id: str, message: str, answer: str) -> dict:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        _ensure_employee(db, tenant_id, employee_id)
        item = Handoff(
            id=uuid.uuid4().hex[:12], business_id=tenant_id, employee_id=employee_id,
            customer_message=message, assistant_reply=answer, status="open", staff_note="",
        )
        db.add(item)
        db.commit()
        return _handoff_dict(item)


def list_handoffs(tenant_id: str) -> list[dict]:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        db.commit()
        rows = db.query(Handoff).filter_by(business_id=tenant_id).order_by(Handoff.created_at.desc()).all()
        return [_handoff_dict(row) for row in rows]


def update_handoff(tenant_id: str, item_id: str, status: str, staff_note: str) -> dict | None:
    with SessionLocal() as db:
        row = db.query(Handoff).filter_by(id=item_id, business_id=tenant_id).one_or_none()
        if not row:
            return None
        row.status, row.staff_note, row.updated_at = status, staff_note, utc_now()
        db.commit()
        return _handoff_dict(row)


def add_appointment(tenant_id: str, payload: dict) -> dict:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        item = AppointmentRequestRecord(
            id=uuid.uuid4().hex[:12], business_id=tenant_id,
            status="pending_review", staff_note="", **payload,
        )
        db.add(item)
        db.commit()
        return _appointment_dict(item)


def list_appointments(tenant_id: str) -> list[dict]:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        db.commit()
        rows = db.query(AppointmentRequestRecord).filter_by(business_id=tenant_id).order_by(AppointmentRequestRecord.created_at.desc()).all()
        return [_appointment_dict(row) for row in rows]


def update_appointment(tenant_id: str, item_id: str, status: str, staff_note: str) -> dict | None:
    with SessionLocal() as db:
        row = db.query(AppointmentRequestRecord).filter_by(id=item_id, business_id=tenant_id).one_or_none()
        if not row:
            return None
        row.status, row.staff_note, row.updated_at = status, staff_note, utc_now()
        db.commit()
        return _appointment_dict(row)


def add_feedback(tenant_id: str, payload: dict) -> dict:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        _ensure_employee(db, tenant_id, payload["employee_id"])
        conversation_id = payload.get("conversation_id")
        if conversation_id and db.query(Conversation).filter_by(
            id=conversation_id, business_id=tenant_id
        ).one_or_none() is None:
            raise ValueError("Conversation not found for this business.")
        item = AnswerFeedback(id=uuid.uuid4().hex[:12], business_id=tenant_id, **payload)
        db.add(item)
        db.commit()
        return {
            "id": item.id, "rating": item.rating,
            "conversation_id": item.conversation_id, "created_at": _iso(item.created_at),
        }


def add_conversation(tenant_id: str, payload: dict) -> dict:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        _ensure_employee(db, tenant_id, payload["employee_id"])
        item = Conversation(id=uuid.uuid4().hex[:12], business_id=tenant_id, **payload)
        db.add(item)
        db.commit()
        return {"id": item.id, "created_at": _iso(item.created_at)}


def metrics(tenant_id: str) -> dict:
    with SessionLocal() as db:
        _ensure_business(db, tenant_id)
        db.commit()
        conversations = db.query(func.count(Conversation.id)).filter_by(business_id=tenant_id).scalar() or 0
        open_handoffs = db.query(func.count(Handoff.id)).filter_by(business_id=tenant_id, status="open").scalar() or 0
        pending_appointments = db.query(func.count(AppointmentRequestRecord.id)).filter_by(business_id=tenant_id, status="pending_review").scalar() or 0
        feedback_count = db.query(func.count(AnswerFeedback.id)).filter_by(business_id=tenant_id).scalar() or 0
        helpful_count = db.query(func.count(AnswerFeedback.id)).filter_by(business_id=tenant_id, rating="helpful").scalar() or 0
        return {
            "conversations": conversations,
            "handoffs_open": open_handoffs,
            "appointments_pending": pending_appointments,
            "feedback_count": feedback_count,
            "helpful_rate": round(helpful_count / feedback_count, 2) if feedback_count else None,
        }
