import secrets
from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import (
    LOGIN_LIMITS,
    LOGIN_WINDOW,
    check_limits,
    client_ip,
    current_account,
    record_attempt,
    token_hash,
)
from app import activity, briefs, panel_accounts, profile, sheets
from app.db import get_session
from app.models import Account, Exam, Profile, Topic, TutorCode

router = APIRouter(prefix="/api/tutor")

CODE_LENGTH = timedelta(hours=24)
# Bez znaków, które łatwo pomylić przy przepisywaniu z kartki: 0 i O, 1 i I.
CODE_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class LinkCode(BaseModel):
    code: str


class Nickname(BaseModel):
    nickname: str


class Lesson(BaseModel):
    weekday: int = Field(ge=0, le=6)


def current_tutor(account: Account = Depends(current_account)) -> Account:
    if not account.is_tutor:
        raise HTTPException(status_code=403, detail=["To konto nie ma roli korepetytora."])
    return account


def tutor_student(session: Session, tutor: Account, student_id: int) -> Account:
    student = session.get(Account, student_id)
    if student is None or student.tutor_id != tutor.id:
        raise HTTPException(status_code=404, detail=["Nie ma takiego ucznia."])
    return student


def detach(student: Account):
    student.tutor_id = None
    student.nickname = None
    student.lesson_weekday = None


# Nowy kod zastępuje poprzedni, bo korepetytor ma najwyżej jeden wiersz w tabeli. W bazie leży
# tylko skrót, więc kodu nie da się potem odczytać: zgubiony kod generuje się od nowa.
@router.post("/code")
def new_code(tutor: Account = Depends(current_tutor), session: Session = Depends(get_session)):
    code = "".join(secrets.choice(CODE_LETTERS) for _ in range(6))
    expires_at = datetime.now(UTC) + CODE_LENGTH
    session.merge(TutorCode(tutor_id=tutor.id, code_hash=token_hash(code), expires_at=expires_at))
    session.commit()
    return {"code": code, "expires_at": expires_at.isoformat()}


@router.get("/students")
def students(tutor: Account = Depends(current_tutor), session: Session = Depends(get_session)):
    rows = session.scalars(
        select(Account)
        .where(Account.tutor_id == tutor.id)
        .order_by(Account.nickname.nulls_last(), Account.email)
    )
    return [{"id": row.id, "label": row.label, "nickname": row.nickname} for row in rows]


@router.get("/activity")
def students_activity(
    first: date,
    last: date,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    mine = session.scalars(select(Account).where(Account.tutor_id == tutor.id)).all()
    return activity.activity(session, mine, first, last)


@router.put("/students/{student_id}/nickname", status_code=204)
def rename_student(
    student_id: int,
    body: Nickname,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    tutor_student(session, tutor, student_id).nickname = body.nickname.strip()[:60] or None
    session.commit()


@router.delete("/students/{student_id}", status_code=204)
def remove_student(
    student_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    detach(tutor_student(session, tutor, student_id))
    session.commit()


# Szczegóły ucznia dla jego korepetytora. Każdy adres najpierw sprawdza, że to jego uczeń,
# a potem woła tę samą funkcję, której używa uczeń albo panel.
@router.get("/students/{student_id}")
def student_details(
    student_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    student = tutor_student(session, tutor, student_id)
    settings = session.get(Profile, student.id)
    exams = settings.exams if settings else []
    # Na E8 korepetytor zaznacza tematy z książki, a nie z mapy.
    studied_exams = [exam for exam in exams if exam in profile.STUDIED_EXAMS]
    topics = session.execute(
        select(Exam.code, Topic.code, Topic.name)
        .join(Topic, Topic.exam_id == Exam.id)
        .where(Exam.code.in_(studied_exams))
        .order_by(Topic.id)
    ).all()
    return {
        "id": student.id,
        "label": student.label,
        "nickname": student.nickname,
        "exams": exams,
        "lesson_weekday": student.lesson_weekday,
        "studied_topics": (settings.studied_topics if settings else None) or {},
        "topics": {
            exam: [
                {"code": code, "name": name} for owner, code, name in topics if owner == exam
            ]
            for exam in studied_exams
        },
    }


@router.put("/students/{student_id}/lesson", status_code=204)
def save_lesson(
    student_id: int,
    body: Lesson,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    student = tutor_student(session, tutor, student_id)
    student.lesson_weekday = body.weekday
    session.commit()


@router.put("/students/{student_id}/topics")
def save_student_topics(
    student_id: int,
    body: profile.StudiedTopics,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    student = tutor_student(session, tutor, student_id)
    return profile.save_studied_topics(student.id, body, session)


@router.get("/students/{student_id}/stats/{exam}")
def student_stats(
    student_id: int,
    exam: str,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    return profile.read_stats(exam, tutor_student(session, tutor, student_id), session)


@router.get("/students/{student_id}/sheets/{exam}")
def student_sheets(
    student_id: int,
    exam: sheets.ExamCode,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    return sheets.list_solved_sheets(exam, tutor_student(session, tutor, student_id), session)


# Koszty i treść rozmów z AI widzi tylko korepetytor, który jest też administratorem.
@router.get("/students/{student_id}/data")
def student_data(
    student_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    if not tutor.is_admin:
        raise HTTPException(status_code=403, detail=["To konto nie ma roli administratora."])
    return panel_accounts.account_data(tutor_student(session, tutor, student_id).id, session)


@router.get("/students/{student_id}/briefs")
def student_briefs(
    student_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    return briefs.get_briefs(tutor_student(session, tutor, student_id).id, session)


@router.post("/students/{student_id}/briefs")
def write_student_brief(
    student_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    return briefs.write_brief(tutor_student(session, tutor, student_id).id, session)


@router.delete("/students/{student_id}/briefs/{brief_id}")
def delete_student_brief(
    student_id: int,
    brief_id: int,
    tutor: Account = Depends(current_tutor),
    session: Session = Depends(get_session),
):
    return briefs.delete_brief(tutor_student(session, tutor, student_id).id, brief_id, session)


@router.get("/link")
def my_tutor(account: Account = Depends(current_account), session: Session = Depends(get_session)):
    tutor = session.get(Account, account.tutor_id) if account.tutor_id else None
    return {"tutor": tutor.label if tutor else None}


# Uczeń wpisuje kod od korepetytora. Kod działa raz, a nowy korepetytor zastępuje poprzedniego,
# który od razu traci wgląd w ucznia. Złe kody liczą się do limitu prób jak nieudane logowania.
@router.post("/link")
def link_tutor(
    body: LinkCode,
    request: Request,
    account: Account = Depends(current_account),
    session: Session = Depends(get_session),
):
    ip = client_ip(request)
    check_limits(session, "logowanie", LOGIN_WINDOW, account.email, ip, LOGIN_LIMITS)
    code = session.scalar(
        select(TutorCode).where(TutorCode.code_hash == token_hash(body.code.strip().upper()))
    )
    tutor = session.get(Account, code.tutor_id) if code else None
    if code is None or code.expires_at <= datetime.now(UTC) or not tutor.is_tutor:
        record_attempt(session, "logowanie", account.email, ip)
        raise HTTPException(status_code=400, detail=["Zły albo nieaktualny kod."])
    if tutor.id == account.id:
        raise HTTPException(status_code=400, detail=["To Twój własny kod."])
    detach(account)
    account.tutor_id = tutor.id
    session.delete(code)
    session.commit()
    return {"tutor": tutor.label}


@router.delete("/link", status_code=204)
def unlink_tutor(
    account: Account = Depends(current_account), session: Session = Depends(get_session)
):
    detach(account)
    session.commit()
