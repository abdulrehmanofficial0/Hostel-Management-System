from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.constants import (
    HousekeepingTaskStatus,
    InspectionStatus,
    RoleName,
    RoomOperationalStatus,
)
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.housekeeping import HousekeepingTask, RoomInspection
from app.models.room import Room
from app.models.user import User
from app.schemas.housekeeping import (
    HousekeepingTaskCreate,
    HousekeepingTaskStatusUpdate,
    RoomInspectionCreate,
)
from app.services.audit_service import record_audit_log
from app.services.hotel_service import get_or_create_default_hotel
from app.services.notification_service import create_notification, notify_roles
from app.utils.date_time import utc_now_naive


def list_housekeeping_tasks(
    db: Session,
    *,
    assigned_to: Optional[int] = None,
    status_filter: Optional[str] = None,
) -> list[HousekeepingTask]:
    stmt = select(HousekeepingTask)
    if assigned_to is not None:
        stmt = stmt.where(
            or_(
                HousekeepingTask.assigned_to == assigned_to,
                HousekeepingTask.assigned_to.is_(None),
            )
        )
    if status_filter:
        stmt = stmt.where(HousekeepingTask.task_status == status_filter)
    return list(db.scalars(stmt.order_by(HousekeepingTask.id.desc())).all())


def create_housekeeping_task(
    db: Session,
    payload: HousekeepingTaskCreate,
    actor: User,
) -> HousekeepingTask:
    room = db.scalar(select(Room).where(Room.id == payload.room_id))
    if not room:
        raise NotFoundError("Room not found")

    task = HousekeepingTask(
        room_id=payload.room_id,
        booking_id=payload.booking_id,
        assigned_to=payload.assigned_to,
        task_type=payload.task_type.value,
        priority=payload.priority.value,
        task_status=HousekeepingTaskStatus.PENDING.value,
        due_at=payload.due_at,
        notes=payload.notes,
    )
    db.add(task)
    db.flush()

    if payload.assigned_to:
        create_notification(
            db,
            user_id=payload.assigned_to,
            title="Housekeeping Task Assigned",
            message=f"Room {room.room_number} ({payload.task_type.value}) assigned to you.",
            metadata={"task_id": task.id, "room_id": room.id},
        )

    record_audit_log(
        db,
        user_id=actor.id,
        action="housekeeping.task_created",
        entity_type="housekeeping_task",
        entity_id=task.id,
        after_data={"room_id": room.id, "assigned_to": payload.assigned_to},
    )
    db.commit()
    db.refresh(task)
    return task


def assign_housekeeping_task(
    db: Session,
    task_id: int,
    assigned_to: int,
    actor: User,
) -> HousekeepingTask:
    task = db.scalar(select(HousekeepingTask).where(HousekeepingTask.id == task_id))
    if not task:
        raise NotFoundError("Housekeeping task not found")
    task.assigned_to = assigned_to
    create_notification(
        db,
        user_id=assigned_to,
        title="Housekeeping Task Assigned",
        message=f"Cleaning task #{task.id} has been assigned to you.",
        metadata={"task_id": task.id, "room_id": task.room_id},
    )
    record_audit_log(
        db,
        user_id=actor.id,
        action="housekeeping.task_assigned",
        entity_type="housekeeping_task",
        entity_id=task.id,
        after_data={"assigned_to": assigned_to},
    )
    db.commit()
    db.refresh(task)
    return task


