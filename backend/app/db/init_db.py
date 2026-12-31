"""Database schema creation and idempotent realistic seed data for FixSense."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import (
    ApartmentBlock,
    Complaint,
    ComplaintAssignment,
    ComplaintStatus,
    ComplaintStatusHistory,
    MaintenanceStaff,
    Notification,
    Resident,
    UrgencyLevel,
    User,
    UserRole,
)
from app.services.ml_inference import ml_service
from app.services.urgency import detect_urgency


def bootstrap_admin_user() -> None:
    """Create an initial production manager account from env vars if configured."""
    email = settings.BOOTSTRAP_ADMIN_EMAIL.strip().lower()
    password = settings.BOOTSTRAP_ADMIN_PASSWORD
    if not email or not password:
        return
    if len(password) < 8:
        print("BOOTSTRAP_ADMIN_PASSWORD must be at least 8 characters. Skipping.")
        return

    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email).first():
            print(f"Bootstrap admin '{email}' already exists. Skipping.")
            return
        admin = User(
            email=email,
            full_name=settings.BOOTSTRAP_ADMIN_NAME.strip() or "Apartment Manager",
            password_hash=hash_password(password),
            role=UserRole.MANAGER,
            is_active=True,
        )
        db.add(admin)
        db.commit()
        print(f"Bootstrap manager account created for '{email}'.")
    finally:
        db.close()


def init_database(seed: bool | None = None) -> None:
    Base.metadata.create_all(bind=engine)
    bootstrap_admin_user()

    should_seed = settings.ENABLE_DEMO_SEED if seed is None else seed
    if not should_seed:
        print("Demo seeding disabled (ENABLE_DEMO_SEED=false).")
        return

    db = SessionLocal()
    try:
        # Idempotent check
        if db.query(User).filter(User.email == "manager@fixsense.io").first():
            print("Database already seeded. Skipping.")
            return

        now = datetime.now(timezone.utc)
        ml_service.load()

        # 1. Manager Account
        manager = User(
            email="manager@fixsense.io",
            full_name="Ananya Rao",
            phone="+91-98450-10001",
            password_hash=hash_password("Manager@123"),
            role=UserRole.MANAGER,
            is_active=True,
        )
        db.add(manager)

        # 2. Apartment Blocks
        blocks_data = [
            ("Solstice Tower A", "BLK-A", 14, 56, "North wing residential tower overlooking courtyard gardens."),
            ("Meridian Tower B", "BLK-B", 12, 48, "Central tower housing family suites and rooftop deck."),
            ("Verve Tower C", "BLK-C", 10, 40, "East wing residences near podium parking and club access."),
        ]
        blocks: dict[str, ApartmentBlock] = {}
        for name, code, floors, units, desc in blocks_data:
            blk = ApartmentBlock(name=name, code=code, floors=floors, total_units=units, description=desc)
            db.add(blk)
            blocks[code] = blk
        db.flush()

        # 3. Residents
        residents_data = [
            ("resident@fixsense.io", "Vikram Menon", "+91-98450-20001", "Resident@123", "BLK-A", "A-402"),
            ("priya.nair@fixsense.io", "Priya Nair", "+91-98450-20002", "Resident@123", "BLK-A", "A-405"),
            ("rohan.k@fixsense.io", "Rohan Kulkarni", "+91-98450-20003", "Resident@123", "BLK-A", "A-701"),
            ("meera.s@fixsense.io", "Meera Sharma", "+91-98450-20004", "Resident@123", "BLK-B", "B-203"),
            ("kabir.d@fixsense.io", "Kabir Deshmukh", "+91-98450-20005", "Resident@123", "BLK-B", "B-508"),
            ("neha.i@fixsense.io", "Neha Iyer", "+91-98450-20006", "Resident@123", "BLK-C", "C-104"),
        ]
        residents: dict[str, Resident] = {}
        for email, name, phone, pwd, blk_code, unit in residents_data:
            u = User(
                email=email,
                full_name=name,
                phone=phone,
                password_hash=hash_password(pwd),
                role=UserRole.RESIDENT,
                is_active=True,
            )
            db.add(u)
            db.flush()
            r = Resident(user_id=u.id, block_id=blocks[blk_code].id, unit_number=unit)
            db.add(r)
            residents[unit] = r
        db.flush()

        # 4. Maintenance Staff
        staff_data = [
            ("staff@fixsense.io", "Arjun Verma", "+91-98450-30001", "Staff@123", "EMP-101", "Plumbing", ["Plumbing", "Structural Maintenance"], "Day (08:00-17:00)"),
            ("divya.e@fixsense.io", "Divya Krishnan", "+91-98450-30002", "Staff@123", "EMP-102", "Electrical", ["Electrical", "Appliances"], "Day (08:00-17:00)"),
            ("suresh.c@fixsense.io", "Suresh Patel", "+91-98450-30003", "Staff@123", "EMP-103", "HVAC", ["HVAC", "Appliances"], "Day (09:00-18:00)"),
            ("ravi.s@fixsense.io", "Ravi Gowda", "+91-98450-30004", "Staff@123", "EMP-104", "Security", ["Security", "Electrical"], "Night (18:00-03:00)"),
            ("kavita.m@fixsense.io", "Kavita Joshi", "+91-98450-30005", "Staff@123", "EMP-105", "Cleaning", ["Cleaning", "Pest Control"], "Day (07:00-16:00)"),
            ("imran.k@fixsense.io", "Imran Khan", "+91-98450-30006", "Staff@123", "EMP-106", "Structural Maintenance", ["Structural Maintenance", "Plumbing"], "Day (08:00-17:00)"),
        ]
        staff_map: dict[str, MaintenanceStaff] = {}
        for email, name, phone, pwd, code, primary, exp, shift in staff_data:
            u = User(
                email=email,
                full_name=name,
                phone=phone,
                password_hash=hash_password(pwd),
                role=UserRole.STAFF,
                is_active=True,
            )
            db.add(u)
            db.flush()
            st = MaintenanceStaff(
                user_id=u.id,
                employee_code=code,
                primary_category=primary,
                expertise_categories=exp,
                is_available=True,
                max_active_tasks=6,
                shift_label=shift,
            )
            db.add(st)
            staff_map[code] = st
        db.flush()

        # 5. Seed Realistic Complaints (including recurring plumbing cluster in Block A, SLA overdue item, disputed item)
        sample_complaints = [
            # Recurring plumbing cluster in Solstice Tower A (within 7 days)
            ("A-402", "FX-2026-1001", "Kitchen sink pipe leaking steadily", "The kitchen sink drain pipe is leaking steadily and soaking the cabinet floor under the washbasin.", "EMP-101", ComplaintStatus.IN_PROGRESS, 2, False, False),
            ("A-405", "FX-2026-1002", "Under-sink pipe leak in kitchen", "Noticed water leaking from the under-sink kitchen pipe joint and pooling on the cabinet floor.", "EMP-101", ComplaintStatus.ASSIGNED, 1, False, False),
            ("A-701", "FX-2026-1003", "Slow drain and pipe seepage under kitchen sink", "Kitchen sink pipe has seepage at the elbow joint and dirty water is draining very slowly.", "EMP-101", ComplaintStatus.SUBMITTED, 0, False, False),
            # Critical electrical hazard
            ("B-203", "FX-2026-1004", "Sparking bedroom wall socket", "The bedroom wall socket near the study desk is sparking with a burning smell and tripped the breaker.", "EMP-102", ComplaintStatus.IN_PROGRESS, 1, False, False),
            # SLA Overdue (assigned 5 days ago, still Assigned)
            ("B-508", "FX-2026-1005", "AC blowing warm air in master bedroom", "Split air conditioner unit is blowing warm air even at the lowest temperature setting since last week.", "EMP-103", ComplaintStatus.ASSIGNED, 5, False, False),
            # Disputed / Reopened
            ("A-402", "FX-2026-1006", "Security video intercom offline", "Video intercom handset in the foyer fails to ring when visitors dial from the main lobby gate.", "EMP-104", ComplaintStatus.SUBMITTED, 4, True, False),
            # Resolved awaiting resident closure
            ("C-104", "FX-2026-1007", "Overflowing trash bags near corridor chute", "Garbage chute room has overflowing trash bags piled outside the bin smelling strongly of waste.", "EMP-105", ComplaintStatus.RESOLVED, 3, False, False),
            # Closed history items for trend charts
            ("A-405", "FX-2026-1008", "Cockroaches near kitchen pantry", "Cockroach infestation keeps appearing nightly around the food storage cabinets inside the kitchen.", "EMP-105", ComplaintStatus.CLOSED, 8, False, False),
            ("B-203", "FX-2026-1009", "Widening crack on balcony ceiling plaster", "Living room ceiling plaster near the balcony sliding door has a widening crack and peeling paint.", "EMP-106", ComplaintStatus.CLOSED, 10, False, False),
            ("C-104", "FX-2026-1010", "Washing machine fails to drain cycle", "Front-load washing machine stops midway and will not spin or drain water at the end of the cycle.", "EMP-103", ComplaintStatus.CLOSED, 6, False, False),
            ("B-508", "FX-2026-1011", "Flickering hallway LED tube light", "Corridor LED tube fixture flickers violently whenever switched on after evening fluctuations.", "EMP-102", ComplaintStatus.RESOLVED, 2, False, False),
            ("A-701", "FX-2026-1012", "Main entrance RFID reader rejecting cards", "RFID keycard reader at the north pedestrian gate is rejecting valid resident access cards randomly.", "EMP-104", ComplaintStatus.CLOSED, 12, False, False),
        ]

        for unit, ref, title, desc, emp_code, st, days_ago, disputed, low_conf in sample_complaints:
            res = residents[unit]
            created_at = now - timedelta(days=days_ago, hours=3)
            staff = staff_map.get(emp_code) if st != ComplaintStatus.SUBMITTED else None

            if ml_service.loaded:
                pred = ml_service.predict(title, desc)
                pred_cat = pred["predicted_category"]
                conf = pred["confidence"]
                probs = pred["probabilities"]
                model_name = pred["model_name"]
                needs_rev = pred["needs_manager_review"] or low_conf
            else:
                pred_cat = staff_map[emp_code].primary_category
                conf = 0.85
                probs = {pred_cat: 0.85}
                model_name = "pending-load"
                needs_rev = low_conf

            urg, urg_reasons = detect_urgency(title, desc)

            c = Complaint(
                reference_code=ref,
                resident_id=res.id,
                block_id=res.block_id,
                unit_number=res.unit_number,
                title=title,
                description=desc,
                predicted_category=pred_cat,
                final_category=pred_cat,
                ml_confidence=conf,
                ml_model_name=model_name,
                ml_probabilities=probs,
                needs_manager_review=needs_rev,
                urgency=urg,
                urgency_reasons=urg_reasons,
                status=st,
                assigned_staff_id=staff.id if staff else None,
                is_disputed=disputed,
                dispute_reason="Issue returned within 48 hours after initial check." if disputed else None,
                reopen_count=1 if disputed else 0,
                resolution_notes="Completed repair, tested operation, and verified no further faults." if st in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED) else None,
                created_at=created_at,
                updated_at=created_at + timedelta(hours=2),
                assigned_at=(created_at + timedelta(hours=1)) if staff else None,
                started_at=(created_at + timedelta(hours=4)) if st in (ComplaintStatus.IN_PROGRESS, ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED) else None,
                resolved_at=(created_at + timedelta(days=1)) if st in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED) else None,
                closed_at=(created_at + timedelta(days=1, hours=6)) if st == ComplaintStatus.CLOSED else None,
            )
            db.add(c)
            db.flush()

            db.add(
                ComplaintStatusHistory(
                    complaint_id=c.id,
                    from_status=None,
                    to_status=ComplaintStatus.SUBMITTED.value,
                    changed_by_user_id=res.user_id,
                    note=f"Complaint submitted. AI predicted '{pred_cat}' ({conf*100:.1f}%).",
                    created_at=created_at,
                )
            )
            if staff:
                db.add(
                    ComplaintAssignment(
                        complaint_id=c.id,
                        staff_id=staff.id,
                        assigned_by_user_id=manager.id,
                        assignment_type="auto",
                        match_score=92.5,
                        reason=f"Auto-assigned to primary {staff.primary_category} specialist.",
                        is_current=True,
                        assigned_at=created_at + timedelta(hours=1),
                    )
                )
                db.add(
                    ComplaintStatusHistory(
                        complaint_id=c.id,
                        from_status=ComplaintStatus.SUBMITTED.value,
                        to_status=ComplaintStatus.ASSIGNED.value,
                        changed_by_user_id=manager.id,
                        note=f"Assigned to {staff.user.full_name} ({staff.employee_code}).",
                        created_at=created_at + timedelta(hours=1),
                    )
                )
            if st in (ComplaintStatus.IN_PROGRESS, ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED):
                db.add(
                    ComplaintStatusHistory(
                        complaint_id=c.id,
                        from_status=ComplaintStatus.ASSIGNED.value,
                        to_status=ComplaintStatus.IN_PROGRESS.value,
                        changed_by_user_id=staff.user_id if staff else manager.id,
                        note="Technician started on-site inspection and repair.",
                        created_at=created_at + timedelta(hours=4),
                    )
                )
            if st in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED):
                db.add(
                    ComplaintStatusHistory(
                        complaint_id=c.id,
                        from_status=ComplaintStatus.IN_PROGRESS.value,
                        to_status=ComplaintStatus.RESOLVED.value,
                        changed_by_user_id=staff.user_id if staff else manager.id,
                        note="Issue resolved and verified working normally.",
                        created_at=created_at + timedelta(days=1),
                    )
                )
            if st == ComplaintStatus.CLOSED:
                db.add(
                    ComplaintStatusHistory(
                        complaint_id=c.id,
                        from_status=ComplaintStatus.RESOLVED.value,
                        to_status=ComplaintStatus.CLOSED.value,
                        changed_by_user_id=res.user_id,
                        note="Confirmed resolved by resident.",
                        created_at=created_at + timedelta(days=1, hours=6),
                    )
                )

        # 6. Welcome Notifications
        db.add(
            Notification(
                user_id=manager.id,
                notification_type="recurring_alert",
                title="Recurring Plumbing Alert in Solstice Tower A",
                message="3 similar kitchen sink pipe complaints detected in Block A within the last 7 days.",
                is_read=False,
            )
        )
        db.add(
            Notification(
                user_id=residents["A-402"].user_id,
                notification_type="status_update",
                title="Work started: FX-2026-1001",
                message="Arjun Verma has started working on your kitchen sink pipe leak.",
                is_read=False,
            )
        )
        db.add(
            Notification(
                user_id=staff_map["EMP-101"].user_id,
                notification_type="assignment",
                title="New task: FX-2026-1002",
                message="Assigned under-sink pipe leak in Block A, Unit A-405.",
                is_read=False,
            )
        )

        db.commit()
        print("FixSense database initialized and seeded successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    init_database(seed=None)
