"""SQLite-backed authentication, user profiles, chat history, and progress tracking for Hollow AI."""

from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hollow_users.db")
_PBKDF2_ITERS = 200_000
_USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,24}$")
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    if salt_hex is None:
        salt = secrets.token_bytes(16)
        salt_hex = salt.hex()
    else:
        salt = bytes.fromhex(salt_hex)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERS)
    return digest.hex(), salt_hex


def _verify_password(password: str, expected_hash: str, salt_hex: str) -> bool:
    computed, _ = _hash_password(password, salt_hex)
    return hmac.compare_digest(computed, expected_hash)


def _normalize_username(username: str) -> str:
    return (username or "").strip().lower()


def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()


@contextmanager
def _get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(seed_admin_username: str | None = None, seed_admin_password: str | None = None) -> None:
    """Initialize all SQLite tables and optionally seed an admin from env/secrets."""
    with _get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT UNIQUE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin')),
                plan TEXT NOT NULL DEFAULT 'Free Plan',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_login TEXT
            );

            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                language_pref TEXT NOT NULL DEFAULT 'Auto',
                skin_type TEXT NOT NULL DEFAULT 'Not set',
                face_shape TEXT NOT NULL DEFAULT 'Not set',
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                visual_topic TEXT,
                custom_image_name TEXT,
                image_data_url TEXT,
                pdf_name TEXT,
                pdf_pages INTEGER,
                is_error INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (chat_id) REFERENCES chats(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS checkins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                entry_date TEXT NOT NULL,
                sleep_hours REAL NOT NULL DEFAULT 7.5,
                water_liters REAL NOT NULL DEFAULT 2.5,
                workout_done INTEGER NOT NULL DEFAULT 0,
                skincare_am INTEGER NOT NULL DEFAULT 0,
                skincare_pm INTEGER NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                UNIQUE(user_id, entry_date),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS progress_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                entry_date TEXT NOT NULL,
                debloat INTEGER NOT NULL CHECK(debloat BETWEEN 1 AND 10),
                skin INTEGER NOT NULL CHECK(skin BETWEEN 1 AND 10),
                grooming INTEGER NOT NULL DEFAULT 5 CHECK(grooming BETWEEN 1 AND 10),
                ai_summary TEXT NOT NULL DEFAULT '',
                ai_tip TEXT NOT NULL DEFAULT '',
                rated_by TEXT NOT NULL DEFAULT 'AI',
                has_photo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                UNIQUE(user_id, entry_date),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_chats_user ON chats(user_id, updated_at DESC);
            CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages(chat_id, id ASC);
            CREATE INDEX IF NOT EXISTS idx_checkins_user ON checkins(user_id, entry_date DESC);
            CREATE INDEX IF NOT EXISTS idx_progress_user ON progress_entries(user_id, entry_date ASC);
            """
        )
        # Safe schema migration for older DBs missing AI progress columns
        existing_cols = {
            r["name"] for r in conn.execute("PRAGMA table_info(progress_entries)").fetchall()
        }
        migrations = [
            ("grooming", "ALTER TABLE progress_entries ADD COLUMN grooming INTEGER NOT NULL DEFAULT 5"),
            ("ai_summary", "ALTER TABLE progress_entries ADD COLUMN ai_summary TEXT NOT NULL DEFAULT ''"),
            ("ai_tip", "ALTER TABLE progress_entries ADD COLUMN ai_tip TEXT NOT NULL DEFAULT ''"),
            ("rated_by", "ALTER TABLE progress_entries ADD COLUMN rated_by TEXT NOT NULL DEFAULT 'AI'"),
        ]
        for col_name, ddl in migrations:
            if col_name not in existing_cols:
                conn.execute(ddl)

    if seed_admin_username and seed_admin_password:
        admin_u = _normalize_username(seed_admin_username)
        if _USERNAME_RE.match(admin_u) and len(seed_admin_password) >= 6 and not has_admin():
            create_admin_account(
                username=admin_u,
                password=seed_admin_password,
                display_name=seed_admin_username.strip().title(),
                email=f"{admin_u}@admin.local",
            )


def _row_to_user(row: sqlite3.Row | None) -> dict | None:
    if not row:
        return None
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"] or "",
        "display_name": row["display_name"],
        "role": row["role"],
        "plan": row["plan"],
        "is_active": bool(row["is_active"]),
        "created_at": row["created_at"],
        "last_login": row["last_login"] or "",
    }


def has_admin() -> bool:
    with _get_conn() as conn:
        row = conn.execute("SELECT 1 FROM users WHERE role = 'admin' LIMIT 1").fetchone()
        return row is not None


def create_user(
    username: str,
    email: str,
    display_name: str,
    password: str,
    role: str = "user",
    plan: str = "Free Plan",
) -> tuple[bool, str, dict | None]:
    uname = _normalize_username(username)
    mail = _normalize_email(email)
    dname = (display_name or "").strip() or uname

    if not _USERNAME_RE.match(uname):
        return False, "Username must be 3-24 characters (letters, numbers, _, ., -).", None
    if role == "user" and not _EMAIL_RE.match(mail):
        return False, "Please enter a valid email address.", None
    if mail and not _EMAIL_RE.match(mail):
        return False, "Please enter a valid email address.", None
    if len(password or "") < 6:
        return False, "Password must be at least 6 characters long.", None
    if len(dname) > 40:
        dname = dname[:40]

    pw_hash, salt_hex = _hash_password(password)
    now = _now_iso()

    try:
        with _get_conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO users (username, email, display_name, password_hash, password_salt, role, plan, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (uname, mail or None, dname, pw_hash, salt_hex, role, plan, now),
            )
            uid = cur.lastrowid
            conn.execute(
                """
                INSERT INTO user_settings (user_id, language_pref, skin_type, face_shape, updated_at)
                VALUES (?, 'Auto', 'Not set', 'Not set', ?)
                """,
                (uid, now),
            )
            row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
            return True, "Account created successfully!", _row_to_user(row)
    except sqlite3.IntegrityError as exc:
        msg = str(exc).lower()
        if "username" in msg:
            return False, "That username is already taken.", None
        if "email" in msg:
            return False, "An account with this email already exists.", None
        return False, "Could not create account (duplicate entry).", None


def create_admin_account(
    username: str,
    password: str,
    display_name: str = "Admin",
    email: str = "",
) -> tuple[bool, str, dict | None]:
    if has_admin():
        return False, "An admin account already exists. Please use Admin Login.", None
    return create_user(
        username=username,
        email=email,
        display_name=display_name,
        password=password,
        role="admin",
        plan="Admin",
    )


def authenticate_user(identifier: str, password: str, required_role: str | None = None) -> tuple[bool, str, dict | None]:
    ident = (identifier or "").strip().lower()
    if not ident or not password:
        return False, "Please enter both your ID/email and password.", None

    with _get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE lower(username) = ? OR lower(email) = ? LIMIT 1",
            (ident, ident),
        ).fetchone()
        if not row:
            return False, "Invalid credentials.", None
        if not _verify_password(password, row["password_hash"], row["password_salt"]):
            return False, "Invalid credentials.", None
        if not row["is_active"]:
            return False, "This account has been deactivated by admin.", None
        if required_role == "admin" and row["role"] != "admin":
            return False, "This portal is for admin accounts only.", None
        if required_role == "user" and row["role"] != "user":
            return False, "Please sign in using the Admin Login tab.", None

        now = _now_iso()
        conn.execute("UPDATE users SET last_login = ? WHERE id = ?", (now, row["id"]))
        refreshed = conn.execute("SELECT * FROM users WHERE id = ?", (row["id"],)).fetchone()
        return True, "Welcome back!", _row_to_user(refreshed)


def get_user_by_id(user_id: int) -> dict | None:
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _row_to_user(row)


def update_user_profile(user_id: int, display_name: str, email: str) -> tuple[bool, str]:
    dname = (display_name or "").strip()
    mail = _normalize_email(email)
    if not dname:
        return False, "Display name cannot be empty."
    if mail and not _EMAIL_RE.match(mail):
        return False, "Please enter a valid email address."
    try:
        with _get_conn() as conn:
            conn.execute(
                "UPDATE users SET display_name = ?, email = ? WHERE id = ?",
                (dname[:40], mail or None, user_id),
            )
        return True, "Profile updated!"
    except sqlite3.IntegrityError:
        return False, "That email is already used by another account."


def change_password(user_id: int, current_password: str, new_password: str) -> tuple[bool, str]:
    if len(new_password or "") < 6:
        return False, "New password must be at least 6 characters long."
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT password_hash, password_salt FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not row or not _verify_password(current_password, row["password_hash"], row["password_salt"]):
            return False, "Current password is incorrect."
        new_hash, new_salt = _hash_password(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ?, password_salt = ? WHERE id = ?",
            (new_hash, new_salt, user_id),
        )
        return True, "Password changed successfully!"


def get_user_settings(user_id: int) -> dict:
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM user_settings WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return {"language_pref": "Auto", "skin_type": "Not set", "face_shape": "Not set"}
        return {
            "language_pref": row["language_pref"],
            "skin_type": row["skin_type"],
            "face_shape": row["face_shape"],
        }


def save_user_settings(user_id: int, language_pref: str, skin_type: str, face_shape: str) -> None:
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_settings (user_id, language_pref, skin_type, face_shape, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                language_pref = excluded.language_pref,
                skin_type = excluded.skin_type,
                face_shape = excluded.face_shape,
                updated_at = excluded.updated_at
            """,
            (user_id, language_pref, skin_type, face_shape, now),
        )