def update_housekeeping_task_status(
    db: Session,
    task_id: int,
    payload: HousekeepingTaskStatusUpdate,
    actor: User,
) -> HousekeepingTask:
    task = db.scalar(select(HousekeepingTask).where(HousekeepingTask.id == task_id))
    if not task:
        raise NotFoundError("Housekeeping task not found")

    elevated = (
        RoleName.SUPER_ADMIN.value in actor.role_names
        or "housekeeping.assign" in actor.permission_codes
    )
    if not elevated and task.assigned_to is not None and task.assigned_to != actor.id:
        raise ForbiddenError("You can only update housekeeping tasks assigned to you")

    room = db.scalar(select(Room).where(Room.id == task.room_id))
    now = utc_now_naive()
    new_status = payload.task_status.value
    task.task_status = new_status
    if payload.notes is not None:
        task.notes = payload.notes

    if new_status == HousekeepingTaskStatus.IN_PROGRESS.value:
        if task.started_at is None:
            task.started_at = now
        if room and room.operational_status in {
            RoomOperationalStatus.DIRTY.value,
            RoomOperationalStatus.AVAILABLE.value,
        }:
            room.operational_status = RoomOperationalStatus.CLEANING.value
    elif new_status == HousekeepingTaskStatus.COMPLETED.value:
        task.completed_at = now
        if room:
            hotel = get_or_create_default_hotel(db, room.hotel_id)
            require_inspection = bool(
                (hotel.settings or {}).get("require_cleaning_inspection", True)
            )
            # Policy check: if inspection is required, room stays 'cleaning' until inspected!
            if not require_inspection and room.operational_status not in {
                RoomOperationalStatus.MAINTENANCE.value,
                RoomOperationalStatus.OUT_OF_SERVICE.value,
            }:
                room.operational_status = RoomOperationalStatus.AVAILABLE.value

    record_audit_log(
        db,
        user_id=actor.id,
        action="housekeeping.task_updated",
        entity_type="housekeeping_task",
        entity_id=task.id,
        after_data={"task_status": new_status},
    )
    if room:
        notify_roles(
            db,
            [RoleName.SUPER_ADMIN.value, RoleName.RECEPTIONIST.value],
            title=f"Housekeeping Update — Room {room.room_number}",
            message=f"Room {room.room_number} status is now '{room.operational_status}' (task: {new_status}) by {actor.full_name}.",
            metadata={"room_id": room.id, "task_id": task.id, "operational_status": room.operational_status},
            exclude_user_id=actor.id,
        )
    db.commit()
    db.refresh(task)
    return task


def submit_room_inspection(
    db: Session,
    room_id: int,
    payload: RoomInspectionCreate,
    actor: User,
) -> RoomInspection:
    room = db.scalar(select(Room).where(Room.id == room_id))
    if not room:
        raise NotFoundError("Room not found")

    if room.operational_status in {
        RoomOperationalStatus.MAINTENANCE.value,
        RoomOperationalStatus.OUT_OF_SERVICE.value,
    }:
        raise ConflictError(
            f"Room {room.room_number} is under {room.operational_status} and cannot pass cleaning release"
        )

    inspection = RoomInspection(
        room_id=room.id,
        task_id=payload.task_id,
        inspected_by=actor.id,
        inspection_status=payload.inspection_status.value,
        checklist=payload.checklist,
        notes=payload.notes,
        inspected_at=utc_now_naive(),
    )
    db.add(inspection)

    task = (
        db.scalar(select(HousekeepingTask).where(HousekeepingTask.id == payload.task_id))
        if payload.task_id
        else None
    )

    if payload.inspection_status == InspectionStatus.PASSED:
        room.operational_status = RoomOperationalStatus.AVAILABLE.value
        if task:
            task.task_status = HousekeepingTaskStatus.VERIFIED.value
    else:
        room.operational_status = RoomOperationalStatus.DIRTY.value
        if task:
            task.task_status = HousekeepingTaskStatus.INSPECTION_FAILED.value

    record_audit_log(
        db,
        user_id=actor.id,
        action="housekeeping.room_inspected",
        entity_type="room",
        entity_id=room.id,
        after_data={
            "inspection_status": payload.inspection_status.value,
            "operational_status": room.operational_status,
        },
    )
    notify_roles(
        db,
        [RoleName.SUPER_ADMIN.value, RoleName.RECEPTIONIST.value],
        title=f"Room {room.room_number} Inspection: {payload.inspection_status.value.upper()}",
        message=f"Room {room.room_number} is now '{room.operational_status}' after inspection by {actor.full_name}.",
        metadata={"room_id": room.id, "operational_status": room.operational_status},
        exclude_user_id=actor.id,
    )
    db.commit()
    db.refresh(inspection)
    return inspection
