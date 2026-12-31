"""Notifications in-app par utilisateur."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select, desc

from ..db import get_session
from ..models import Notification, User
from ..auth import get_current_user


router = APIRouter()


def _require_auth(user: User | None) -> User:
    if not user:
        raise HTTPException(401, "Authentification requise")
    return user


@router.get("")
def list_notifications(
    unread_only: bool = False,
    limit: int = 50,
    session: Session = Depends(get_session),
    user: User | None = Depends(get_current_user),
) -> dict:
    user = _require_auth(user)
    stmt = select(Notification).where(Notification.destinataire == user.username)
    if unread_only:
        stmt = stmt.where(Notification.lue == False)  # noqa: E712
    stmt = stmt.order_by(desc(Notification.at)).limit(limit)
    rows = list(session.exec(stmt).all())
    unread_count = len(list(session.exec(
        select(Notification)
        .where(Notification.destinataire == user.username)
        .where(Notification.lue == False)  # noqa: E712
    ).all()))
    return {"rows": rows, "unread_count": unread_count}


@router.put("/{notif_id}/read")
def mark_read(
    notif_id: int,
    session: Session = Depends(get_session),
    user: User | None = Depends(get_current_user),
) -> Notification:
    user = _require_auth(user)
    n = session.get(Notification, notif_id)
    if not n or n.destinataire != user.username:
        raise HTTPException(404, "Notification introuvable")
    n.lue = True
    session.add(n)
    session.commit()
    session.refresh(n)
    return n


@router.put("/mark-all-read")
def mark_all_read(
    session: Session = Depends(get_session),
    user: User | None = Depends(get_current_user),
) -> dict:
    user = _require_auth(user)
    stmt = select(Notification).where(Notification.destinataire == user.username).where(
        Notification.lue == False  # noqa: E712
    )
    count = 0
    for n in session.exec(stmt).all():
        n.lue = True
        session.add(n)
        count += 1
    session.commit()
    return {"ok": True, "marked": count}


# La route POST /api/notifications (notification libre vers n'importe quel destinataire, avec url_action
# arbitraire) a été retirée le 2026-12-31 : elle n'était appelée par aucun écran et permettait à tout compte
# d'envoyer à un administrateur un lien piégé (audit de sécurité C1). Les notifications sont créées par le
# serveur (notifier.py) à partir d'événements métier.
