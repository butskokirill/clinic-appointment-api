from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_admin
from app.db import get_session
from app.models.appointment import AppointmentSlot
from app.models.doctor import Doctor
from app.models.user import User
from app.schemas.scheduling import DoctorCreate, DoctorPublic, SlotCreate, SlotPublic

router = APIRouter(prefix="/doctors", tags=["doctors"])


@router.post(
    "",
    response_model=DoctorPublic,
    status_code=status.HTTP_201_CREATED,
)
async def create_doctor(
    data: DoctorCreate,
    session: AsyncSession = Depends(get_session),
    _: User = Depends(get_current_admin),
) -> Doctor:
    doctor = Doctor(
        full_name=data.full_name,
        specialty=data.specialty,
    )
    session.add(doctor)
    await session.commit()
    await session.refresh(doctor)
    return doctor


@router.get("", response_model=list[DoctorPublic])
async def list_doctors(
    specialty: str | None = Query(default=None, min_length=1),
    session: AsyncSession = Depends(get_session),
) -> list[Doctor]:
    query = select(Doctor).order_by(Doctor.full_name)

    if specialty is not None:
        query = query.where(Doctor.specialty.ilike(f"%{specialty}%"))

    result = await session.scalars(query)
    return list(result.all())


@router.post(
    "/{doctor_id}/slots",
    response_model=SlotPublic,
    status_code=status.HTTP_201_CREATED,
)
async def create_slot(
    doctor_id: int,
    data: SlotCreate,
    session: AsyncSession = Depends(get_session),
    _: User = Depends(get_current_admin),
) -> AppointmentSlot:
    doctor = await session.scalar(
        select(Doctor).where(Doctor.id == doctor_id).with_for_update()
    )
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found")

    overlap = await session.scalar(
        select(AppointmentSlot.id).where(
            AppointmentSlot.doctor_id == doctor_id,
            AppointmentSlot.starts_at < data.ends_at,
            AppointmentSlot.ends_at > data.starts_at,
        )
    )
    if overlap is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This slot overlaps an existing slot",
        )

    slot = AppointmentSlot(
        doctor_id=doctor_id,
        starts_at=data.starts_at,
        ends_at=data.ends_at,
    )
    session.add(slot)
    await session.commit()
    await session.refresh(slot)
    return slot


@router.get("/{doctor_id}/slots", response_model=list[SlotPublic])
async def list_doctor_slots(
    doctor_id: int,
    starts_from: datetime | None = None,
    starts_before: datetime | None = None,
    available_only: bool = False,
    session: AsyncSession = Depends(get_session),
) -> list[AppointmentSlot]:
    doctor = await session.get(Doctor, doctor_id)
    if doctor is None:
        raise HTTPException(status_code=404, detail="Doctor not found")

    if (
        starts_from is not None
        and starts_before is not None
        and starts_from >= starts_before
    ):
        raise HTTPException(
            status_code=422,
            detail="starts_from must be earlier than starts_before",
        )

    query = select(AppointmentSlot).where(AppointmentSlot.doctor_id == doctor_id)

    if starts_from is not None:
        query = query.where(AppointmentSlot.starts_at >= starts_from)
    if starts_before is not None:
        query = query.where(AppointmentSlot.starts_at < starts_before)
    if available_only:
        query = query.where(AppointmentSlot.booked_by_user_id.is_(None))

    result = await session.scalars(query.order_by(AppointmentSlot.starts_at))
    return list(result.all())
