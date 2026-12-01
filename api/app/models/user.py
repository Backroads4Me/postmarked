import uuid
from datetime import datetime

from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID
from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy import Enum as SqlaEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.models.base import Base
from app.models.enums import ApprovalState, NotificationFrequency, UserRole
from app.models.oauth_account import OAuthAccount


# fastapi-users declares the inherited columns (id, email, is_active, ...) as
# plain Python types under TYPE_CHECKING, which is what makes User satisfy its
# UserProtocol. Instance attribute reads are therefore typed correctly, but at
# class level mypy sees bool/UUID rather than the InstrumentedAttribute
# SQLAlchemy installs, so SQL expressions such as User.is_active.is_(True) need
# a per-site `# type: ignore`. Annotating them as Mapped[...] here instead
# breaks UserProtocol conformance.
class User(SQLAlchemyBaseUserTableUUID, Base):
    display_name: Mapped[str | None] = mapped_column(String, nullable=True)
    avatar_path: Mapped[str | None] = mapped_column(String, nullable=True)
    role: Mapped[UserRole] = mapped_column(SqlaEnum(UserRole, name="userrole"), default=UserRole.USER)
    approval_state: Mapped[ApprovalState] = mapped_column(SqlaEnum(ApprovalState, name="approvalstate"), default=ApprovalState.PENDING)

    # We can override standard fields if needed, but the base provides email, hashed_password, is_active, etc.
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # selectin (not joined): a joined collection forces .unique() on every User query.
    oauth_accounts: Mapped[list["OAuthAccount"]] = relationship(
        "OAuthAccount", lazy="selectin", cascade="all, delete-orphan"
    )
    notification_preference: Mapped["NotificationPreference"] = relationship("NotificationPreference", back_populates="user", uselist=False)


class NotificationPreference(Base):
    __tablename__ = "notification_preference"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), unique=True)
    frequency: Mapped[NotificationFrequency] = mapped_column(SqlaEnum(NotificationFrequency, name="notificationfrequency"), default=NotificationFrequency.ALL_UPDATES)
    email_opted_in: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    unsubscribed_token: Mapped[str] = mapped_column(String, nullable=False, unique=True, default=lambda: uuid.uuid4().hex)

    user: Mapped["User"] = relationship("User", back_populates="notification_preference")
