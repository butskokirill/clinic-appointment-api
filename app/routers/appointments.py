from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.db import get_session
from app.models.appointment import AppointmentSlot
from app.models.user import User
from app.schemas.scheduling import SlotPublic

router = APIRouter(tags=["appointments"])


@router.post(
    "/slots/{slot_id}/book",
    response_model=SlotPublic,
)
async def book_slot(
    slot_id: int,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> AppointmentSlot:
    slot = await session.scalar(
        select(AppointmentSlot).where(AppointmentSlot.id == slot_id).with_for_update()
    )

    if slot is None:
        raise HTTPException(status_code=404, detail="Slot not found")
    if slot.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot book a slot that has already started",
        )
    if slot.booked_by_user_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Slot is already booked",
        )

    slot.booked_by_user_id = current_user.id
    await session.commit()
    await session.refresh(slot)
    return slot


@router.get("/appointments/my", response_model=list[SlotPublic])
async def my_appointments(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> list[AppointmentSlot]:
    result = await session.scalars(
        select(AppointmentSlot)
        .where(AppointmentSlot.booked_by_user_id == current_user.id)
        .order_by(AppointmentSlot.starts_at)
    )
    return list(result.all())


@router.post("/slots/{slot_id}/cancel", response_model=SlotPublic)
async def cancel_booking(
    slot_id: int,
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
) -> AppointmentSlot:
    slot = await session.scalar(
        select(AppointmentSlot).where(AppointmentSlot.id == slot_id).with_for_update()
    )

    if slot is None:
        raise HTTPException(status_code=404, detail="Slot not found")
    if slot.booked_by_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Your booking was not found",
        )
    if slot.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel a booking that has already started",
        )

    slot.booked_by_user_id = None
    await session.commit()
    await session.refresh(slot)
    return slot
