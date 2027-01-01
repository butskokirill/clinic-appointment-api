from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, model_validator


class DoctorCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    specialty: str = Field(min_length=1, max_length=120)


class DoctorPublic(BaseModel):
    id: int
    full_name: str
    specialty: str

    model_config = ConfigDict(from_attributes=True)


class SlotCreate(BaseModel):
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def validate_interval(self):
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("Datetime values must include a timezone")
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be later than starts_at")
        if self.starts_at <= datetime.now(timezone.utc):
            raise ValueError("starts_at must be in the future")
        return self


class SlotPublic(BaseModel):
    id: int
    doctor_id: int
    starts_at: datetime
    ends_at: datetime
    booked_by_user_id: int | None

    model_config = ConfigDict(from_attributes=True)
