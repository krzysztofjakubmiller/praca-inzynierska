from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.access import require_admin
from app.accounts import normalized
from app.db import get_session
from app.models import Account

router = APIRouter(prefix="/api/panel/roles", dependencies=[Depends(require_admin)])


class Roles(BaseModel):
    email: str
    is_admin: bool
    is_tutor: bool


@router.get("")
def accounts_with_roles(session: Session = Depends(get_session)):
    accounts = session.scalars(
        select(Account).where(or_(Account.is_admin, Account.is_tutor)).order_by(Account.email)
    )
    return [
        {
            "email": account.email,
            "label": account.label,
            "is_admin": account.is_admin,
            "is_tutor": account.is_tutor,
        }
        for account in accounts
    ]


@router.put("", status_code=204)
def save_roles(roles: Roles, session: Session = Depends(get_session)):
    account = session.scalar(select(Account).where(Account.email == normalized(roles.email)))
    if account is None:
        raise HTTPException(status_code=404, detail=["Nie ma konta z tym adresem."])
    account.is_admin = roles.is_admin
    account.is_tutor = roles.is_tutor
    session.commit()