# ---------- CHAT PERSISTENCE ----------
def create_chat(user_id: int, title: str = "New chat") -> int:
    now = _now_iso()
    clean_title = (title or "New chat").strip()[:48] or "New chat"
    with _get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO chats (user_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (user_id, clean_title, now, now),
        )
        return int(cur.lastrowid)


def list_user_chats(user_id: int, limit: int = 20) -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT c.id, c.title, c.updated_at, COUNT(m.id) AS msg_count
            FROM chats c
            LEFT JOIN messages m ON m.chat_id = c.id
            WHERE c.user_id = ?
            GROUP BY c.id
            ORDER BY c.updated_at DESC, c.id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def delete_chat(user_id: int, chat_id: int) -> bool:
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM chats WHERE id = ? AND user_id = ?", (chat_id, user_id))
        return cur.rowcount > 0


def append_message(chat_id: int, msg: dict) -> None:
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO messages (
                chat_id, role, content, visual_topic, custom_image_name,
                image_data_url, pdf_name, pdf_pages, is_error, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                chat_id,
                msg["role"],
                msg["content"],
                msg.get("visual_topic"),
                msg.get("custom_image_name"),
                msg.get("image_data_url"),
                msg.get("pdf_name"),
                msg.get("pdf_pages"),
                1 if msg.get("error") else 0,
                now,
            ),
        )
        conn.execute("UPDATE chats SET updated_at = ? WHERE id = ?", (now, chat_id))


def update_chat_title(chat_id: int, title: str) -> None:
    clean = " ".join((title or "New chat").split())[:42]
    if len((title or "").strip()) > 42:
        clean = clean.rstrip() + "…"
    with _get_conn() as conn:
        conn.execute("UPDATE chats SET title = ? WHERE id = ?", (clean or "New chat", chat_id))


def get_chat_messages(user_id: int, chat_id: int) -> list[dict]:
    with _get_conn() as conn:
        owner = conn.execute("SELECT 1 FROM chats WHERE id = ? AND user_id = ?", (chat_id, user_id)).fetchone()
        if not owner:
            return []
        rows = conn.execute(
            "SELECT * FROM messages WHERE chat_id = ? ORDER BY id ASC", (chat_id,)
        ).fetchall()
        msgs = []
        for r in rows:
            item = {"role": r["role"], "content": r["content"]}
            if r["visual_topic"]:
                item["visual_topic"] = r["visual_topic"]
            if r["custom_image_name"]:
                item["custom_image_name"] = r["custom_image_name"]
            if r["image_data_url"]:
                item["image_data_url"] = r["image_data_url"]
            if r["pdf_name"]:
                item["pdf_name"] = r["pdf_name"]
                item["pdf_pages"] = r["pdf_pages"]
            if r["is_error"]:
                item["error"] = True
            msgs.append(item)
        return msgs


def export_user_chats_json(user_id: int) -> str:
    chats = list_user_chats(user_id, limit=200)
    payload = []
    for c in chats:
        msgs = get_chat_messages(user_id, c["id"])
        clean_msgs = [
            {"role": m["role"], "content": m["content"], "pdf_name": m.get("pdf_name")}
            for m in msgs
        ]
        payload.append({"title": c["title"], "updated_at": c["updated_at"], "messages": clean_msgs})
    return json.dumps(payload, indent=2, ensure_ascii=False)


# ---------- PROGRESS CHECK-INS ----------
def upsert_checkin(
    user_id: int,
    entry_date: str,
    sleep_hours: float,
    water_liters: float,
    workout_done: bool,
    skincare_am: bool,
    skincare_pm: bool,
    notes: str = "",
) -> None:
    now = _now_iso()
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO checkins (
                user_id, entry_date, sleep_hours, water_liters,
                workout_done, skincare_am, skincare_pm, notes, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, entry_date) DO UPDATE SET
                sleep_hours = excluded.sleep_hours,
                water_liters = excluded.water_liters,
                workout_done = excluded.workout_done,
                skincare_am = excluded.skincare_am,
                skincare_pm = excluded.skincare_pm,
                notes = excluded.notes
            """,
            (
                user_id,
                entry_date,
                float(sleep_hours),
                float(water_liters),
                1 if workout_done else 0,
                1 if skincare_am else 0,
                1 if skincare_pm else 0,
                (notes or "").strip()[:300],
                now,
            ),
        )


def list_checkins(user_id: int, limit: int = 30) -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM checkins WHERE user_id = ? ORDER BY entry_date DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def compute_checkin_streak(checkins: list[dict]) -> int:
    if not checkins:
        return 0
    dates = {c["entry_date"] for c in checkins}
    cursor = date.today()
    if cursor.isoformat() not in dates:
        cursor = cursor - timedelta(days=1)
    streak = 0
    while cursor.isoformat() in dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


# ---------- PHOTO PROGRESS ENTRIES (AI-RATED DEBLOAT, SKIN & GROOMING) ----------
def upsert_progress_entry(
    user_id: int,
    entry_date: str,
    debloat: int,
    skin: int,
    has_photo: bool = True,
    grooming: int = 5,
    ai_summary: str = "",
    ai_tip: str = "",
    rated_by: str = "AI",
) -> None:
    now = _now_iso()
    d_val = max(1, min(10, int(debloat)))
    s_val = max(1, min(10, int(skin)))
    g_val = max(1, min(10, int(grooming)))
    r_by = "Manual" if str(rated_by).lower() == "manual" else "AI"
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO progress_entries (
                user_id, entry_date, debloat, skin, grooming,
                ai_summary, ai_tip, rated_by, has_photo, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, entry_date) DO UPDATE SET
                debloat = excluded.debloat,
                skin = excluded.skin,
                grooming = excluded.grooming,
                ai_summary = excluded.ai_summary,
                ai_tip = excluded.ai_tip,
                rated_by = excluded.rated_by,
                has_photo = excluded.has_photo
            """,
            (
                user_id,
                entry_date,
                d_val,
                s_val,
                g_val,
                (ai_summary or "").strip()[:400],
                (ai_tip or "").strip()[:240],
                r_by,
                1 if has_photo else 0,
                now,
            ),
        )


def list_progress_entries(user_id: int, limit: int = 120) -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM progress_entries WHERE user_id = ? ORDER BY entry_date ASC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


def delete_progress_entry(user_id: int, entry_date: str) -> bool:
    with _get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM progress_entries WHERE user_id = ? AND entry_date = ?",
            (user_id, entry_date),
        )
        return cur.rowcount > 0


# ---------- ADMIN OPERATIONS ----------
def admin_get_stats() -> dict:
    with _get_conn() as conn:
        total_users = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'user'").fetchone()[0]
        active_users = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'user' AND is_active = 1").fetchone()[0]
        total_chats = conn.execute("SELECT COUNT(*) FROM chats").fetchone()[0]
        total_messages = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        total_checkins = conn.execute("SELECT COUNT(*) FROM checkins").fetchone()[0]
    return {
        "total_users": total_users,
        "active_users": active_users,
        "total_chats": total_chats,
        "total_messages": total_messages,
        "total_checkins": total_checkins,
    }


def admin_list_users() -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT u.id, u.username, u.email, u.display_name, u.role, u.plan,
                   u.is_active, u.created_at, u.last_login,
                   (SELECT COUNT(*) FROM chats c WHERE c.user_id = u.id) AS chat_count,
                   (SELECT COUNT(*) FROM messages m JOIN chats c ON m.chat_id = c.id WHERE c.user_id = u.id) AS msg_count
            FROM users u
            ORDER BY CASE u.role WHEN 'admin' THEN 0 ELSE 1 END, u.created_at DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def admin_set_user_active(user_id: int, is_active: bool, acting_admin_id: int) -> tuple[bool, str]:
    if user_id == acting_admin_id:
        return False, "You cannot deactivate your own admin account."
    with _get_conn() as conn:
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if is_active else 0, user_id))
    return True, "Account status updated."


def admin_set_user_plan(user_id: int, plan: str) -> tuple[bool, str]:
    if plan not in ("Free Plan", "Premium Plan", "Admin"):
        return False, "Invalid plan."
    with _get_conn() as conn:
        conn.execute("UPDATE users SET plan = ? WHERE id = ?", (plan, user_id))
    return True, "Plan updated."


def admin_reset_password(user_id: int, new_password: str) -> tuple[bool, str]:
    if len(new_password or "") < 6:
        return False, "Password must be at least 6 characters."
    pw_hash, salt_hex = _hash_password(new_password)
    with _get_conn() as conn:
        conn.execute(
            "UPDATE users SET password_hash = ?, password_salt = ? WHERE id = ?",
            (pw_hash, salt_hex, user_id),
        )
    return True, "Password reset successfully."


def admin_delete_user(user_id: int, acting_admin_id: int) -> tuple[bool, str]:
    if user_id == acting_admin_id:
        return False, "You cannot delete your own admin account."
    with _get_conn() as conn:
        row = conn.execute("SELECT role FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return False, "User not found."
        if row["role"] == "admin":
            return False, "Cannot delete another admin account."
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    return True, "User deleted."
