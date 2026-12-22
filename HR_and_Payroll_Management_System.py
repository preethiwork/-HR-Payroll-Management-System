import streamlit as st
from textwrap import dedent
from datetime import date, timedelta, datetime
from decimal import Decimal, ROUND_HALF_UP
import html
import os
import re
from urllib.parse import quote
import uuid
import csv
import io
import mysql.connector

from database.connection import get_connection
from authentication.security import verify_password, hash_password

# HR NEXUS — polished UI showcase.
# MySQL-backed authentication and department/location configuration; dashboard metrics remain illustrative.
st.set_page_config(
    page_title="HR Nexus | HR & Payroll",
    page_icon="👥",
    layout="wide",
    initial_sidebar_state="expanded",
)


if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user" not in st.session_state:
    st.session_state.user = None
if "active_page" not in st.session_state:
    st.session_state.active_page = "Dashboard"


def styles():
    st.markdown(dedent("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #F5F6FC; color: #151A3B; }
    [data-testid="stHeader"] { background: rgba(245,246,252,.92); }
    .block-container { max-width: 1500px; padding: 4.5rem 2rem 2.5rem !important; }
    /* Keep the first heading clear of Streamlit’s top toolbar on every page. */
    .main .block-container h1, .main .block-container h2, .main .block-container h3 {
      line-height: 1.3 !important; overflow: visible !important; padding-top: .12rem;
    }
    .main .block-container [data-testid="stMarkdownContainer"] { overflow: visible; }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg,#101A3D 0%,#171F50 68%,#31206F 100%);
        border-right: 0;
    }
    [data-testid="stSidebar"] * { color: #F7F7FF !important; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        padding: .42rem .65rem; border-radius: 9px; font-weight: 600;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background: rgba(255,255,255,.12);
    }
    .brand { padding: 10px 8px 25px; border-bottom: 1px solid rgba(255,255,255,.14); margin-bottom: 22px; }
    .brand-mark { font-size: 30px; color:#D9B66B; }
    .brand-name { font-size: 23px; font-weight: 800; letter-spacing:.2px; }
    .brand-sub { font-size: 10px; color:#C4C9E2 !important; margin-top:2px; }
    .profile-box { margin-top: 34px; padding: 13px; border-radius: 13px; background:rgba(255,255,255,.10); }
    .profile-name { font-weight:700; font-size:13px; }
    .profile-role { color:#C9CDE4 !important; font-size:11px; }
    .topline { display:flex; justify-content:space-between; align-items:center; margin: 0 0 17px; color:#515979; font-size:12px; }
    .hero {
      padding: 25px 30px; border-radius: 17px; color:white; margin: 0 0 18px;
      background: linear-gradient(105deg,#101A3D 0%,#272A69 57%,#7554C9 100%);
      box-shadow: 0 10px 28px rgba(35,34,91,.13); position:relative; overflow:hidden;
    }
    .hero:after { content:""; position:absolute; right:-55px; top:-120px; width:420px; height:300px;
      border:1px solid rgba(255,255,255,.18); border-radius:50%; transform:rotate(-20deg);
      box-shadow:0 0 0 25px rgba(255,255,255,.035),0 0 0 55px rgba(255,255,255,.025); }
    .hero h1 { color:white; font-size:27px; margin:0 0 6px; font-weight:800; }
    .hero p { color:#DDE1F7; margin:0; font-size:13px; }
    .hero-kicker { color:#E4C77F; text-transform:uppercase; letter-spacing:2px; font-size:9px; font-weight:800; margin-bottom:8px; }
    .kpi { padding:17px 18px; border:1px solid #E9EAF4; border-radius:14px; background:#fff;
      box-shadow:0 5px 16px rgba(32,39,87,.045); min-height:112px; }
    .kpi-label { color:#68708C; font-size:11px; font-weight:600; }
    .kpi-value { color:#151A3B; font-size:27px; font-weight:800; margin:5px 0 2px; }
    .kpi-note { color:#15965C; font-size:10px; font-weight:600; }
    .kpi-icon { float:right; font-size:22px; padding:8px 10px; border-radius:10px; background:#F0ECFF; }
    .panel { background:#fff; border:1px solid #E8EAF3; border-radius:15px; padding:17px 18px;
      box-shadow:0 5px 16px rgba(32,39,87,.04); min-height:190px; }
    .panel-title { color:#171D43; font-size:14px; font-weight:800; margin-bottom:12px; }
    .muted { color:#747B96; font-size:11px; }
    .request { display:flex; justify-content:space-between; align-items:center; padding:9px 0; border-bottom:1px solid #F0F1F6; }
    .request:last-child { border-bottom:0; }
    .person { font-size:11px; color:#252B4C; font-weight:700; }
    .detail { color:#7A8098; font-size:10px; }
    .pill { border-radius:20px; padding:4px 9px; font-size:9px; font-weight:700; }
    .pending { background:#FFF0D5; color:#A15B00; }
    .approved { background:#DDF7E9; color:#167344; }
    .dept-row { display:flex; align-items:center; gap:9px; margin:11px 0; font-size:10px; color:#424968; }
    .dept-track { height:8px; background:#F0EDFA; border-radius:10px; flex:1; overflow:hidden; }
    .dept-fill { height:8px; background:linear-gradient(90deg,#4D2AB5,#9A79E8); border-radius:10px; }
    .login-card { background:#fff; padding:26px; border:1px solid #E8EAF3; border-radius:18px; box-shadow:0 12px 35px rgba(32,39,87,.08); }
    .login-brand { min-height:510px; padding:42px 35px; border-radius:18px; color:white;
      background:linear-gradient(145deg,#101A3D,#292A68 65%,#7958C9); }
    .login-brand h1 { color:white; font-size:38px; line-height:1.13; margin:55px 0 15px; }
    .login-brand p { color:#E0E3F7; line-height:1.8; font-size:13px; }
    div.stButton > button { border-radius:9px; font-weight:700; }
    div[data-testid="stFormSubmitButton"] button { background:#4C35AE; color:white; border:0; min-height:44px; }
    div[data-testid="stFormSubmitButton"] button:hover { background:#38258E; color:white; }
    @media(max-width:800px) { .block-container{padding:3.75rem 1rem 1.5rem !important;} .hero h1{font-size:22px;} }
    </style>
    """), unsafe_allow_html=True)


def card(label, value, note, icon):
    st.markdown(f"""
    <div class="kpi">
      <span class="kpi-icon">{icon}</span>
      <div class="kpi-label">{label}</div>
      <div class="kpi-value">{value}</div>
      <div class="kpi-note">{note}</div>
    </div>""", unsafe_allow_html=True)


def hero(name, role):
    first = html.escape(name.split()[0])
    today = date.today().strftime("%a, %d %b %Y")
    st.markdown(f"""
    <div class="topline"><span>▦ &nbsp; {today}</span><span>🔔 &nbsp; <b>{html.escape(role)}</b></span></div>
    <div class="hero"><div class="hero-kicker">HR NEXUS &nbsp; • &nbsp; PEOPLE OPERATIONS</div>
      <h1>Welcome back, {first} 👋</h1>
      <p>{'Administrator Dashboard' if role == 'Administrator' else 'Your employee self-service workspace'} &nbsp; • &nbsp; Here's your organisation at a glance.</p>
    </div>""", unsafe_allow_html=True)


def logout():
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.active_page = "Dashboard"
    st.rerun()


def get_rows(query, params=()):
    """Fetch database records as dictionaries."""
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query, params)
        return cursor.fetchall()

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def authenticate_user(username, password):
    connection = None
    cursor = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT u.user_id, u.username, u.password_hash, u.is_active,
                   u.must_change_password,
                   r.role_name, e.employee_id, e.first_name, e.last_name, e.employee_code
            FROM users u
            JOIN roles r ON r.role_id = u.role_id
            LEFT JOIN employees e ON e.employee_id = u.employee_id
            WHERE u.username = %s
            LIMIT 1
            """,
            (username.strip(),)
        )
        row = cursor.fetchone()
        if not row:
            return None
        (user_id, db_username, password_hash, is_active, must_change_password,
         role_name, employee_id, first_name, last_name, employee_code) = row
        if not is_active or not verify_password(password, password_hash):
            return None
        display_name = " ".join(x for x in (first_name, last_name) if x).strip()
        if not display_name:
            display_name = db_username.replace("_", " ").title()
        return {
            "user_id": user_id,
            "username": db_username,
            "name": display_name,
            "role": role_name,
            "employee_id": employee_id,
            "employee_code": employee_code or "",
            "must_change_password": bool(must_change_password),
        }
    except mysql.connector.Error as error:
        st.error(f"Database authentication error: {error}")
        return None
    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()



def update_user_password(user_id, new_password):
    """Store a new password hash and clear the first-login password-change flag."""
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE users
            SET password_hash = %s, must_change_password = FALSE
            WHERE user_id = %s AND is_active = TRUE
            """,
            (hash_password(new_password), user_id),
        )
        if cursor.rowcount != 1:
            raise RuntimeError("The account could not be updated.")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def forced_password_change_page(user):
    """Require employees flagged for a first-login password change to update it."""
    styles()
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · ACCOUNT SECURITY</div>'
        '<h1>Change your temporary password</h1>'
        '<p>For your security, choose a new password before continuing to HR Nexus.</p></div>',
        unsafe_allow_html=True,
    )
    st.info("You must change your temporary password before accessing your employee workspace.")
    with st.form("mandatory_password_change_form"):
        current_password = st.text_input("Current temporary password", type="password")
        new_password = st.text_input("New password", type="password")
        confirm_password = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Update password", use_container_width=True)

    if submitted:
        if not current_password or not new_password or not confirm_password:
            st.error("Please complete all password fields.")
        elif not verify_password(current_password, _get_current_password_hash(user["user_id"])):
            st.error("The current password is incorrect.")
        elif new_password != confirm_password:
            st.error("The new passwords do not match.")
        elif len(new_password) < 12:
            st.error("Use at least 12 characters for your new password.")
        elif new_password == current_password:
            st.error("Your new password must be different from the temporary password.")
        else:
            try:
                update_user_password(user["user_id"], new_password)
                st.session_state.user["must_change_password"] = False
                st.success("Password updated successfully. Welcome to HR Nexus!")
                st.rerun()
            except (mysql.connector.Error, RuntimeError) as error:
                st.error(f"Could not update your password: {error}")

    if st.button("Log out", key="forced_password_logout"):
        logout()


def _get_current_password_hash(user_id):
    """Retrieve the stored hash for verifying the current password at change time."""
    rows = get_rows(
        "SELECT password_hash FROM users WHERE user_id = %s AND is_active = TRUE LIMIT 1",
        (user_id,),
    )
    return rows[0]["password_hash"] if rows else ""


def change_password_page(user):
    """Allow an authenticated user to change their password at any time."""
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · ACCOUNT SECURITY</div>'
        '<h1>Change Password</h1>'
        '<p>Update your account password whenever you need to.</p></div>',
        unsafe_allow_html=True,
    )
    with st.form("self_service_password_change_form"):
        current_password = st.text_input("Current password", type="password")
        new_password = st.text_input("New password", type="password")
        confirm_password = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Update password", use_container_width=True)

    if submitted:
        if not current_password or not new_password or not confirm_password:
            st.error("Please complete all password fields.")
        elif not verify_password(current_password, _get_current_password_hash(user["user_id"])):
            st.error("Your current password is incorrect.")
        elif new_password != confirm_password:
            st.error("The new passwords do not match.")
        elif len(new_password) < 12:
            st.error("Use at least 12 characters for your new password.")
        elif new_password == current_password:
            st.error("Your new password must be different from your current password.")
        else:
            try:
                update_user_password(user["user_id"], new_password)
                st.success("Your password has been changed successfully.")
                st.rerun()
            except (mysql.connector.Error, RuntimeError) as error:
                st.error(f"Could not update your password: {error}")


def fetch_configuration_rows(table_name):
    allowed_tables = {
        "departments": """
            SELECT department_id AS id, department_name AS name,
                   department_code AS code, description,
                   is_active AS active
            FROM departments ORDER BY department_name
        """,
        "locations": """
            SELECT location_id AS id, location_name AS name,
                   location_code AS code, NULL AS description,
                   is_active AS active
            FROM locations ORDER BY location_name
        """
    }
    if table_name not in allowed_tables:
        raise ValueError("Unsupported configuration table.")
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(allowed_tables[table_name])
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()


def _refresh_employee_codes(cursor, where_sql, params):
    """Rebuild affected employee codes from current prefixes while preserving their numeric suffix."""
    if where_sql not in ("e.department_id = %s", "e.location_id = %s"):
        raise ValueError("Unsupported employee-code refresh filter.")
    cursor.execute(
        f"""SELECT e.employee_id, e.employee_code, d.department_code, l.location_code
            FROM employees e
            JOIN departments d ON d.department_id = e.department_id
            JOIN locations l ON l.location_id = e.location_id
            WHERE {where_sql}
            FOR UPDATE""",
        params,
    )
    rows = cursor.fetchall()
    updates = []
    for employee_id, current_code, department_code, location_code in rows:
        if not department_code or not location_code:
            raise ValueError(
                f"Employee ID {employee_id} has no configured department or location prefix. "
                "Set both prefixes before changing this configuration."
            )
        match = re.search(r"-(\d+)$", str(current_code or ""))
        if not match:
            raise ValueError(
                f"Employee ID {employee_id} has an employee code without a numeric suffix. "
                "No codes were changed."
            )
        employee_number = match.group(1)
        new_code = f"{department_code.upper()}-{location_code.upper()}-{employee_number}"
        if new_code != current_code:
            updates.append((new_code, employee_id))
    for new_code, employee_id in updates:
        cursor.execute(
            "UPDATE employees SET employee_code=%s WHERE employee_id=%s",
            (new_code, employee_id),
        )
    return len(updates)


def save_configuration(table_name, name, code, description="", record_id=None):
    connection = get_connection()
    cursor = None
    try:
        connection.start_transaction()
        cursor = connection.cursor()
        if table_name == "departments":
            if record_id is None:
                cursor.execute(
                    """INSERT INTO departments
                       (department_name, department_code, description, is_active)
                       VALUES (%s, %s, %s, TRUE)""",
                    (name.strip(), code.strip().upper(), description.strip() or None)
                )
            else:
                cursor.execute(
                    """UPDATE departments SET department_name=%s,
                       department_code=%s, description=%s WHERE department_id=%s""",
                    (name.strip(), code.strip().upper(), description.strip() or None, record_id)
                )
                _refresh_employee_codes(cursor, "e.department_id = %s", (record_id,))
        elif table_name == "locations":
            if record_id is None:
                cursor.execute(
                    """INSERT INTO locations (location_name, location_code, is_active)
                       VALUES (%s, %s, TRUE)""",
                    (name.strip(), code.strip().upper())
                )
            else:
                cursor.execute(
                    """UPDATE locations SET location_name=%s, location_code=%s
                       WHERE location_id=%s""",
                    (name.strip(), code.strip().upper(), record_id)
                )
                _refresh_employee_codes(cursor, "e.location_id = %s", (record_id,))
        else:
            raise ValueError("Unsupported configuration table.")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def change_configuration_status(table_name, record_id, active):
    if table_name == "departments":
        sql = "UPDATE departments SET is_active=%s WHERE department_id=%s"
    elif table_name == "locations":
        sql = "UPDATE locations SET is_active=%s WHERE location_id=%s"
    else:
        raise ValueError("Unsupported configuration table.")
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(sql, (active, record_id))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


def configuration_page():
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · ORGANISATION SETUP</div>'
        '<h1>Department & Location Configuration</h1>'
        '<p>Manage prefixes used for future employee codes.</p></div>',
        unsafe_allow_html=True
    )
    st.info("Configured department and location prefixes are reflected in existing employee codes. The numeric employee number remains unchanged.")
    tabs = st.tabs(["Departments", "Locations"])

    for tab, table_name, label in zip(tabs, ("departments", "locations"), ("Department", "Location")):
        with tab:
            with st.form(f"add_{table_name}_form", clear_on_submit=True):
                st.markdown(f"#### Add {label.lower()}")
                c1, c2 = st.columns(2)
                name = c1.text_input(f"{label} name")
                code = c2.text_input(f"{label} prefix", max_chars=10)
                description = st.text_input("Description") if table_name == "departments" else ""
                submitted = st.form_submit_button(f"Add {label}")
            if submitted:
                if not name.strip() or not code.strip():
                    st.error(f"{label} name and prefix are required.")
                else:
                    try:
                        save_configuration(table_name, name, code, description)
                        st.success(f"{label} added.")
                        st.rerun()
                    except mysql.connector.IntegrityError:
                        st.error(f"That {label.lower()} name or prefix is already in use.")
                    except mysql.connector.Error as error:
                        st.error(f"Unable to save {label.lower()}: {error}")

            st.markdown(f"#### Existing {label.lower()}s")
            try:
                records = fetch_configuration_rows(table_name)
                if not records:
                    st.caption(f"No {label.lower()}s configured yet.")
                for record in records:
                    with st.container(border=True):
                        c1, c2, c3 = st.columns([2, 1, 1])
                        c1.markdown(f"**{record['name']}**")
                        c2.code(record["code"] or "")
                        c3.write("Active" if record["active"] else "Inactive")
                        with st.expander(f"Edit {record['name']}"):
                            with st.form(f"edit_{table_name}_{record['id']}"):
                                edited_name = st.text_input("Name", value=record["name"])
                                edited_code = st.text_input("Prefix", value=record["code"] or "", max_chars=10)
                                edited_description = st.text_input(
                                    "Description", value=record.get("description") or ""
                                ) if table_name == "departments" else ""
                                save = st.form_submit_button("Save changes")
                            if save:
                                if not edited_name.strip() or not edited_code.strip():
                                    st.error("Name and prefix are required.")
                                else:
                                    try:
                                        save_configuration(
                                            table_name, edited_name, edited_code,
                                            edited_description, record["id"]
                                        )
                                        st.success("Changes saved.")
                                        st.rerun()
                                    except mysql.connector.IntegrityError:
                                        st.error("That name or prefix is already in use.")
                                    except mysql.connector.Error as error:
                                        st.error(f"Unable to update record: {error}")
                        action_label = "Deactivate" if record["active"] else "Activate"
                        if st.button(action_label, key=f"toggle_{table_name}_{record['id']}"):
                            try:
                                change_configuration_status(
                                    table_name, record["id"], not bool(record["active"])
                                )
                                st.rerun()
                            except mysql.connector.Error as error:
                                st.error(f"Unable to change status: {error}")
            except mysql.connector.Error as error:
                st.error(f"Unable to load {label.lower()}s: {error}")




def ensure_applicant_portal_schema():
    """Add private resume storage and applicant-account linkage to recruitment records."""
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("INSERT IGNORE INTO roles (role_name) VALUES (%s)", ("Applicant",))
        for column_name, column_sql in (
            ("applicant_user_id", "INT NULL"),
            ("resume_filename", "VARCHAR(255) NULL"),
            ("resume_mime_type", "VARCHAR(120) NULL"),
            ("resume_file", "LONGBLOB NULL"),
        ):
            cursor.execute(
                """SELECT COUNT(*) FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='recruitment_candidates'
                     AND COLUMN_NAME=%s""",
                (column_name,),
            )
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    f"ALTER TABLE recruitment_candidates ADD COLUMN {column_name} {column_sql}"
                )
        cursor.execute(
            """SELECT COUNT(*) FROM information_schema.STATISTICS
               WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='recruitment_candidates'
                 AND INDEX_NAME='uq_rjx_candidate_applicant_user'"""
        )
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                """CREATE UNIQUE INDEX uq_rjx_candidate_applicant_user
                   ON recruitment_candidates (applicant_user_id)"""
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def _valid_applicant_resume(uploaded_file):
    if uploaded_file is None:
        return True, None
    filename = uploaded_file.name or ""
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in ("pdf", "doc", "docx"):
        return False, "Upload a PDF, DOC or DOCX resume."
    data = uploaded_file.getvalue()
    if len(data) > 5 * 1024 * 1024:
        return False, "Resume must be 5 MB or smaller."
    if not data:
        return False, "The selected resume file is empty."
    return True, data


def create_applicant_account(full_name, email, phone, username, password):
    """Create an isolated Applicant login and linked candidate record atomically."""
    ensure_recruitment_exit_schema()
    ensure_applicant_portal_schema()
    parts = [p for p in full_name.strip().split() if p]
    if len(parts) < 2:
        raise ValueError("Please enter your first name and last name.")
    first_name, last_name = parts[0], " ".join(parts[1:])
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise ValueError("Enter a valid email address.")
    if len(password) < 12:
        raise ValueError("Use a password with at least 12 characters.")
    if not re.fullmatch(r"[A-Za-z0-9_.-]{4,40}", username.strip()):
        raise ValueError("Username must be 4–40 characters and use letters, numbers, dot, underscore or hyphen.")
    connection = get_connection()
    cursor = None
    try:
        connection.start_transaction()
        cursor = connection.cursor()
        cursor.execute("SELECT role_id FROM roles WHERE role_name='Applicant' LIMIT 1")
        role_row = cursor.fetchone()
        if not role_row:
            raise RuntimeError("Applicant role is not configured.")
        role_id = role_row[0]
        cursor.execute("SELECT user_id FROM users WHERE username=%s LIMIT 1", (username.strip(),))
        if cursor.fetchone():
            raise ValueError("That username is already in use.")
        cursor.execute("SELECT candidate_id FROM recruitment_candidates WHERE email=%s LIMIT 1", (email.strip().lower(),))
        if cursor.fetchone():
            raise ValueError("An application account or candidate record already exists for this email. Please contact HR.")
        cursor.execute(
            """INSERT INTO users
               (username,password_hash,role_id,employee_id,is_active,must_change_password)
               VALUES (%s,%s,%s,NULL,TRUE,FALSE)""",
            (username.strip(), hash_password(password), role_id),
        )
        applicant_user_id = cursor.lastrowid
        cursor.execute(
            """INSERT INTO recruitment_candidates
               (first_name,last_name,email,phone,current_location,source,candidate_status,
                created_by,applicant_user_id)
               VALUES (%s,%s,%s,%s,NULL,'Career site','New',%s,%s)""",
            (first_name, last_name, email.strip().lower(), phone.strip() or None,
             applicant_user_id, applicant_user_id),
        )
        connection.commit()
        return applicant_user_id
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def applicant_registration_screen():
    styles()
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · CAREERS</div>'
        '<h1>Create your applicant account</h1>'
        '<p>Explore opportunities, submit your resume and follow your applications securely.</p></div>',
        unsafe_allow_html=True,
    )
    with st.form("applicant_registration_form", clear_on_submit=False):
        full_name = st.text_input("Full name *")
        c1, c2 = st.columns(2)
        email = c1.text_input("Email address *")
        phone = c2.text_input("Mobile number")
        username = st.text_input("Choose a username *")
        c3, c4 = st.columns(2)
        password = c3.text_input("Password *", type="password")
        confirm = c4.text_input("Confirm password *", type="password")
        submitted = st.form_submit_button("Create applicant account", use_container_width=True)
    if submitted:
        if not all([full_name.strip(), email.strip(), username.strip(), password, confirm]):
            st.error("Complete all required fields.")
        elif password != confirm:
            st.error("Passwords do not match.")
        else:
            try:
                user_id = create_applicant_account(full_name, email, phone, username, password)
                st.success("Applicant account created. Please sign in using your new credentials.")
                st.session_state.applicant_register_mode = False
                st.rerun()
            except (ValueError, RuntimeError, mysql.connector.Error) as error:
                st.error(f"Could not create your account: {error}")
    if st.button("← Back to sign in", key="applicant_registration_back"):
        st.session_state.applicant_register_mode = False
        st.rerun()


def applicant_portal_page(user):
    """Candidate-only portal. Applicant role is deliberately isolated from internal HR pages."""
    ensure_recruitment_exit_schema()
    ensure_applicant_portal_schema()
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · CAREERS AT A GLANCE</div>'
        '<h1>Your next chapter starts here ✨</h1>'
        '<p>Discover meaningful work, meet our people and build your future with us.</p></div>',
        unsafe_allow_html=True,
    )
    top_left, top_right = st.columns([4, 1])
    top_left.caption(f"Signed in as **{html.escape(user['name'])}** · Applicant workspace")
    if top_right.button("Log out", key="applicant_portal_logout", use_container_width=True):
        logout()
    tabs = st.tabs(["Career Home", "Available Jobs", "Apply for a Job", "My Applications", "About HR Nexus"])
    candidate_rows = get_rows(
        "SELECT candidate_id, first_name, last_name, email, phone FROM recruitment_candidates WHERE applicant_user_id=%s LIMIT 1",
        (user["user_id"],),
    )
    if not candidate_rows:
        st.error("Your applicant profile could not be found. Please contact HR.")
        return
    candidate = candidate_rows[0]
    with tabs[0]:
        st.markdown("### Welcome to HR Nexus Careers")
        a, b, c = st.columns(3)
        a.metric("Your applications", len(get_rows("SELECT application_id FROM job_applications WHERE candidate_id=%s", (candidate["candidate_id"],))))
        b.metric("Open opportunities", len(get_rows("SELECT vacancy_id FROM job_vacancies WHERE vacancy_status='Open'")))
        c.metric("Your profile", "Ready")
        st.markdown("#### A people-first workplace")
        st.write("Build your career with teams that value curiosity, ownership, collaboration and continuous learning. Explore opportunities across technology, finance, operations, people and customer success.")
        st.info("Your account is private to you. You can view and manage only your own candidate profile and applications.")
        st.markdown("#### How applying works")
        st.write("Browse an open role → review the requirements → submit your application and resume → follow the status in My Applications.")

    with tabs[1]:
        st.markdown("### Available Job Vacancies")
        vacancies = get_rows(
            """SELECT v.vacancy_id,v.job_title,v.employment_type,v.openings,
                      v.job_description,v.required_qualifications,d.department_name,l.location_name
               FROM job_vacancies v JOIN departments d ON d.department_id=v.department_id
               JOIN locations l ON l.location_id=v.location_id
               WHERE v.vacancy_status='Open' ORDER BY v.created_at DESC"""
        )
        if not vacancies:
            st.info("There are no open vacancies right now. Please check again soon.")
        for vacancy in vacancies:
            with st.container(border=True):
                st.markdown(f"#### {html.escape(vacancy['job_title'])}")
                st.caption(f"{vacancy['department_name']} · {vacancy['location_name']} · {vacancy['employment_type']} · {vacancy['openings']} opening(s)")
                st.write(vacancy.get("job_description") or "Role details will be shared by our recruitment team.")
                with st.expander("View job description & requirements"):
                    st.write("**Responsibilities / description**")
                    st.write(vacancy.get("job_description") or "To be discussed.")
                    st.write("**Required qualifications / skills**")
                    st.write(vacancy.get("required_qualifications") or "Relevant education, skills and experience.")
                if st.button("Apply for this job", key=f"applicant_apply_job_{vacancy['vacancy_id']}", use_container_width=True):
                    st.session_state.applicant_selected_vacancy = vacancy["vacancy_id"]
                    st.session_state.active_page = "Applicant Portal"
                    st.rerun()

    with tabs[2]:
        st.markdown("### Apply for a Job")
        vacancies = get_rows(
            """SELECT vacancy_id,job_title FROM job_vacancies
               WHERE vacancy_status='Open' ORDER BY job_title"""
        )
        if not vacancies:
            st.info("There are currently no open vacancies to apply for.")
        else:
            vacancy_map = {f"{v['job_title']} · #{v['vacancy_id']}": v['vacancy_id'] for v in vacancies}
            selected_id = st.session_state.get("applicant_selected_vacancy")
            selected_label = next((k for k,v in vacancy_map.items() if v == selected_id), next(iter(vacancy_map)))
            existing_resume = get_rows(
                """SELECT resume_filename,resume_mime_type,resume_file
                   FROM recruitment_candidates WHERE candidate_id=%s AND applicant_user_id=%s""",
                (candidate["candidate_id"], user["user_id"]),
            )
            if existing_resume and existing_resume[0].get("resume_file"):
                st.success(f"Resume already uploaded: {existing_resume[0].get('resume_filename') or 'Resume file'}")
                st.caption("You can keep this resume or upload a replacement below.")
                st.download_button(
                    "View / download my uploaded resume",
                    data=bytes(existing_resume[0]["resume_file"]),
                    file_name=existing_resume[0].get("resume_filename") or "my_resume",
                    mime=existing_resume[0].get("resume_mime_type") or "application/octet-stream",
                    key="applicant_existing_resume_download",
                )
            else:
                st.warning("No resume is currently saved to your applicant profile. Please upload one before submitting an application.")

            resume = st.file_uploader(
                "Upload resume or replace existing resume (PDF, DOC or DOCX)",
                type=["pdf","doc","docx"],
                key="applicant_resume_upload_v2",
                help="Maximum file size: 5 MB.",
            )
            if resume is not None:
                valid_preview, preview_data = _valid_applicant_resume(resume)
                if valid_preview:
                    st.success(f"Selected and ready to upload: {resume.name} · {len(preview_data):,} bytes")
                else:
                    st.error(preview_data)

            with st.form("applicant_apply_form_v2", clear_on_submit=False):
                vacancy_label = st.selectbox(
                    "Select vacancy *", list(vacancy_map),
                    index=list(vacancy_map).index(selected_label),
                )
                phone = st.text_input("Mobile number", value=candidate.get("phone") or "")
                submitted = st.form_submit_button("Submit application", use_container_width=True)
            if submitted:
                valid, resume_data = _valid_applicant_resume(resume)
                if not valid:
                    st.error(resume_data)
                elif resume is None and not (existing_resume and existing_resume[0].get("resume_file")):
                    st.error("Please upload your resume before submitting.")
                else:
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        vacancy_id = vacancy_map[vacancy_label]
                        if resume is not None:
                            cur.execute(
                                """UPDATE recruitment_candidates
                                   SET phone=%s,resume_reference=%s,resume_filename=%s,
                                       resume_mime_type=%s,resume_file=%s,candidate_status='Applied'
                                   WHERE candidate_id=%s AND applicant_user_id=%s""",
                                (phone.strip() or None, resume.name, resume.name,
                                 resume.type or "application/octet-stream", resume_data,
                                 candidate["candidate_id"], user["user_id"]),
                            )
                        else:
                            cur.execute(
                                """UPDATE recruitment_candidates SET phone=%s,candidate_status='Applied'
                                   WHERE candidate_id=%s AND applicant_user_id=%s""",
                                (phone.strip() or None, candidate["candidate_id"], user["user_id"]),
                            )
                        cur.execute(
                            """INSERT INTO job_applications (vacancy_id,candidate_id)
                               VALUES (%s,%s)""",
                            (vacancy_id, candidate["candidate_id"]),
                        )
                        conn.commit()
                        st.success("Your application has been submitted successfully. Your resume is attached to your candidate profile.")
                        st.session_state.pop("applicant_selected_vacancy", None)
                        st.rerun()
                    except mysql.connector.IntegrityError as error:
                        conn.rollback()
                        if getattr(error, "errno", None) == 1062:
                            st.error("You have already applied for this vacancy.")
                        else:
                            st.error(f"Could not submit application: {error}")
                    except Exception as error:
                        conn.rollback()
                        st.error(f"Could not submit application: {error}")
                    finally:
                        cur.close()
                        conn.close()

    with tabs[3]:
        st.markdown("### My Applications")
        rows = get_rows(
            """SELECT v.job_title,v.employment_type,d.department_name,l.location_name,
                      a.application_status,a.applied_at,a.interview_date,
                      c.resume_filename,c.resume_file,c.resume_mime_type
               FROM job_applications a JOIN job_vacancies v ON v.vacancy_id=a.vacancy_id
               JOIN departments d ON d.department_id=v.department_id
               JOIN locations l ON l.location_id=v.location_id
               JOIN recruitment_candidates c ON c.candidate_id=a.candidate_id
               WHERE a.candidate_id=%s ORDER BY a.applied_at DESC""",
            (candidate["candidate_id"],),
        )
        if rows:
            display_rows = []
            for row in rows:
                display_rows.append({
                    "Job title": row["job_title"],
                    "Employment type": row["employment_type"],
                    "Department": row["department_name"],
                    "Location": row["location_name"],
                    "Application status": row["application_status"],
                    "Applied on": row["applied_at"],
                    "Interview date": row["interview_date"],
                    "Resume": "Uploaded ✓" if row.get("resume_file") else "Not uploaded",
                    "Resume filename": row.get("resume_filename") or "—",
                })
            st.dataframe(display_rows, use_container_width=True, hide_index=True)
            for idx, row in enumerate(rows):
                with st.container(border=True):
                    st.markdown(f"**{row['job_title']}** · {row['application_status']}")
                    if row.get("resume_file"):
                        st.success(f"Resume uploaded: {row.get('resume_filename') or 'Resume file'}")
                        st.download_button(
                            "View / download submitted resume",
                            data=bytes(row["resume_file"]),
                            file_name=row.get("resume_filename") or "my_resume",
                            mime=row.get("resume_mime_type") or "application/octet-stream",
                            key=f"applicant_resume_download_{idx}",
                        )
                    else:
                        st.error("No resume is attached to your candidate profile.")
        else:
            st.info("You have not submitted any applications yet.")

    with tabs[4]:
        st.markdown("### Discover HR Nexus")
        company_tabs = st.tabs(["About the Company","Vision & Mission","Products & Services","Company Structure","Company Culture","Working Hours","Key Contacts"])
        with company_tabs[0]:
            st.markdown("## About HR Nexus")
            st.write("HR Nexus is an illustrative Indian technology and people-operations company founded in 2018. We build practical digital products that help organisations manage people, payroll and workplace operations with clarity.")
            st.write("Our journey began with a small team in Hyderabad focused on simplifying everyday HR processes. Today, our demo story represents a growing, collaborative company serving organisations across India.")
        with company_tabs[1]:
            st.markdown("## Vision & Mission")
            st.write("**Vision:** Make work more human through thoughtful technology.")
            st.write("**Mission:** Build secure, intuitive and accessible digital solutions that simplify work for employees, managers and organisations.")
        with company_tabs[2]:
            st.markdown("## Products & Services")
            st.write("**HR Nexus Platform:** Employee records, attendance, leave, payroll, recruitment and performance workflows.")
            st.write("**Digital Transformation:** Workflow automation, analytics dashboards and integrations.")
            st.write("**Advisory & Enablement:** HR process design, implementation and user enablement.")
        with company_tabs[3]:
            st.markdown("## Company Structure")
            st.write("**Leadership:** Ananya Rao — Managing Director; Arjun Menon — Chief Technology Officer; Kavya Iyer — Head of People Operations.")
            st.write("**Departments:** Engineering, Product & Design, People Operations, Finance, Customer Success and Business Operations.")
            st.write("These names and roles are illustrative demo content.")
        with company_tabs[4]:
            st.markdown("## Company Culture")
            st.write("We value integrity, empathy, inclusion, customer focus, learning, accountability and teamwork. Teams work in an open, collaborative environment with regular knowledge sharing, mentorship and continuous feedback.")
        with company_tabs[5]:
            st.markdown("## Working Hours")
            st.write("Monday to Friday, 9:30 AM–6:30 PM IST. Lunch break: 1:00 PM–2:00 PM. Weekends are generally non-working days, subject to role and business needs.")
        with company_tabs[6]:
            st.markdown("## Key Contacts")
            st.dataframe([
                {"Function":"People Operations / HR","Contact":"Kavya Iyer","Email":"careers@hrnexus.example","Phone":"+91 40 4000 2100"},
                {"Function":"Talent Acquisition","Contact":"Meera Nair","Email":"talent@hrnexus.example","Phone":"+91 40 4000 2101"},
                {"Function":"Engineering","Contact":"Arjun Menon","Email":"engineering@hrnexus.example","Phone":"+91 40 4000 2102"},
                {"Function":"Business Operations","Contact":"Rahul Deshmukh","Email":"operations@hrnexus.example","Phone":"+91 40 4000 2103"},
            ], use_container_width=True, hide_index=True)
            st.caption("All company details and contacts on this page are fictional demo data.")

def login_screen():
    styles()
    if st.session_state.get("applicant_register_mode", False):
        applicant_registration_screen()
        return
    st.write("")
    left, right = st.columns([1.05, .95], gap="large")
    with left:
        st.markdown("""
        <div class="login-brand">
          <div style="font-size:27px;color:#E4C77F">♟ &nbsp; <b>HR Nexus</b></div>
          <div style="font-size:10px;color:#C9CDE4">HR & PAYROLL MANAGEMENT</div>
          <h1>People first.<br>Progress together.</h1>
          <p>One connected workspace to support your people, simplify HR operations and bring workforce information together.</p>
          <p style="margin-top:35px;color:#E4C77F">✦ &nbsp; Employee management<br>✦ &nbsp; Attendance & leave<br>✦ &nbsp; Payroll & analytics<br>✦ &nbsp; Careers & opportunities</p>
        </div>""", unsafe_allow_html=True)
    with right:
        st.markdown('<div class="login-card">', unsafe_allow_html=True)
        st.markdown("### Sign in to HR Nexus")
        st.caption("Employees and HR teams use their existing credentials. Applicants can create a separate careers account.")
        show = st.checkbox("Show password")
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter username")
            password = st.text_input("Password", type="default" if show else "password", placeholder="Enter password")
            submitted = st.form_submit_button("Sign in  →", use_container_width=True)
        if submitted:
            if not username.strip() or not password:
                st.error("Please enter both username and password.")
            else:
                account = authenticate_user(username, password)
                if account:
                    st.session_state.user = account
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.error("Invalid username or password, or the account is inactive.")
        st.divider()
        st.markdown("**Applying for a role at HR Nexus?**")
        st.write("Create an applicant account to explore vacancies, upload your resume and track your applications.")
        if st.button("Create applicant account", use_container_width=True, type="primary"):
            st.session_state.applicant_register_mode = True
            st.rerun()
        st.caption("Applicant accounts are isolated from internal employee and HR workspaces.")
        st.markdown("</div>", unsafe_allow_html=True)


def ensure_manager_role():
    """Create the Manager system role without changing existing role IDs or users."""
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("INSERT IGNORE INTO roles (role_name) VALUES (%s)", ("Manager",))
        cursor.execute("INSERT IGNORE INTO roles (role_name) VALUES (%s)", ("Applicant",))
        connection.commit()
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def manager_access_page(user):
    """Allow Administrators to promote/demote employee-linked user accounts."""
    if user.get("role") != "Administrator":
        st.error("Only an Administrator can manage system role assignments.")
        return
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · ACCESS CONTROL</div>'
        '<h1>Manager Access</h1><p>Assign the Manager system role to an employee account. '
        'Managers retain all employee self-service features.</p></div>', unsafe_allow_html=True
    )
    try:
        role_rows = get_rows("SELECT role_id, role_name FROM roles WHERE role_name IN ('Manager','Employee')")
        role_ids = {r["role_name"]: r["role_id"] for r in role_rows}
        if "Manager" not in role_ids or "Employee" not in role_ids:
            st.error("Manager or Employee role is missing. Refresh the application to initialise roles.")
            return
        accounts = get_rows(
            """SELECT u.user_id,u.username,u.role_id,r.role_name,e.employee_id,
                      e.employee_code,e.first_name,e.last_name
               FROM users u JOIN roles r ON r.role_id=u.role_id
               LEFT JOIN employees e ON e.employee_id=u.employee_id
               WHERE u.is_active=TRUE ORDER BY e.first_name,e.last_name,u.username"""
        )
        eligible = [a for a in accounts if a.get("employee_id") and a["role_name"] in ("Employee", "Manager")]
        if not eligible:
            st.info("No active employee-linked Employee or Manager accounts were found.")
            return
        labels = {
            f"{a['employee_code'] or 'No employee code'} · {a['first_name']} {a['last_name']} · @{a['username']} · {a['role_name']}": a
            for a in eligible
        }
        st.markdown("#### Assign or remove Manager access")
        selected = st.selectbox("Employee account", list(labels), key="manager_access_account")
        account = labels[selected]
        target_role = "Employee" if account["role_name"] == "Manager" else "Manager"
        st.write(f"Current role: **{account['role_name']}**")
        st.caption("This changes only the selected login's system role. It does not change the employee's job title, salary, department, attendance, leave, or payroll history.")
        if st.button(f"Change role to {target_role}", type="primary", use_container_width=True):
            connection = get_connection()
            cursor = None
            try:
                cursor = connection.cursor()
                cursor.execute("UPDATE users SET role_id=%s WHERE user_id=%s AND is_active=TRUE", (role_ids[target_role], account["user_id"]))
                if cursor.rowcount != 1:
                    raise ValueError("The account was not updated. Refresh and try again.")
                connection.commit()
                st.success(f"{account['first_name']} {account['last_name']}'s role is now {target_role}. They should sign out and sign in again for the new navigation to load.")
                st.rerun()
            except Exception as error:
                connection.rollback()
                st.error(f"Could not update the role: {error}")
            finally:
                if cursor is not None:
                    cursor.close()
                connection.close()
        st.markdown("#### Current employee and manager accounts")
        st.dataframe([
            {"Employee": f"{a['first_name']} {a['last_name']}", "Employee Code": a["employee_code"], "Username": a["username"], "System Role": a["role_name"]}
            for a in eligible
        ], use_container_width=True, hide_index=True)
    except Exception as error:
        st.error(f"Unable to load Manager access settings: {error}")


def sidebar(user):
    with st.sidebar:
        st.markdown("""
        <div class="brand"><div class="brand-mark">♟</div>
          <div class="brand-name">HR Nexus</div>
          <div class="brand-sub">HR & Payroll Management</div></div>""", unsafe_allow_html=True)
        pending_page = st.session_state.pop("dashboard_pending_page", None)
        if pending_page:
            st.session_state.active_page = pending_page
            # Set the widget key before st.radio is instantiated on this rerun.
            st.session_state.nav_radio = pending_page
        if user["role"] in ("Administrator", "HR Manager"):
            pages = ["Dashboard", "Employees", "Departments & Locations", "Attendance", "Leave", "Payroll", "Reports", "Recruitment & Exit Management", "Performance Management", "Training & Development", "Change Password"]
            if user["role"] == "Administrator":
                pages.insert(-1, "Manager Access")
        else:
            # Manager is an employee role with employee self-service, not an HR administrator.
            pages = ["Dashboard", "My Profile", "My Attendance", "My Leave", "My Payslips", "Documents", "Performance Management", "Training & Development", "Change Password"]
        if st.session_state.active_page not in pages:
            st.session_state.active_page = "Dashboard"
        selected = st.radio("NAVIGATION", pages, key="nav_radio", label_visibility="collapsed",
                            format_func=lambda p: {
                                "Dashboard":"▦   Dashboard", "Employees":"♙   Employees", "Departments & Locations":"⌂   Departments & Locations",
                                "Attendance":"▣   Attendance", "Leave":"✈   Leave",
                                "Payroll":"▤   Payroll", "Reports":"▥   Reports",
                                "Recruitment & Exit Management":"♙   Recruitment & Exit Management", "Manager Access":"♟   Manager Access", "Performance Management":"★   Performance Management", "Training & Development":"✦   Training & Development", "My Profile":"♙   My Profile",
                                "My Attendance":"▣   My Attendance", "My Leave":"✈   My Leave",
                                "My Payslips":"▤   My Payslips", "Documents":"▧   Documents", "Change Password":"🔒   Change Password"
                            }.get(p,p))
        st.session_state.active_page = selected
        st.markdown(f"""
        <div class="profile-box"><div class="profile-name">◉ &nbsp; {html.escape(user['name'])}</div>
        <div class="profile-role">{html.escape(user['role'])}</div></div>""", unsafe_allow_html=True)
        if st.button("↪  Log out", use_container_width=True):
            logout()
    return selected


def admin_dashboard(user):
    """Administrator dashboard styled as a modern, compact HR analytics workspace."""
    today = date.today()
    month_start = today.replace(day=1)

    def safe_rows(query, params=()):
        try:
            return get_rows(query, params)
        except mysql.connector.Error:
            return []

    workforce_rows = safe_rows(
        """SELECT COUNT(*) AS total,
                  SUM(CASE WHEN employment_status='Active' THEN 1 ELSE 0 END) AS active,
                  SUM(CASE WHEN employment_status='Inactive' THEN 1 ELSE 0 END) AS inactive,
                  SUM(CASE WHEN date_of_joining >= %s AND date_of_joining <= %s THEN 1 ELSE 0 END) AS new_this_month
           FROM employees""",
        (month_start, today),
    )
    workforce = workforce_rows[0] if workforce_rows else {}
    total = int(workforce.get("total") or 0)
    active = int(workforce.get("active") or 0)
    inactive = int(workforce.get("inactive") or 0)
    new_this_month = int(workforce.get("new_this_month") or 0)

    attendance_rows = safe_rows(
        """SELECT
              SUM(CASE WHEN attendance_status='Present' THEN 1 ELSE 0 END) AS present_count,
              SUM(CASE WHEN attendance_status='Absent' THEN 1 ELSE 0 END) AS absent_count,
              SUM(CASE WHEN attendance_status='Half Day' THEN 1 ELSE 0 END) AS half_day_count,
              SUM(CASE WHEN attendance_status='On Leave' THEN 1 ELSE 0 END) AS leave_count
           FROM attendance WHERE attendance_date=%s""",
        (today,),
    )
    attendance = attendance_rows[0] if attendance_rows else {}
    present = int(attendance.get("present_count") or 0)
    absent = int(attendance.get("absent_count") or 0)
    half = int(attendance.get("half_day_count") or 0)
    on_leave = int(attendance.get("leave_count") or 0)
    recorded = present + absent + half + on_leave
    attendance_pct = ((present + half * .5) / recorded * 100) if recorded else 0

    pending_leave_rows = safe_rows(
        "SELECT COUNT(*) AS total FROM leave_requests WHERE request_status='Pending'"
    )
    pending_salary_rows = safe_rows(
        "SELECT COUNT(*) AS total FROM employee_salary_structures WHERE approval_status='Pending'"
    )
    pending_leave = int((pending_leave_rows[0].get("total") or 0) if pending_leave_rows else 0)
    pending_salary = int((pending_salary_rows[0].get("total") or 0) if pending_salary_rows else 0)
    pending_total = pending_leave + pending_salary

    # Attendance trend for the current month
    trend_rows = safe_rows(
        """SELECT attendance_date,
                  SUM(CASE WHEN attendance_status='Present' THEN 1 ELSE 0 END) AS present_count,
                  SUM(CASE WHEN attendance_status='Absent' THEN 1 ELSE 0 END) AS absent_count,
                  SUM(CASE WHEN attendance_status='On Leave' THEN 1 ELSE 0 END) AS leave_count
           FROM attendance
           WHERE attendance_date BETWEEN %s AND %s
           GROUP BY attendance_date ORDER BY attendance_date""",
        (month_start, today),
    )
    trend_labels = [str(row["attendance_date"]) for row in trend_rows]
    trend_present = [int(row["present_count"] or 0) for row in trend_rows]
    trend_absent = [int(row["absent_count"] or 0) for row in trend_rows]
    trend_leave = [int(row["leave_count"] or 0) for row in trend_rows]

    department_rows = safe_rows(
        """SELECT d.department_name AS department, COUNT(e.employee_id) AS headcount
           FROM departments d
           LEFT JOIN employees e ON e.department_id=d.department_id
                AND e.employment_status='Active'
           WHERE d.is_active=TRUE
           GROUP BY d.department_id,d.department_name
           ORDER BY headcount DESC,d.department_name"""
    )
    location_rows = safe_rows(
        """SELECT l.location_name AS location, COUNT(e.employee_id) AS headcount
           FROM locations l
           LEFT JOIN employees e ON e.location_id=l.location_id
                AND e.employment_status='Active'
           WHERE l.is_active=TRUE
           GROUP BY l.location_id,l.location_name
           ORDER BY headcount DESC,l.location_name"""
    )
    employee_rows = safe_rows(
        """SELECT e.employee_code AS `Employee ID`,
                  CONCAT(e.first_name,' ',e.last_name) AS `Employee Name`,
                  COALESCE(e.job_title,'—') AS `Job Title`,
                  COALESCE(d.department_name,'—') AS `Department`,
                  COALESCE(l.location_name,'—') AS `Location`,
                  e.employment_status AS `Status`
           FROM employees e
           LEFT JOIN departments d ON d.department_id=e.department_id
           LEFT JOIN locations l ON l.location_id=e.location_id
           ORDER BY e.date_of_joining DESC,e.employee_id DESC
           LIMIT 8"""
    )
    latest_payroll_rows = safe_rows(
        """SELECT pr.payroll_month,pr.payroll_year,
                  COALESCE(SUM(pd.net_salary),0) AS net_payroll,
                  COUNT(pd.payroll_detail_id) AS employee_count
           FROM payroll_runs pr
           LEFT JOIN payroll_details pd ON pd.payroll_run_id=pr.payroll_run_id
           WHERE pr.run_status='Processed'
           GROUP BY pr.payroll_run_id,pr.payroll_month,pr.payroll_year
           ORDER BY pr.payroll_year DESC,pr.payroll_month DESC LIMIT 1"""
    )
    latest_payroll = latest_payroll_rows[0] if latest_payroll_rows else None
    recruitment_rows = safe_rows(
        """SELECT
              COUNT(*) AS applications,
              SUM(CASE WHEN application_status IN ('Applied','Screening') THEN 1 ELSE 0 END) AS in_review,
              SUM(CASE WHEN application_status IN ('Shortlisted','Interview') THEN 1 ELSE 0 END) AS shortlisted,
              SUM(CASE WHEN application_status IN ('Selected','Hired') THEN 1 ELSE 0 END) AS selected_count
           FROM job_applications"""
    )
    recruitment = recruitment_rows[0] if recruitment_rows else {}
    recruitment_total = int(recruitment.get("applications") or 0)
    recruitment_review = int(recruitment.get("in_review") or 0)
    recruitment_shortlisted = int(recruitment.get("shortlisted") or 0)
    recruitment_selected = int(recruitment.get("selected_count") or 0)

    learning_rows = safe_rows(
        """SELECT
              (SELECT COUNT(*) FROM training_programs) AS programmes,
              (SELECT COUNT(*) FROM training_programs WHERE programme_status='Completed') AS completed_programmes,
              (SELECT COUNT(*) FROM training_enrolments WHERE enrolment_status IN ('Approved','In Progress','Completed')) AS participants,
              (SELECT COUNT(*) FROM training_enrolments WHERE enrolment_status='Completed') AS completed_enrolments"""
    )
    learning = learning_rows[0] if learning_rows else {}
    learning_programmes = int(learning.get("programmes") or 0)
    learning_completed_programmes = int(learning.get("completed_programmes") or 0)
    learning_participants = int(learning.get("participants") or 0)
    learning_completed_enrolments = int(learning.get("completed_enrolments") or 0)

    open_jobs_rows = safe_rows("SELECT COUNT(*) AS total FROM job_vacancies WHERE vacancy_status='Open'")
    training_rows = safe_rows("SELECT COUNT(*) AS total FROM training_programs WHERE programme_status='Completed'")
    open_jobs = int((open_jobs_rows[0].get("total") or 0) if open_jobs_rows else 0)
    completed_training = int((training_rows[0].get("total") or 0) if training_rows else 0)

    first_name = html.escape((user.get("name") or "Administrator").split()[0])
    st.markdown(
        f"""
        <style>
        .block-container {{padding-top:1.15rem;padding-bottom:2rem;max-width:1600px;}}
        .adm-shell {{background:linear-gradient(145deg,#f1f4fc 0%,#f7f4ff 52%,#edf8fb 100%);border-radius:24px;padding:18px 19px 20px;}}
        .adm-head {{display:flex;align-items:center;justify-content:space-between;gap:14px;background:linear-gradient(110deg,#fff 0%,#f9fbff 100%);border:1px solid #e3eaf4;border-radius:17px;padding:16px 20px;margin-bottom:14px;box-shadow:0 8px 24px rgba(47,57,112,.06);}}
        .adm-brand {{font-size:11px;letter-spacing:1.5px;font-weight:800;color:#51617c;}}
        .adm-title {{font-size:25px;font-weight:800;color:#17243d;margin-top:5px;}}
        .adm-sub {{font-size:11px;color:#7a879b;margin-top:3px;}}
        .adm-date {{font-size:11px;font-weight:700;color:#465675;background:#edf2fb;padding:8px 11px;border-radius:10px;white-space:nowrap;}}
        .adm-card {{background:#fff;border:1px solid #e6ebf2;border-radius:16px;padding:15px 16px;box-shadow:0 7px 20px rgba(35,55,90,.055);height:100%;}}
        .adm-kpi-label {{font-size:10px;font-weight:750;letter-spacing:.45px;color:#7d8798;text-transform:uppercase;}}
        .adm-kpi-value {{font-size:27px;font-weight:800;color:#1c2942;line-height:1.2;margin-top:7px;}}
        .adm-kpi-note {{font-size:10px;color:#8a94a5;margin-top:5px;}}
        .adm-icon {{float:right;width:32px;height:32px;border-radius:11px;display:flex;align-items:center;justify-content:center;font-size:16px;background:#f0edff;color:#7658d6;}}
        .adm-section {{font-size:15px;font-weight:800;color:#26344d;margin:4px 0 2px;}}
        .adm-caption {{font-size:10px;color:#8a94a5;margin-bottom:9px;}}
        .adm-statusline {{display:flex;justify-content:space-between;gap:8px;font-size:10px;color:#66748b;margin:9px 0 5px;}}
        .adm-track {{height:8px;border-radius:20px;background:#edf1f6;overflow:hidden;display:flex;}}
        .adm-active {{height:100%;background:linear-gradient(90deg,#7759e8,#9b7cf5);}}
        .adm-inactive {{height:100%;background:linear-gradient(90deg,#21b9c1,#64d6d0);}}
        .adm-dot {{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:5px;}}
        .adm-small {{font-size:10px;color:#8290a4;}}
        .trend-card {{position:relative;overflow:hidden;background:#fff;border:1px solid #e6eaf3;border-radius:17px;padding:15px 16px;box-shadow:0 8px 22px rgba(35,55,90,.055);}}
        .trend-card:before {{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--accent);}}
        .trend-head {{display:flex;align-items:center;gap:10px;margin-bottom:10px;}}
        .trend-icon {{width:36px;height:36px;display:flex;align-items:center;justify-content:center;border-radius:12px;background:var(--tint);font-size:18px;color:var(--accent);}}
        .trend-title {{font-size:13px;font-weight:800;color:#26344d;}}
        .trend-sub {{font-size:9px;color:#8a94a5;margin-top:2px;}}
        .trend-number {{font-size:24px;font-weight:850;letter-spacing:-.7px;color:#202c49;line-height:1.15;}}
        .trend-unit {{font-size:10px;font-weight:600;color:#8b94a8;margin-left:5px;}}
        .trend-foot {{font-size:9px;color:#8a94a5;margin-top:8px;}}
        .trend-bar {{height:9px;background:#eff1f7;border-radius:20px;overflow:hidden;display:flex;margin:5px 0 2px;}}
        .trend-legend {{display:flex;justify-content:space-between;gap:6px;font-size:9px;color:#6d7890;margin-top:7px;}}
        .trend-chip {{display:inline-block;border-radius:20px;padding:4px 7px;font-size:8px;font-weight:800;}}
        .trend-mini {{background:#f7f8fc;border-radius:11px;padding:8px 9px;min-height:52px;}}
        .trend-mini b {{display:block;font-size:15px;color:#27334f;margin-top:3px;}}
        .trend-mini span {{font-size:8px;color:#818ba0;}}
        .adm-quick {{background:linear-gradient(135deg,#fff,#f8f9ff);border:1px solid #e5e9f3;border-radius:13px;padding:13px 14px;box-shadow:0 5px 15px rgba(35,55,90,.04);}}
        .adm-small {{font-size:10px;color:#8290a4;}}
        </style>
        <div class="adm-shell">
          <div class="adm-head">
            <div><div class="adm-brand">HR NEXUS · ADMINISTRATOR OVERVIEW</div>
              <div class="adm-title">Good day, {first_name} ✦</div>
              <div class="adm-sub">Your organisation at a glance. Here's what needs attention today.</div>
            </div>
            <div class="adm-date">▦ &nbsp; {today.strftime("%d %b %Y")}</div>
          </div>
        """,
        unsafe_allow_html=True,
    )

    # Three summary cards plus the employee status card in the same visual row.
    c1, c2, c3, c4 = st.columns([1, 1, 1, 1.45], gap="small")
    kpis = [
        (c1, "Total employees", f"{total:,}", "All employee records", "♟", "#eeeaff", "#8064e8"),
        (c2, "New employees", f"{new_this_month:,}", "Joined this month", "✦", "#e6fbfb", "#18aeb4"),
        (c3, "Inactive employees", f"{inactive:,}", "Not currently active", "◌", "#fff0f0", "#e47d82"),
    ]
    for col, label, value, note, symbol, bg, fg in kpis:
        with col:
            st.markdown(
                f'<div class="adm-card"><span class="adm-icon" style="background:{bg};color:{fg}">{symbol}</span>'
                f'<div class="adm-kpi-label">{label}</div><div class="adm-kpi-value">{value}</div>'
                f'<div class="adm-kpi-note">{note}</div></div>',
                unsafe_allow_html=True,
            )
    with c4:
        active_pct = active / total * 100 if total else 0
        inactive_pct = inactive / total * 100 if total else 0
        st.markdown(
            f'<div class="adm-card"><div class="adm-kpi-label">Employee status</div>'
            f'<div class="adm-kpi-value">{active:,} <span style="font-size:11px;color:#8994a5;font-weight:600">active employees</span></div>'
            f'<div class="adm-track" style="margin-top:13px"><div class="adm-active" style="width:{active_pct:.1f}%"></div>'
            f'<div class="adm-inactive" style="width:{inactive_pct:.1f}%"></div></div>'
            f'<div class="adm-statusline"><span><i class="adm-dot" style="background:#8064e8"></i>Active {active_pct:.1f}%</span>'
            f'<span><i class="adm-dot" style="background:#27c4c7"></i>Inactive {inactive_pct:.1f}%</span></div></div>',
            unsafe_allow_html=True,
        )

    main, side = st.columns([1.78, 1], gap="small")
    with main:
        with st.container(border=True, gap="small"):
            st.markdown(
                '<div style="display:flex;justify-content:space-between;align-items:center;gap:10px">'
                '<div><div class="adm-section">Workforce distribution</div>'
                '<div class="adm-caption">Active employees by department and location</div></div>'
                '<span class="trend-chip" style="background:#eeeaff;color:#7356dc">DEPARTMENT × LOCATION</span></div>',
                unsafe_allow_html=True,
            )
            # One combined stacked chart: each bar is a department; each colour is a location.
            chart_departments = safe_rows(
                """SELECT d.department_name AS department, l.location_name AS location,
                          COUNT(e.employee_id) AS headcount
                   FROM departments d
                   CROSS JOIN locations l
                   LEFT JOIN employees e ON e.department_id=d.department_id
                        AND e.location_id=l.location_id AND e.employment_status='Active'
                   WHERE d.is_active=TRUE AND l.is_active=TRUE
                   GROUP BY d.department_id,d.department_name,l.location_id,l.location_name
                   ORDER BY d.department_name,l.location_name"""
            )
            dept_names = list(dict.fromkeys(str(r.get("department") or "Unassigned") for r in chart_departments))
            location_names = list(dict.fromkeys(str(r.get("location") or "Unassigned") for r in chart_departments))
            chart_matrix = {
                dept: {loc: 0 for loc in location_names}
                for dept in dept_names
            }
            for row in chart_departments:
                dept = str(row.get("department") or "Unassigned")
                loc = str(row.get("location") or "Unassigned")
                chart_matrix.setdefault(dept, {})[loc] = int(row.get("headcount") or 0)
            location_palette = ["#8064E8", "#20B8C0", "#F08A91", "#E5A23B", "#5B9BE8", "#8BCB8F", "#B17BD6", "#E18AB5"]
            dept_totals = {dept: sum(chart_matrix[dept].values()) for dept in dept_names}
            workforce_total = sum(dept_totals.values())
            if dept_names and location_names:
                chart_w, chart_h = 900, 470
                left_pad, right_pad, top_pad, bottom_pad = 48, 18, 24, 68
                plot_w = chart_w-left_pad-right_pad
                plot_h = chart_h-top_pad-bottom_pad
                max_total = max(list(dept_totals.values()) + [1])
                scale_max = max(5, int((max_total*1.2+4)//5)*5)
                group_w = plot_w/max(1,len(dept_names))
                bar_w = min(48,max(18,group_w*.48))
                grid = "".join(
                    f'<line x1="{left_pad}" y1="{top_pad+plot_h*k/4:.1f}" x2="{chart_w-right_pad}" y2="{top_pad+plot_h*k/4:.1f}" stroke="#e8ecf4" stroke-dasharray="4 5"/>'
                    f'<text x="{left_pad-9}" y="{top_pad+plot_h*k/4+4:.1f}" text-anchor="end" font-size="11" font-weight="600" fill="#8792a6">{int(scale_max*(4-k)/4)}</text>'
                    for k in range(5)
                )
                bars = []
                labels = []
                for idx, dept in enumerate(dept_names[:10]):
                    x = left_pad+group_w*(idx+.5)-bar_w/2
                    y_bottom = top_pad+plot_h
                    for loc_idx, loc in enumerate(location_names):
                        val = chart_matrix.get(dept, {}).get(loc, 0)
                        if not val:
                            continue
                        h = val/scale_max*plot_h
                        y = y_bottom-h
                        colour = location_palette[loc_idx % len(location_palette)]
                        bars.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="3" fill="{colour}"/>')
                        y_bottom = y
                    total_dept = dept_totals[dept]
                    labels.append(
                        f'<text x="{x+bar_w/2:.1f}" y="{y_bottom-7:.1f}" text-anchor="middle" font-size="11" font-weight="800" fill="#35415d">{total_dept}</text>'
                        f'<text x="{x+bar_w/2:.1f}" y="{chart_h-27}" text-anchor="middle" font-size="10" font-weight="600" fill="#77839a">{html.escape(dept[:13])}</text>'
                    )
                svg = f'<svg viewBox="0 0 {chart_w} {chart_h}" width="100%" role="img" aria-label="Stacked workforce distribution by department and location">{grid}{"".join(bars)}{"".join(labels)}</svg>'
                st.markdown(svg, unsafe_allow_html=True)
                legend_html = '<div style="display:flex;gap:12px;flex-wrap:wrap;margin:2px 0 10px">'
                for idx, loc in enumerate(location_names):
                    colour = location_palette[idx % len(location_palette)]
                    legend_html += f'<span style="display:flex;align-items:center;gap:5px;font-size:10px;color:#65728a"><i style="width:9px;height:9px;border-radius:3px;background:{colour};display:inline-block"></i>{html.escape(loc)}</span>'
                legend_html += '</div>'
                st.markdown(legend_html, unsafe_allow_html=True)
                st.markdown(
                    f'<div style="display:flex;align-items:center;justify-content:space-between;gap:10px;'
                    f'background:linear-gradient(110deg,#f0ebff,#e7fbfb);border:1px solid #e6e8f4;border-radius:13px;padding:12px 14px">'
                    f'<div><div style="font-size:10px;font-weight:800;color:#6e62aa">TOTAL ACTIVE WORKFORCE</div>'
                    f'<div style="font-size:27px;font-weight:900;color:#293653">{workforce_total:,}</div>'
                    f'<div style="font-size:10px;color:#7d899d">{len(dept_names)} departments · {len(location_names)} locations</div></div>'
                    f'<div style="font-size:27px">✦</div></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.info("Add active departments and locations and assign employees to see the combined workforce distribution.")
    with side:
        # Recruitment: colourful funnel-like stage bars based on recorded applications.
        review_pct = recruitment_review / recruitment_total * 100 if recruitment_total else 0
        shortlist_pct = recruitment_shortlisted / recruitment_total * 100 if recruitment_total else 0
        selected_pct = recruitment_selected / recruitment_total * 100 if recruitment_total else 0
        st.markdown(
            '<div class="trend-card" style="--accent:#8064E8;--tint:#F0EBFF">'
            '<div class="trend-head"><div class="trend-icon">✦</div><div><div class="trend-title">Recruitment pipeline</div>'
            '<div class="trend-sub">From application to selection</div></div>'
            '<span style="margin-left:auto" class="trend-chip" style="background:#f0ebff;color:#7658d6">TALENT</span></div>'
            f'<div class="trend-number">{recruitment_total:,}<span class="trend-unit">applications received</span></div>'
            f'<div class="trend-bar"><span style="width:{min(review_pct,100):.1f}%;background:#8064e8"></span>'
            f'<span style="width:{min(shortlist_pct,100):.1f}%;background:#23bec4"></span>'
            f'<span style="width:{min(selected_pct,100):.1f}%;background:#f28b96"></span></div>',
            unsafe_allow_html=True,
        )
        for label, value, pct, color in [
            ("In review", recruitment_review, review_pct, "#8064E8"),
            ("Shortlisted / interview", recruitment_shortlisted, shortlist_pct, "#23BEC4"),
            ("Selected", recruitment_selected, selected_pct, "#F28B96"),
        ]:
            st.markdown(
                f'<div class="adm-statusline"><span><i class="adm-dot" style="background:{color}"></i>{label}</span>'
                f'<b>{value:,} <span style="color:#929bb0;font-weight:500">{pct:.0f}%</span></b></div>',
                unsafe_allow_html=True,
            )
        if recruitment_total == 0:
            st.markdown('<div class="trend-foot">Publish a vacancy and receive applications to activate this pipeline.</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        training_pct = learning_completed_enrolments / learning_participants * 100 if learning_participants else 0
        remaining_training_pct = max(0, 100-training_pct)
        st.markdown(
            '<div class="trend-card" style="--accent:#16B8C0;--tint:#E5FAFA">'
            '<div class="trend-head"><div class="trend-icon">◎</div><div><div class="trend-title">Learning & development</div>'
            '<div class="trend-sub">Building skills across the organisation</div></div></div>'
            '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">'
            f'<div class="trend-mini"><span>TRAINING PROGRAMMES</span><b>{learning_programmes:,}</b></div>'
            f'<div class="trend-mini"><span>COMPLETED PROGRAMMES</span><b>{learning_completed_programmes:,}</b></div></div>'
            f'<div style="display:flex;align-items:center;gap:16px;margin-top:14px;min-height:104px">'
            f'<div style="width:94px;height:94px;border-radius:50%;background:conic-gradient(#18b9c1 0 {training_pct:.1f}%,#e9eaf4 {training_pct:.1f}% 100%);'
            'display:flex;align-items:center;justify-content:center;flex-shrink:0;box-shadow:0 5px 14px rgba(22,185,193,.12)">'
            '<div style="width:68px;height:68px;border-radius:50%;background:white;display:flex;align-items:center;justify-content:center;'
            f'font-size:17px;font-weight:900;color:#26344d">{training_pct:.0f}%</div></div>'
            f'<div style="flex:1"><div style="font-size:10px;font-weight:750;color:#526078">Employee learning completion</div>'
            f'<div style="font-size:9px;color:#8a94a5;margin-top:3px">{learning_completed_enrolments:,} of {learning_participants:,} approved enrolments completed</div>'
            f'<div class="trend-bar" style="margin-top:8px"><span style="width:{training_pct:.1f}%;background:linear-gradient(90deg,#16b8c0,#69d8c9)"></span></div></div></div>',
            unsafe_allow_html=True,
        )
        if learning_participants == 0:
            st.markdown('<div class="trend-foot">Employee participation insights appear as employees enrol in programmes.</div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            '<div class="trend-card" style="--accent:#F07F91;--tint:#FFF0F2;background:linear-gradient(135deg,#fff 0%,#fff9fa 100%)">'
            '<div class="trend-head"><div class="trend-icon">₹</div><div><div class="trend-title">Payroll snapshot</div>'
            '<div class="trend-sub">Latest processed payroll</div></div>'
            '<span style="margin-left:auto" class="trend-chip" style="background:#fff0f2;color:#d56a7b">PAYROLL</span></div>',
            unsafe_allow_html=True,
        )
        if latest_payroll:
            payroll_period = f'{latest_payroll["payroll_month"]} {latest_payroll["payroll_year"]}'
            st.markdown(
                f'<div class="trend-number" style="color:#d7657b">₹ {float(latest_payroll["net_payroll"] or 0):,.0f}</div>'
                f'<div class="trend-foot">Net salary disbursed · {html.escape(str(payroll_period))}</div>'
                '<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px">'
                f'<div class="trend-mini" style="background:#fff0f2"><span>EMPLOYEES PAID</span><b>{int(latest_payroll["employee_count"] or 0):,}</b></div>'
                f'<div class="trend-mini" style="background:#fff6e9"><span>PENDING SALARY APPROVALS</span><b>{pending_salary:,}</b></div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="trend-number" style="color:#d7657b">—</div>'
                '<div class="trend-foot">No processed payroll run yet. Finalised payroll insights will appear here.</div>',
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    st.write("")
    employees_col, right_col = st.columns([2.05, 1], gap="small")
    with employees_col:
        # Keep the heading and employee table inside one Streamlit container so
        # the white panel background extends behind the complete table.
        with st.container(border=True, height=380):
            st.markdown(
                '<div class="adm-section">Employees</div>'
                '<div class="adm-caption">Recently joined and updated employee records</div>',
                unsafe_allow_html=True,
            )
            if employee_rows:
                st.dataframe(employee_rows, use_container_width=True, hide_index=True, height=300)
            else:
                st.info("Employee records will appear here once added.")

    with right_col:
        latest_payroll_display = (
            "₹ " + format(float(latest_payroll["net_payroll"] or 0), ",.0f")
            if latest_payroll else "—"
        )
        glance_items = [
            ("Present", present, "#20B8C0", "#E7FBFB"),
            ("Absent", absent, "#F07F91", "#FFF0F2"),
            ("On leave", on_leave, "#8064E8", "#F0EBFF"),
            ("Pending approvals", pending_total, "#E5A23B", "#FFF5E5"),
            ("Open vacancies", open_jobs, "#5B9BE8", "#EDF5FF"),
            ("Completed training", completed_training, "#20B8A5", "#E8FAF5"),
            ("Latest processed payroll", latest_payroll_display, "#8064E8", "#F3F0FF"),
        ]
        glance_rows = []
        for label, value, accent, tint in glance_items:
            glance_rows.append(
                f'<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;'
                f'padding:11px 12px;border:1px solid {accent}22;border-radius:10px;'
                f'background:linear-gradient(90deg,{tint} 0%,#ffffff 88%);min-height:39px">'
                f'<span style="display:flex;align-items:center;gap:9px;font-size:12px;font-weight:650;color:#64718a">'
                f'<i style="display:inline-block;width:7px;height:7px;border-radius:50%;background:{accent}"></i>'
                f'{html.escape(str(label))}</span>'
                f'<b style="font-size:13px;font-weight:850;color:#293653;text-align:right">{html.escape(str(value))}</b>'
                f'</div>'
            )
        st.markdown(
            '<div style="box-sizing:border-box;width:100%;height:380px;min-height:380px;'
            'background:#ffffff;border:1px solid #e4e8f0;border-radius:16px;'
            'padding:18px 17px 16px;display:flex;flex-direction:column;'
            'box-shadow:0 5px 18px rgba(39,55,87,.045)">'
            '<div style="margin-bottom:15px">'
            '<div style="font-size:16px;font-weight:850;color:#293653">Today at a glance</div>'
            '<div style="font-size:11px;color:#8b95a7;margin-top:4px">Key people operations indicators</div>'
            '</div>'
            '<div style="display:flex;flex:1;min-height:0;flex-direction:column;justify-content:space-between;gap:8px">'
            + "".join(glance_rows) +
            '</div></div>',
            unsafe_allow_html=True,
        )


    st.write("")
    st.markdown('<div class="adm-section">Quick access</div><div class="adm-caption">Open frequently used administrator areas</div>', unsafe_allow_html=True)
    quick_items = [
        ("♟", "Employee Directory", "People records", "Employees", "#8064E8", "#F0EBFF"),
        ("◷", "Attendance Management", "Daily attendance", "Attendance", "#20B8C0", "#E7FBFB"),
        ("✈", "Leave Management", "Leave requests", "Leave", "#E47D82", "#FFF0F2"),
        ("▤", "Payroll Management", "Salary and payroll", "Payroll", "#E5A23B", "#FFF5E5"),
    ]
    quick_cols = st.columns(4, gap="small")
    for col, item in zip(quick_cols, quick_items):
        icon, label, note, target, accent, tint = item
        with col:
            st.markdown(
                f'<div style="background:linear-gradient(135deg,{tint},#ffffff);border:1px solid {accent}33;'
                f'border-radius:13px 13px 0 0;padding:11px 12px 5px">'
                f'<span style="display:inline-flex;width:30px;height:30px;border-radius:10px;align-items:center;'
                f'justify-content:center;background:#fff;color:{accent};font-size:16px;font-weight:800">{icon}</span>'
                f'<div style="font-size:12px;font-weight:850;color:#26344d;margin-top:7px">{label}</div>'
                f'<div style="font-size:10px;color:#7f8ba1;margin-top:3px">{note}</div></div>',
                unsafe_allow_html=True,
            )
            def _quick_access_navigation(page):
                # Do not mutate the radio widget's key from a button callback.
                # sidebar() consumes this pending target before creating the radio.
                st.session_state.dashboard_pending_page = page

            st.button(
                "Open →",
                key=f"admin_quick_{target.lower()}",
                use_container_width=True,
                on_click=_quick_access_navigation,
                args=(target,),
            )



def generate_employee_code(cursor, department_code, location_code):
    """
    Generate the next organisation-wide employee number.
    The sequence row is locked until the employee transaction commits.
    """
    cursor.execute(
        """
        SELECT next_sequence_number
        FROM employee_code_sequence
        WHERE sequence_id = 1
        FOR UPDATE
        """
    )
    sequence_row = cursor.fetchone()
    if sequence_row is None:
        raise RuntimeError("The global employee sequence has not been initialised.")

    sequence_number = int(sequence_row[0])
    employee_code = (
        f"{department_code.upper()}-{location_code.upper()}-{sequence_number:04d}"
    )

    cursor.execute(
        """
        UPDATE employee_code_sequence
        SET next_sequence_number = %s
        WHERE sequence_id = 1
        """,
        (sequence_number + 1,)
    )
    return employee_code


def create_employee_record(employee_data):
    """
    Generate the code and insert the employee in one transaction.
    If insertion fails, the sequence increment is rolled back as well.
    """
    connection = get_connection()
    cursor = None
    try:
        connection.start_transaction()
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT department_code
            FROM departments
            WHERE department_id = %s AND is_active = TRUE
            """,
            (employee_data["department_id"],)
        )
        department = cursor.fetchone()
        if not department or not department[0]:
            raise ValueError("Select an active department with a configured prefix.")

        cursor.execute(
            """
            SELECT location_code
            FROM locations
            WHERE location_id = %s AND is_active = TRUE
            """,
            (employee_data["location_id"],)
        )
        location = cursor.fetchone()
        if not location or not location[0]:
            raise ValueError("Select an active location with a configured prefix.")

        employee_code = generate_employee_code(cursor, department[0], location[0])

        cursor.execute(
            """
            INSERT INTO employees (
                employee_code, first_name, last_name, date_of_birth, gender,
                email, phone, address, emergency_contact_name,
                emergency_contact_phone, department_id, location_id,
                job_title, date_of_joining, employment_status
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Active'
            )
            """,
            (
                employee_code,
                employee_data["first_name"].strip(),
                employee_data["last_name"].strip(),
                employee_data["date_of_birth"],
                employee_data["gender"],
                employee_data["email"].strip().lower(),
                employee_data["phone"].strip() or None,
                employee_data["address"].strip() or None,
                employee_data["emergency_contact_name"].strip() or None,
                employee_data["emergency_contact_phone"].strip() or None,
                employee_data["department_id"],
                employee_data["location_id"],
                employee_data["job_title"].strip() or None,
                employee_data["date_of_joining"],
            )
        )

        connection.commit()
        return employee_code
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()



def update_employee_record(employee_id, employee_data):
    """Update employee details and rebuild the code using current prefixes, preserving its number."""
    connection = get_connection()
    cursor = None
    try:
        connection.start_transaction()
        cursor = connection.cursor()
        cursor.execute(
            """SELECT e.employee_code, d.department_code, l.location_code
               FROM employees e
               JOIN departments d ON d.department_id = %s
               JOIN locations l ON l.location_id = %s
               WHERE e.employee_id = %s
               FOR UPDATE""",
            (employee_data["department_id"], employee_data["location_id"], employee_id),
        )
        code_row = cursor.fetchone()
        if not code_row or not code_row[1] or not code_row[2]:
            raise ValueError("The selected department and location must both have configured prefixes.")
        match = re.search(r"-(\d+)$", str(code_row[0] or ""))
        if not match:
            raise ValueError("The current employee code has no numeric suffix; no profile changes were saved.")
        updated_employee_code = f"{code_row[1].upper()}-{code_row[2].upper()}-{match.group(1)}"
        cursor.execute(
            """
            UPDATE employees
            SET employee_code=%s,
                first_name=%s,
                last_name=%s,
                date_of_birth=%s,
                gender=%s,
                email=%s,
                phone=%s,
                address=%s,
                emergency_contact_name=%s,
                emergency_contact_phone=%s,
                department_id=%s,
                location_id=%s,
                job_title=%s,
                date_of_joining=%s,
                employment_status=%s
            WHERE employee_id=%s
            """,
            (
                updated_employee_code,
                employee_data["first_name"].strip(),
                employee_data["last_name"].strip(),
                employee_data["date_of_birth"],
                employee_data["gender"],
                employee_data["email"].strip().lower(),
                employee_data["phone"].strip() or None,
                employee_data["address"].strip() or None,
                employee_data["emergency_contact_name"].strip() or None,
                employee_data["emergency_contact_phone"].strip() or None,
                employee_data["department_id"],
                employee_data["location_id"],
                employee_data["job_title"].strip() or None,
                employee_data["date_of_joining"],
                employee_data["employment_status"],
                employee_id,
            ),
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def fetch_employee_profile(employee_id):
    rows = get_rows(
        """
        SELECT e.employee_id, e.employee_code, e.first_name, e.last_name,
               e.date_of_birth, e.gender, e.email, e.phone, e.address,
               e.emergency_contact_name, e.emergency_contact_phone,
               e.department_id, e.location_id, e.job_title,
               e.date_of_joining, e.employment_status,
               d.department_name, l.location_name
        FROM employees e
        LEFT JOIN departments d ON d.department_id = e.department_id
        LEFT JOIN locations l ON l.location_id = e.location_id
        WHERE e.employee_id = %s
        LIMIT 1
        """,
        (employee_id,),
    )
    return rows[0] if rows else None


def employee_management_page():
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · PEOPLE OPERATIONS</div>'
        '<h1>Employee Management</h1>'
        '<p>Create employee records with a permanent numeric employee number and configured department/location prefixes.</p></div>',
        unsafe_allow_html=True
    )

    add_tab, directory_tab, profile_tab = st.tabs(["Add Employee", "Employee Directory", "View / Edit Profile"])

    with add_tab:
        st.markdown("#### Personal and employment details")
        try:
            departments = get_rows(
                """
                SELECT department_id, department_name, department_code
                FROM departments
                WHERE is_active = TRUE AND department_code IS NOT NULL
                ORDER BY department_name
                """
            )
            locations = get_rows(
                """
                SELECT location_id, location_name, location_code
                FROM locations
                WHERE is_active = TRUE
                ORDER BY location_name
                """
            )
        except mysql.connector.Error as error:
            st.error(f"Could not load department/location options: {error}")
            departments, locations = [], []

        if not departments or not locations:
            st.warning(
                "Before adding employees, configure at least one active department "
                "with a prefix and one active location."
            )
        else:
            department_labels = {
                f"{row['department_name']} ({row['department_code']})": row["department_id"]
                for row in departments
            }
            location_labels = {
                f"{row['location_name']} ({row['location_code']})": row["location_id"]
                for row in locations
            }

            with st.form("create_employee_form", clear_on_submit=True):
                st.markdown("**Personal information**")
                col1, col2 = st.columns(2)
                first_name = col1.text_input("First name *")
                last_name = col2.text_input("Last name *")
                col3, col4 = st.columns(2)
                email = col3.text_input("Work email *")
                phone = col4.text_input("Phone number")
                col5, col6 = st.columns(2)
                date_of_birth = col5.date_input(
                    "Date of birth", value=None, min_value=date(1900, 1, 1)
                )
                gender = col6.selectbox(
                    "Gender",
                    ["Prefer not to say", "Female", "Male", "Other"]
                )
                address = st.text_area("Address")

                st.markdown("**Employment information**")
                col7, col8 = st.columns(2)
                department_label = col7.selectbox(
                    "Department *", list(department_labels.keys())
                )
                location_label = col8.selectbox(
                    "Location *", list(location_labels.keys())
                )
                col9, col10 = st.columns(2)
                job_title = col9.text_input("Job title")
                joining_date = col10.date_input("Date of joining", value=date.today())

                st.markdown("**Emergency contact**")
                col11, col12 = st.columns(2)
                emergency_name = col11.text_input("Emergency contact name")
                emergency_phone = col12.text_input("Emergency contact phone")

                st.caption(
                    "Employee code is generated automatically after saving. "
                    "It cannot be manually entered or edited."
                )
                submitted = st.form_submit_button(
                    "Create Employee", use_container_width=True
                )

            if submitted:
                if not first_name.strip() or not last_name.strip() or not email.strip():
                    st.error("First name, last name and work email are required.")
                elif "@" not in email or "." not in email.rsplit("@", 1)[-1]:
                    st.error("Enter a valid work email address.")
                else:
                    employee_data = {
                        "first_name": first_name,
                        "last_name": last_name,
                        "email": email,
                        "phone": phone,
                        "date_of_birth": date_of_birth,
                        "gender": gender,
                        "address": address,
                        "department_id": department_labels[department_label],
                        "location_id": location_labels[location_label],
                        "job_title": job_title,
                        "date_of_joining": joining_date,
                        "emergency_contact_name": emergency_name,
                        "emergency_contact_phone": emergency_phone,
                    }
                    try:
                        generated_code = create_employee_record(employee_data)
                        st.success(
                            f"Employee created successfully. Employee code: {generated_code}"
                        )
                    except mysql.connector.IntegrityError as error:
                        if getattr(error, "errno", None) == 1062:
                            st.error(
                                "An employee with this email or generated code already exists. "
                                "No sequence number was consumed."
                            )
                        else:
                            st.error(f"Database rejected the employee record: {error}")
                    except (mysql.connector.Error, ValueError, RuntimeError) as error:
                        st.error(f"Could not create employee: {error}")

    with directory_tab:
        st.markdown("#### Employee directory")
        try:
            employees = get_rows(
                """
                SELECT e.employee_id, e.employee_code, e.first_name, e.last_name,
                       e.email, e.job_title, e.employment_status,
                       d.department_name, l.location_name
                FROM employees e
                LEFT JOIN departments d ON d.department_id = e.department_id
                LEFT JOIN locations l ON l.location_id = e.location_id
                ORDER BY e.employee_id DESC
                """
            )
            if employees:
                search_text = st.text_input(
                    "Search employees", placeholder="Search by name, code or email"
                ).strip().lower()
                filtered = [
                    employee for employee in employees
                    if not search_text or search_text in " ".join(
                        str(employee.get(field) or "")
                        for field in (
                            "employee_code", "first_name", "last_name", "email",
                            "department_name", "location_name"
                        )
                    ).lower()
                ]
                st.caption(f"{len(filtered)} employee record(s)")
                st.dataframe(
                    [
                        {
                            "Employee code": row["employee_code"],
                            "Name": f"{row['first_name']} {row['last_name']}",
                            "Email": row["email"],
                            "Job title": row["job_title"] or "",
                            "Department": row["department_name"] or "",
                            "Location": row["location_name"] or "",
                            "Status": row["employment_status"] or "",
                        }
                        for row in filtered
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("No employee records have been created yet.")
        except mysql.connector.Error as error:
            st.error(f"Could not load employee directory: {error}")



    with profile_tab:
        st.markdown("#### Select an employee")
        try:
            employee_choices = get_rows(
                """
                SELECT employee_id, employee_code, first_name, last_name
                FROM employees
                ORDER BY first_name, last_name
                """
            )
            if not employee_choices:
                st.info("Create an employee record before opening a profile.")
            else:
                employee_labels = {
                    f"{row['employee_code']} · {row['first_name']} {row['last_name']}": row["employee_id"]
                    for row in employee_choices
                }
                selected_label = st.selectbox(
                    "Employee",
                    list(employee_labels.keys()),
                    key="profile_employee_selector",
                )
                selected_id = employee_labels[selected_label]
                profile = fetch_employee_profile(selected_id)

                if profile:
                    st.markdown("---")
                    p1, p2, p3 = st.columns(3)
                    p1.metric("Employee code", profile["employee_code"])
                    p2.metric("Database ID", profile["employee_id"])
                    p3.metric("Employment status", profile["employment_status"] or "Not set")
                    st.caption(
                        "The numeric employee number and database ID are permanent. The department and location prefixes follow the configured values."
                    )

                    with st.form(f"edit_employee_profile_{selected_id}"):
                        st.markdown("**Personal information**")
                        c1, c2 = st.columns(2)
                        edit_first = c1.text_input("First name *", value=profile["first_name"] or "")
                        edit_last = c2.text_input("Last name *", value=profile["last_name"] or "")
                        c3, c4 = st.columns(2)
                        edit_email = c3.text_input("Work email *", value=profile["email"] or "")
                        edit_phone = c4.text_input("Phone number", value=profile["phone"] or "")
                        c5, c6 = st.columns(2)
                        edit_dob = c5.date_input(
                            "Date of birth",
                            value=profile["date_of_birth"],
                            min_value=date(1900, 1, 1),
                            key=f"profile_dob_{selected_id}",
                        )
                        gender_options = ["Prefer not to say", "Female", "Male", "Other"]
                        current_gender = profile["gender"] or "Prefer not to say"
                        if current_gender not in gender_options:
                            gender_options.append(current_gender)
                        edit_gender = c6.selectbox(
                            "Gender",
                            gender_options,
                            index=gender_options.index(current_gender),
                        )
                        edit_address = st.text_area("Address", value=profile["address"] or "")

                        st.markdown("**Employment information**")
                        departments = get_rows(
                            """
                            SELECT department_id, department_name, department_code
                            FROM departments
                            WHERE is_active = TRUE OR department_id = %s
                            ORDER BY department_name
                            """,
                            (profile["department_id"],),
                        )
                        locations = get_rows(
                            """
                            SELECT location_id, location_name, location_code
                            FROM locations
                            WHERE is_active = TRUE OR location_id = %s
                            ORDER BY location_name
                            """,
                            (profile["location_id"],),
                        )
                        department_labels = {
                            f"{row['department_name']} ({row['department_code'] or 'No prefix'})": row["department_id"]
                            for row in departments
                        }
                        location_labels = {
                            f"{row['location_name']} ({row['location_code'] or 'No prefix'})": row["location_id"]
                            for row in locations
                        }
                        dept_current = next(
                            (label for label, value in department_labels.items()
                             if value == profile["department_id"]),
                            None,
                        )
                        loc_current = next(
                            (label for label, value in location_labels.items()
                             if value == profile["location_id"]),
                            None,
                        )
                        c7, c8 = st.columns(2)
                        edit_department_label = c7.selectbox(
                            "Department",
                            list(department_labels.keys()),
                            index=list(department_labels.keys()).index(dept_current) if dept_current else 0,
                        )
                        edit_location_label = c8.selectbox(
                            "Location",
                            list(location_labels.keys()),
                            index=list(location_labels.keys()).index(loc_current) if loc_current else 0,
                        )
                        c9, c10 = st.columns(2)
                        edit_job_title = c9.text_input("Job title", value=profile["job_title"] or "")
                        edit_joining_date = c10.date_input(
                            "Date of joining",
                            value=profile["date_of_joining"] or date.today(),
                            key=f"profile_joining_{selected_id}",
                        )
                        status_options = ["Active", "Inactive", "On Leave", "Terminated"]
                        current_status = profile["employment_status"] or "Active"
                        edit_status = st.selectbox(
                            "Employment status",
                            status_options,
                            index=status_options.index(current_status)
                            if current_status in status_options else 0,
                        )

                        st.markdown("**Emergency contact**")
                        c11, c12 = st.columns(2)
                        edit_emergency_name = c11.text_input(
                            "Emergency contact name",
                            value=profile["emergency_contact_name"] or "",
                        )
                        edit_emergency_phone = c12.text_input(
                            "Emergency contact phone",
                            value=profile["emergency_contact_phone"] or "",
                        )
                        save_profile = st.form_submit_button(
                            "Save profile changes",
                            use_container_width=True,
                        )

                    if save_profile:
                        if not edit_first.strip() or not edit_last.strip() or not edit_email.strip():
                            st.error("First name, last name and work email are required.")
                        elif "@" not in edit_email or "." not in edit_email.rsplit("@", 1)[-1]:
                            st.error("Enter a valid work email address.")
                        else:
                            updated_data = {
                                "first_name": edit_first,
                                "last_name": edit_last,
                                "email": edit_email,
                                "phone": edit_phone,
                                "date_of_birth": edit_dob,
                                "gender": edit_gender,
                                "address": edit_address,
                                "department_id": department_labels[edit_department_label],
                                "location_id": location_labels[edit_location_label],
                                "job_title": edit_job_title,
                                "date_of_joining": edit_joining_date,
                                "employment_status": edit_status,
                                "emergency_contact_name": edit_emergency_name,
                                "emergency_contact_phone": edit_emergency_phone,
                            }
                            try:
                                update_employee_record(selected_id, updated_data)
                                st.success(
                                    "Employee profile updated. The department/location prefixes were refreshed and the numeric employee number was preserved."
                                )
                                st.rerun()
                            except mysql.connector.IntegrityError as error:
                                if getattr(error, "errno", None) == 1062:
                                    st.error("That work email is already assigned to another employee.")
                                else:
                                    st.error(f"Database rejected the update: {error}")
                            except mysql.connector.Error as error:
                                st.error(f"Could not update employee profile: {error}")
                else:
                    st.error("The selected employee record could not be found.")
        except mysql.connector.Error as error:
            st.error(f"Could not load employee profiles: {error}")



def attendance_management_page(user):
    """Administrator/HR Manager attendance entry and organisation-wide history."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to manage attendance.")
        return

    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · PEOPLE OPERATIONS</div>'
        '<h1>Attendance Management</h1>'
        '<p>Record and review daily employee attendance.</p></div>',
        unsafe_allow_html=True,
    )
    employees = get_rows(
        """SELECT employee_id, employee_code, first_name, last_name
           FROM employees ORDER BY first_name, last_name"""
    )
    if not employees:
        st.info("Create employee records before recording attendance.")
        return

    employee_labels = {
        f"{row['employee_code']} · {row['first_name']} {row['last_name']}": row["employee_id"]
        for row in employees
    }
    record_tab, history_tab = st.tabs(["Record / Update Attendance", "Attendance History"])

    with record_tab:
        st.markdown("#### Daily attendance entry")
        with st.form("attendance_entry_form"):
            selected_employee = st.selectbox("Employee", list(employee_labels.keys()))
            attendance_date = st.date_input("Attendance date", value=date.today())
            status = st.selectbox("Attendance status", ["Present", "Absent", "Half Day", "On Leave"])
            c1, c2 = st.columns(2)
            check_in = c1.time_input("Check-in time", value=None)
            check_out = c2.time_input("Check-out time", value=None)
            remarks = st.text_area("Remarks", max_chars=500)
            submitted = st.form_submit_button("Save attendance", use_container_width=True)

        if submitted:
            employee_id = employee_labels[selected_employee]
            if status in ("Absent", "On Leave"):
                check_in_value = None
                check_out_value = None
            else:
                check_in_value = check_in
                check_out_value = check_out
            if check_in_value and check_out_value and check_out_value <= check_in_value:
                st.error("Check-out time must be later than check-in time.")
            else:
                connection = None
                cursor = None
                try:
                    connection = get_connection()
                    cursor = connection.cursor()
                    cursor.execute(
                        """INSERT INTO attendance
                           (employee_id, attendance_date, check_in_time, check_out_time,
                            attendance_status, remarks, recorded_by)
                           VALUES (%s, %s, %s, %s, %s, %s, %s)
                           ON DUPLICATE KEY UPDATE
                             check_in_time = VALUES(check_in_time),
                             check_out_time = VALUES(check_out_time),
                             attendance_status = VALUES(attendance_status),
                             remarks = VALUES(remarks),
                             recorded_by = VALUES(recorded_by)""",
                        (employee_id, attendance_date, check_in_value, check_out_value,
                         status, remarks.strip() or None, user["user_id"]),
                    )
                    connection.commit()
                    st.success("Attendance saved successfully.")
                except mysql.connector.Error as error:
                    if connection:
                        connection.rollback()
                    st.error(f"Could not save attendance: {error}")
                finally:
                    if cursor:
                        cursor.close()
                    if connection and connection.is_connected():
                        connection.close()

    with history_tab:
        st.markdown("#### Attendance records")
        c1, c2 = st.columns(2)
        start_date = c1.date_input("From date", value=date.today().replace(day=1), key="attendance_from")
        end_date = c2.date_input("To date", value=date.today(), key="attendance_to")
        if start_date > end_date:
            st.error("From date cannot be later than To date.")
        else:
            records = get_rows(
                """SELECT a.attendance_date, e.employee_code,
                          CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                          a.check_in_time, a.check_out_time, a.attendance_status,
                          a.remarks, u.username AS recorded_by
                   FROM attendance a
                   JOIN employees e ON e.employee_id = a.employee_id
                   JOIN users u ON u.user_id = a.recorded_by
                   WHERE a.attendance_date BETWEEN %s AND %s
                   ORDER BY a.attendance_date DESC, e.first_name, e.last_name""",
                (start_date, end_date),
            )
            if records:
                st.dataframe(records, use_container_width=True, hide_index=True)
            else:
                st.info("No attendance records found for this date range.")


def employee_attendance_page(user):
    """Read-only attendance view scoped to the signed-in employee account."""
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · SELF SERVICE</div>'
        '<h1>My Attendance</h1><p>View your attendance history.</p></div>',
        unsafe_allow_html=True,
    )
    records = get_rows(
        """SELECT a.attendance_date, a.check_in_time, a.check_out_time,
                  a.attendance_status, a.remarks
           FROM attendance a
           JOIN users u ON u.employee_id = a.employee_id
           WHERE u.user_id = %s
           ORDER BY a.attendance_date DESC""",
        (user["user_id"],),
    )
    if records:
        st.dataframe(records, use_container_width=True, hide_index=True)
    else:
        st.info("No attendance records are available yet.")


def count_working_days(start_date, end_date):
    """Count inclusive Monday-Friday dates; public holidays are not excluded yet."""
    if end_date < start_date:
        raise ValueError("End date cannot be earlier than start date.")
    days = 0
    current = start_date
    while current <= end_date:
        if current.weekday() < 5:
            days += 1
        current += timedelta(days=1)
    return days


def get_employee_id_for_user(user):
    rows = get_rows(
        "SELECT employee_id FROM users WHERE user_id=%s AND is_active=TRUE LIMIT 1",
        (user["user_id"],),
    )
    return rows[0]["employee_id"] if rows else None


def leave_balance_rows(employee_id, leave_year):
    """Calculate balances from requests; pending requests reserve days."""
    types = get_rows(
        """SELECT leave_type_id, leave_type_code, leave_type_name,
                  annual_entitlement_days, is_paid, carry_forward_policy
           FROM leave_types WHERE is_active=TRUE ORDER BY leave_type_id"""
    )
    result = []
    for leave_type in types:
        if not leave_type["is_paid"]:
            continue
        totals = get_rows(
            """SELECT
                 COALESCE(SUM(CASE WHEN request_status='Approved' THEN total_days ELSE 0 END),0) AS used_days,
                 COALESCE(SUM(CASE WHEN request_status='Pending' THEN total_days ELSE 0 END),0) AS pending_days
               FROM leave_requests
               WHERE employee_id=%s AND leave_type_id=%s
                 AND YEAR(start_date)=%s AND YEAR(end_date)=%s""",
            (employee_id, leave_type["leave_type_id"], leave_year, leave_year),
        )[0]
        used = float(totals["used_days"] or 0)
        pending = float(totals["pending_days"] or 0)
        entitlement = float(leave_type["annual_entitlement_days"] or 0)
        result.append({
            "Leave type": leave_type["leave_type_name"],
            "Annual entitlement": entitlement,
            "Used": used,
            "Pending": pending,
            "Available": entitlement - used - pending,
        })
    return result


def employee_leave_page(user):
    """Employee self-service: apply for leave and view own balances/history."""
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · SELF SERVICE</div>'
        '<h1>My Leave</h1><p>Apply for leave and track your leave balances and requests.</p></div>',
        unsafe_allow_html=True,
    )
    employee_id = get_employee_id_for_user(user)
    if not employee_id:
        st.error("Your login is not linked to an employee record. Please contact HR.")
        return

    current_year = date.today().year
    st.subheader(f"Leave balances · {current_year}")
    try:
        balances = leave_balance_rows(employee_id, current_year)
        if balances:
            st.dataframe(balances, use_container_width=True, hide_index=True)
        else:
            st.info("No paid leave types are currently configured.")

        types = get_rows(
            """SELECT leave_type_id, leave_type_name, is_paid
               FROM leave_types WHERE is_active=TRUE ORDER BY leave_type_name"""
        )
        if not types:
            st.warning("HR has not configured any active leave types yet.")
            return
        st.subheader("Apply for leave")
        labels = {row["leave_type_name"]: row for row in types}
        with st.form("employee_leave_application_form", clear_on_submit=True):
            leave_label = st.selectbox("Leave type", list(labels))
            c1, c2 = st.columns(2)
            # Allow employees to request leave for past or future dates.
            # HR can review the request; the form must not silently restrict
            # the date range to today or later.
            start_date = c1.date_input(
                "From date",
                value=date.today(),
                key="employee_leave_start_date",
                help="Select the first day of your leave. Past and future dates are allowed.",
            )
            end_date = c2.date_input(
                "To date",
                value=date.today(),
                key="employee_leave_end_date",
                help="Select the last day of your leave. It must be on or after the From date.",
            )
            reason = st.text_area("Reason")
            submit = st.form_submit_button("Submit leave request", use_container_width=True)
        if submit:
            leave_type = labels[leave_label]
            if start_date.year != end_date.year:
                st.error("For now, a leave request must fall within one calendar year. Submit separate requests for different years.")
            elif start_date > end_date:
                st.error("The end date cannot be earlier than the start date.")
            elif not reason.strip():
                st.error("Please provide a reason for your leave request.")
            else:
                requested_days = count_working_days(start_date, end_date)
                if requested_days <= 0:
                    st.error("The selected date range contains no working days (Monday-Friday).")
                else:
                    overlap = get_rows(
                        """SELECT leave_request_id FROM leave_requests
                           WHERE employee_id=%s AND request_status IN ('Pending','Approved')
                             AND start_date <= %s AND end_date >= %s LIMIT 1""",
                        (employee_id, end_date, start_date),
                    )
                    if overlap:
                        st.error("This date range overlaps an existing pending or approved leave request.")
                    else:
                        if leave_type["is_paid"]:
                            balance = next((b for b in leave_balance_rows(employee_id, start_date.year)
                                            if b["Leave type"] == leave_label), None)
                            if balance and requested_days > balance["Available"]:
                                st.error(f"Insufficient available balance. Available: {balance['Available']:.2f} days.")
                                return
                        connection = get_connection()
                        cursor = None
                        try:
                            cursor = connection.cursor()
                            cursor.execute(
                                """INSERT INTO leave_requests
                                   (employee_id, leave_type_id, start_date, end_date,
                                    total_days, reason, request_status)
                                   VALUES (%s,%s,%s,%s,%s,%s,'Pending')""",
                                (employee_id, leave_type["leave_type_id"], start_date,
                                 end_date, requested_days, reason.strip()),
                            )
                            connection.commit()
                            st.success(f"Leave request submitted for {requested_days} working day(s).")
                            st.rerun()
                        except Exception:
                            connection.rollback()
                            raise
                        finally:
                            if cursor:
                                cursor.close()
                            connection.close()

        st.subheader("My leave request history")
        history = get_rows(
            """SELECT lt.leave_type_name AS `Leave type`, start_date AS `From`,
                      end_date AS `To`, total_days AS `Working days`,
                      request_status AS `Status`, approval_remarks AS `HR remarks`
               FROM leave_requests lr JOIN leave_types lt ON lt.leave_type_id=lr.leave_type_id
               WHERE lr.employee_id=%s ORDER BY lr.created_at DESC""",
            (employee_id,),
        )
        if history:
            st.dataframe(history, use_container_width=True, hide_index=True)
        else:
            st.info("You have not submitted any leave requests yet.")
    except mysql.connector.Error as error:
        st.error(f"Could not load leave information: {error}")


def leave_management_page(user):
    """Administrator/HR Manager leave policy and request approval workspace."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to manage leave requests.")
        return
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · PEOPLE OPERATIONS</div>'
        '<h1>Leave Management</h1><p>Configure leave types and review employee leave applications.</p></div>',
        unsafe_allow_html=True,
    )
    policy_tab, requests_tab = st.tabs(["Leave Types & Policy", "Pending Requests"])
    with policy_tab:
        st.caption("Annual entitlements use the calendar year. Working days exclude Saturdays and Sundays.")
        try:
            types = get_rows(
                """SELECT leave_type_id, leave_type_name, annual_entitlement_days,
                          is_paid, carry_forward_policy, max_carry_forward_days, is_active
                   FROM leave_types ORDER BY leave_type_id"""
            )
            for item in types:
                with st.expander(item["leave_type_name"], expanded=False):
                    with st.form(f"edit_leave_type_{item['leave_type_id']}"):
                        entitlement = st.number_input(
                            "Annual entitlement (days)", min_value=0.0, max_value=365.0,
                            value=float(item["annual_entitlement_days"]), step=0.5,
                        )
                        policy_options = ["Configurable", "Not Allowed", "All Unused", "Capped"]
                        policy = st.selectbox(
                            "Carry-forward policy", policy_options,
                            index=policy_options.index(item["carry_forward_policy"]),
                        )
                        cap = st.number_input(
                            "Maximum carry-forward days (used for Capped policy)",
                            min_value=0.0, max_value=365.0,
                            value=float(item["max_carry_forward_days"] or 0), step=0.5,
                        )
                        active = st.checkbox("Active", value=bool(item["is_active"]))
                        save = st.form_submit_button("Save leave type")
                    if save:
                        if policy == "Capped" and cap <= 0:
                            st.error("Enter a carry-forward cap greater than zero.")
                        else:
                            connection = get_connection()
                            cursor = None
                            try:
                                cursor = connection.cursor()
                                cursor.execute(
                                    """UPDATE leave_types SET annual_entitlement_days=%s,
                                       carry_forward_policy=%s, max_carry_forward_days=%s,
                                       is_active=%s WHERE leave_type_id=%s""",
                                    (entitlement, policy, cap if policy == "Capped" else None,
                                     active, item["leave_type_id"]),
                                )
                                connection.commit()
                                st.success("Leave type updated.")
                                st.rerun()
                            except Exception:
                                connection.rollback()
                                raise
                            finally:
                                if cursor:
                                    cursor.close()
                                connection.close()
            st.info("Carry-forward settings are configurable here. Automated year-end carry-forward processing will be implemented in a later step.")
        except mysql.connector.Error as error:
            st.error(f"Could not load leave types: {error}")

    with requests_tab:
        try:
            pending = get_rows(
                """SELECT lr.leave_request_id, lr.employee_id, lr.leave_type_id,
                          e.employee_code, CONCAT(e.first_name,' ',e.last_name) AS employee_name,
                          lt.leave_type_name, lt.is_paid AS leave_is_paid, lr.start_date, lr.end_date, lr.total_days,
                          lr.reason
                   FROM leave_requests lr
                   JOIN employees e ON e.employee_id=lr.employee_id
                   JOIN leave_types lt ON lt.leave_type_id=lr.leave_type_id
                   WHERE lr.request_status='Pending'
                   ORDER BY lr.created_at ASC"""
            )
            if not pending:
                st.info("There are no pending leave requests.")
            for request in pending:
                with st.container(border=True):
                    st.markdown(f"**{request['employee_name']}** · {request['employee_code']}")
                    st.write(f"{request['leave_type_name']} · {request['start_date']} to {request['end_date']} · {request['total_days']} working day(s)")
                    st.write(f"Reason: {request['reason']}")
                    remarks = st.text_input("Approval remarks (optional)", key=f"leave_remarks_{request['leave_request_id']}")
                    approve_col, reject_col = st.columns(2)
                    if approve_col.button("Approve", key=f"approve_leave_{request['leave_request_id']}", use_container_width=True):
                        if request["leave_is_paid"]:
                            balance = next((b for b in leave_balance_rows(request["employee_id"], request["start_date"].year)
                                            if b["Leave type"] == request["leave_type_name"]), None)
                            if balance and balance["Available"] < 0:
                                st.error("Cannot approve: insufficient available leave balance.")
                                continue
                        connection = get_connection()
                        cursor = None
                        try:
                            cursor = connection.cursor()
                            cursor.execute(
                                """UPDATE leave_requests SET request_status='Approved',
                                   approved_by=%s, approved_at=NOW(), approval_remarks=%s
                                   WHERE leave_request_id=%s AND request_status='Pending'""",
                                (user["user_id"], remarks.strip() or None, request["leave_request_id"]),
                            )
                            connection.commit()
                            st.success("Leave request approved.")
                            st.rerun()
                        except Exception:
                            connection.rollback()
                            raise
                        finally:
                            if cursor:
                                cursor.close()
                            connection.close()
                    if reject_col.button("Reject", key=f"reject_leave_{request['leave_request_id']}", use_container_width=True):
                        if not remarks.strip():
                            st.error("Please enter a reason in approval remarks before rejecting.")
                        else:
                            connection = get_connection()
                            cursor = None
                            try:
                                cursor = connection.cursor()
                                cursor.execute(
                                    """UPDATE leave_requests SET request_status='Rejected',
                                       approved_by=%s, approved_at=NOW(), approval_remarks=%s
                                       WHERE leave_request_id=%s AND request_status='Pending'""",
                                    (user["user_id"], remarks.strip(), request["leave_request_id"]),
                                )
                                connection.commit()
                                st.success("Leave request rejected.")
                                st.rerun()
                            except Exception:
                                connection.rollback()
                                raise
                            finally:
                                if cursor:
                                    cursor.close()
                                connection.close()
        except mysql.connector.Error as error:
            st.error(f"Could not load pending leave requests: {error}")




def employee_salary_assignment_page(user):
    """Create draft monthly salary structures from active salary templates."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to assign employee salaries.")
        return

    st.markdown("#### Assign a salary structure to an employee")
    st.caption(
        "Choose an employee, enter monthly gross salary, select an active template, "
        "and review the automatically calculated component amounts. New assignments "
        "are saved as Draft for review; they do not replace an existing active salary."
    )

    try:
        employees = get_rows(
            """SELECT e.employee_id, e.employee_code, e.first_name, e.last_name,
                      e.email, e.job_title, e.employment_status,
                      d.department_name, l.location_name, e.date_of_joining
               FROM employees e
               LEFT JOIN departments d ON d.department_id=e.department_id
               LEFT JOIN locations l ON l.location_id=e.location_id
               WHERE e.employment_status='Active'
               ORDER BY e.first_name, e.last_name"""
        )
        templates = get_rows(
            """SELECT template_id, template_code, template_name, description
               FROM salary_structure_templates
               WHERE is_active=TRUE
               ORDER BY template_name"""
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load employees or salary templates: {error}")
        return

    if not employees:
        st.warning("No active employees are available. Add or activate an employee first.")
        return
    if not templates:
        st.warning("No active salary templates are available. Ask an Administrator to create one.")
        return

    employee_labels = {
        f"{row['employee_code']} · {row['first_name']} {row['last_name']}": row
        for row in employees
    }
    template_labels = {
        f"{row['template_name']} ({row['template_code']})": row
        for row in templates
    }

    employee_label = st.selectbox(
        "Select employee *", list(employee_labels.keys()), key="salary_assignment_employee"
    )
    employee = employee_labels[employee_label]

    st.markdown("**Employee details**")
    info1, info2, info3 = st.columns(3)
    info1.metric("Employee code", employee["employee_code"])
    info2.metric("Department", employee["department_name"] or "Not specified")
    info3.metric("Designation", employee["job_title"] or "Not specified")
    st.caption(
        f"Email: {employee['email'] or 'Not provided'}  ·  "
        f"Location: {employee['location_name'] or 'Not specified'}  ·  "
        f"Joining date: {employee['date_of_joining'] or 'Not specified'}"
    )

    left, right = st.columns(2)
    gross_salary = left.number_input(
        "Monthly gross salary (₹) *",
        min_value=0.0,
        value=0.0,
        step=1000.0,
        format="%.2f",
        key="salary_assignment_gross",
        help="Enter the employee's agreed monthly gross salary before deductions.",
    )
    template_label = right.selectbox(
        "Salary structure template *",
        list(template_labels.keys()),
        key="salary_assignment_template",
    )
    effective_from = st.date_input(
        "Effective from *",
        value=date.today(),
        key="salary_assignment_effective_from",
        help="The date from which this salary structure is intended to apply.",
    )
    selected_template = template_labels[template_label]

    try:
        template_components = get_rows(
            """SELECT sc.component_id, sc.component_code, sc.component_name,
                      sc.component_type, sc.is_active, stc.percentage_of_gross
               FROM salary_template_components stc
               JOIN salary_components sc ON sc.component_id=stc.component_id
               WHERE stc.template_id=%s
               ORDER BY sc.display_order, sc.component_name""",
            (selected_template["template_id"],),
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load the selected template components: {error}")
        return

    if not template_components:
        st.error("The selected template has no salary components. Ask the Administrator to correct it.")
        return
    if any(not row["is_active"] for row in template_components):
        st.error("The selected template contains an inactive component. Please edit the template.")
        return

    # Only Earnings participate in the 100% gross allocation. Deductions and
    # employer contributions are included as separate configured components.
    template_earning_components = [
        row for row in template_components if row["component_type"] == "Earning"
    ]
    if not template_earning_components:
        st.error("The selected template must contain at least one Earning component.")
        return

    percentage_total = sum(
        (Decimal(str(row["percentage_of_gross"])) for row in template_earning_components),
        Decimal("0"),
    )
    if percentage_total != Decimal("100.00"):
        st.error(
            f"This template currently allocates {percentage_total:.2f}%, not 100%. "
            "Ask the Administrator to correct the template before assigning it."
        )
        return

    try:
        configured_non_earnings = get_rows(
            """SELECT component_id, component_code, component_name, component_type,
                      calculation_type, default_amount, percentage_value,
                      calculation_base, is_active
               FROM salary_components
               WHERE is_active=TRUE
                 AND component_type IN ('Deduction', 'Employer Contribution')
               ORDER BY display_order, component_name"""
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load deduction and contribution components: {error}")
        return

    gross_decimal = Decimal(str(gross_salary)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    calculated_rows = []
    running_total = Decimal("0.00")
    for index, component in enumerate(template_earning_components):
        percentage = Decimal(str(component["percentage_of_gross"]))
        if index == len(template_components) - 1:
            # Reconcile any fractional-paisa rounding so component totals equal gross exactly.
            amount = gross_decimal - running_total
        else:
            amount = (gross_decimal * percentage / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            running_total += amount
        calculated_rows.append({
            "component_id": int(component["component_id"]),
            "code": component["component_code"],
            "component": component["component_name"],
            "component_type": "Earning",
            "percentage": percentage,
            "amount": amount,
        })

    earning_amounts = {
        row["component"].strip().lower(): row["amount"] for row in calculated_rows
    }
    non_earning_warnings = []
    for component in configured_non_earnings:
        calculation_type = component["calculation_type"]
        base_name = (component.get("calculation_base") or "").strip()
        if calculation_type == "Fixed":
            amount = Decimal(str(component["default_amount"] or 0))
            percentage = None
            base_amount = None
        elif calculation_type == "Percentage":
            percentage = Decimal(str(component["percentage_value"] or 0))
            if base_name.lower() in ("gross salary", "monthly gross", "gross"):
                base_amount = gross_decimal
            else:
                base_amount = earning_amounts.get(base_name.lower())
            if base_amount is None:
                non_earning_warnings.append(
                    f"{component['component_name']}: calculation base '{base_name}' "
                    "is not part of this employee's earning structure."
                )
                continue
            amount = (base_amount * percentage / Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        else:
            non_earning_warnings.append(
                f"{component['component_name']}: Formula calculations are not yet supported."
            )
            continue

        calculated_rows.append({
            "component_id": int(component["component_id"]),
            "code": component["component_code"],
            "component": component["component_name"],
            "component_type": component["component_type"],
            "percentage": percentage,
            "amount": amount,
            "calculation_base_amount": base_amount,
        })

    st.markdown("#### Calculated salary breakdown")
    st.dataframe(
        [
            {
                "Component": row["component"],
                "Type": row.get("component_type", "Earning"),
                "Calculation": (
                    f"{row['percentage']:.2f}% of {row.get('calculation_base_amount', gross_decimal):,.2f}"
                    if row.get("percentage") is not None else "Fixed"
                ),
                "Monthly amount (₹)": f"{row['amount']:,.2f}",
            }
            for row in calculated_rows
        ],
        use_container_width=True,
        hide_index=True,
    )
    deduction_total = sum(
        (row["amount"] for row in calculated_rows if row.get("component_type") == "Deduction"),
        Decimal("0.00"),
    )
    employer_total = sum(
        (row["amount"] for row in calculated_rows if row.get("component_type") == "Employer Contribution"),
        Decimal("0.00"),
    )
    m1, m2, m3 = st.columns(3)
    m1.metric("Monthly gross", f"₹{gross_decimal:,.2f}")
    m2.metric("Configured deductions", f"₹{deduction_total:,.2f}")
    m3.metric("Employer contributions", f"₹{employer_total:,.2f}")
    st.caption(
        f"Template: {selected_template['template_name']} · "
        f"Earning allocation: {percentage_total:.2f}% · Currency: INR · Frequency: Monthly"
    )
    for warning in non_earning_warnings:
        st.warning(warning)
    st.info(
        "Earning components come from the selected salary template. Active deduction and employer "
        "contribution components are shown using their configured Fixed or Percentage rules. "
        "These are salary-structure estimates; final payroll values may change after Loss of Pay."
    )

    if st.button("Save salary structure as Draft", type="primary", use_container_width=True):
        if gross_decimal <= 0:
            st.error("Enter a gross salary greater than zero.")
            return

        connection = None
        cursor = None
        try:
            connection = get_connection()
            connection.start_transaction()
            cursor = connection.cursor(dictionary=True)

            # Prevent a draft assignment from being created before an existing active
            # salary structure's effective period without silently changing that record.
            cursor.execute(
                """SELECT salary_structure_id
                   FROM employee_salary_structures
                   WHERE employee_id=%s
                     AND structure_status='Active'
                     AND effective_from <= %s
                     AND (effective_to IS NULL OR effective_to >= %s)
                   LIMIT 1
                   FOR UPDATE""",
                (employee["employee_id"], effective_from, effective_from),
            )
            overlapping_active = cursor.fetchone()
            if overlapping_active:
                raise ValueError(
                    "This employee already has an Active salary structure covering "
                    "the selected effective date. Review the existing structure before "
                    "creating a replacement."
                )

            cursor.execute(
                """SELECT salary_structure_id
                   FROM employee_salary_structures
                   WHERE employee_id=%s
                     AND structure_status='Draft'
                     AND (effective_to IS NULL OR effective_to >= %s)
                   LIMIT 1
                   FOR UPDATE""",
                (employee["employee_id"], effective_from),
            )
            overlapping_draft = cursor.fetchone()
            if overlapping_draft:
                raise ValueError(
                    "This employee already has an overlapping Draft salary assignment "
                    f"(reference {overlapping_draft['salary_structure_id']}). "
                    "Open Salary Assignment Status to review, delete, or deactivate "
                    "the existing draft before creating another one."
                )

            cursor.execute(
                """INSERT INTO employee_salary_structures
                   (employee_id, template_id, gross_salary, effective_from,
                    effective_to, pay_frequency, currency_code, structure_status,
                    created_by)
                   VALUES (%s, %s, %s, %s, NULL, 'Monthly', 'INR', 'Draft', %s)""",
                (
                    employee["employee_id"],
                    selected_template["template_id"],
                    str(gross_decimal),
                    effective_from,
                    user["user_id"],
                ),
            )
            salary_structure_id = cursor.lastrowid

            for row in calculated_rows:
                cursor.execute(
                    """INSERT INTO employee_salary_components
                       (salary_structure_id, component_id, amount,
                        percentage_value, calculation_base_amount)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (
                        salary_structure_id,
                        row["component_id"],
                        str(row["amount"]),
                        str(row["percentage"]) if row.get("percentage") is not None else None,
                        str(row.get("calculation_base_amount") or gross_decimal),
                    ),
                )

            connection.commit()
            st.success(
                f"Draft salary structure saved for {employee['first_name']} "
                f"{employee['last_name']}. Reference: {salary_structure_id}"
            )
            st.rerun()
        except ValueError as error:
            if connection:
                connection.rollback()
            st.error(str(error))
        except mysql.connector.Error as error:
            if connection:
                connection.rollback()
            st.error(f"Could not save the salary structure: {error}")
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()



def salary_approval_page(user):
    """Administrator/HR Manager review and approval of employee salary drafts."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to approve or reject salary structures.")
        return

    st.markdown("#### Salary structures awaiting approval")
    st.caption(
        "Review the employee, gross salary, effective date and component breakdown. "
        "Approval activates the structure; rejection retains it as an inactive audit record."
    )

    try:
        pending = get_rows(
            """SELECT ess.salary_structure_id, ess.employee_id, ess.gross_salary,
                      ess.currency_code, ess.pay_frequency, ess.effective_from,
                      ess.effective_to, ess.structure_status, ess.approval_status,
                      e.employee_code,
                      CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                      sst.template_name
               FROM employee_salary_structures ess
               JOIN employees e ON e.employee_id=ess.employee_id
               LEFT JOIN salary_structure_templates sst ON sst.template_id=ess.template_id
               WHERE ess.structure_status='Draft'
                 AND ess.approval_status='Pending'
               ORDER BY ess.created_at ASC, ess.salary_structure_id ASC"""
        )
    except mysql.connector.Error as error:
        if getattr(error, "errno", None) == 1054:
            st.error(
                "The salary approval database update has not been applied yet. "
                "Run the one-time SQL migration provided with this update, then refresh this page."
            )
        else:
            st.error(f"Could not load salary structures awaiting approval: {error}")
        return

    if not pending:
        st.success("There are no salary structures waiting for approval.")
        return

    st.metric("Pending salary structures", len(pending))

    for record in pending:
        structure_id = int(record["salary_structure_id"])
        with st.expander(
            f"{record['employee_name']} · {record['employee_code']} · "
            f"₹{Decimal(str(record['gross_salary'])):,.2f} · Ref {structure_id}",
            expanded=(len(pending) == 1),
        ):
            st.write(
                f"Template: {record['template_name'] or '—'}  ·  "
                f"Frequency: {record['pay_frequency']}  ·  "
                f"Effective from: {record['effective_from']}"
            )
            components = get_rows(
                """SELECT sc.component_name, esc.percentage_value, esc.amount
                   FROM employee_salary_components esc
                   JOIN salary_components sc ON sc.component_id=esc.component_id
                   WHERE esc.salary_structure_id=%s
                   ORDER BY sc.display_order, sc.component_name""",
                (structure_id,),
            )
            if components:
                st.dataframe(
                    [
                        {
                            "Component": row["component_name"],
                            "Percentage": (
                                f"{Decimal(str(row['percentage_value'])):.2f}%"
                                if row["percentage_value"] is not None else "—"
                            ),
                            "Monthly amount": f"₹{Decimal(str(row['amount'])):,.2f}",
                        }
                        for row in components
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.warning("This draft has no saved salary components. Do not approve it.")

            total_components = sum(
                (Decimal(str(row["amount"])) for row in components),
                Decimal("0.00"),
            )
            gross = Decimal(str(record["gross_salary"])).quantize(Decimal("0.01"))
            if total_components != gross:
                st.error(
                    f"Component total ₹{total_components:,.2f} does not match "
                    f"gross salary ₹{gross:,.2f}. This draft cannot be approved."
                )
                components_valid = False
            else:
                st.success(f"Component total matches gross salary: ₹{gross:,.2f}.")
                components_valid = bool(components)

            review_remarks = st.text_area(
                "Review remarks (required for rejection; optional for approval)",
                key=f"salary_review_remarks_{structure_id}",
            )
            approve_col, reject_col = st.columns(2)

            if approve_col.button(
                "Approve and Activate",
                key=f"approve_salary_{structure_id}",
                type="primary",
                disabled=not components_valid,
                use_container_width=True,
            ):
                connection = None
                cursor = None
                try:
                    connection = get_connection()
                    connection.start_transaction()
                    cursor = connection.cursor(dictionary=True)
                    cursor.execute(
                        """SELECT employee_id, effective_from, effective_to,
                                  structure_status, approval_status
                           FROM employee_salary_structures
                           WHERE salary_structure_id=%s
                           FOR UPDATE""",
                        (structure_id,),
                    )
                    current = cursor.fetchone()
                    if not current or current["structure_status"] != "Draft" or current["approval_status"] != "Pending":
                        raise ValueError("This salary draft has already been reviewed. Refresh the page.")
                    cursor.execute(
                        """SELECT salary_structure_id
                           FROM employee_salary_structures
                           WHERE employee_id=%s
                             AND structure_status='Active'
                             AND effective_from <= %s
                             AND (effective_to IS NULL OR effective_to >= %s)
                           LIMIT 1
                           FOR UPDATE""",
                        (
                            current["employee_id"],
                            current["effective_from"],
                            current["effective_from"],
                        ),
                    )
                    overlap = cursor.fetchone()
                    if overlap:
                        raise ValueError(
                            f"Cannot activate this draft because active salary structure "
                            f"{overlap['salary_structure_id']} already covers the effective date. "
                            "Resolve the existing active structure first."
                        )
                    cursor.execute(
                        """UPDATE employee_salary_structures
                           SET structure_status='Active',
                               approval_status='Approved',
                               approved_by=%s, approved_at=NOW(),
                               reviewed_by=%s, reviewed_at=NOW(),
                               review_remarks=%s
                           WHERE salary_structure_id=%s
                             AND structure_status='Draft'
                             AND approval_status='Pending'""",
                        (
                            user["user_id"], user["user_id"],
                            review_remarks.strip() or None, structure_id,
                        ),
                    )
                    if cursor.rowcount != 1:
                        raise ValueError("The draft could not be approved because its status changed.")
                    connection.commit()
                    st.success(
                        f"Salary structure {structure_id} approved and activated for "
                        f"{record['employee_name']}."
                    )
                    st.rerun()
                except ValueError as error:
                    if connection:
                        connection.rollback()
                    st.error(str(error))
                except mysql.connector.Error as error:
                    if connection:
                        connection.rollback()
                    st.error(f"Could not approve salary structure: {error}")
                finally:
                    if cursor:
                        cursor.close()
                    if connection and connection.is_connected():
                        connection.close()

            if reject_col.button(
                "Reject Draft",
                key=f"reject_salary_{structure_id}",
                type="primary",
                use_container_width=True,
            ):
                if not review_remarks.strip():
                    st.error("Enter review remarks before rejecting this salary structure.")
                else:
                    connection = None
                    cursor = None
                    try:
                        connection = get_connection()
                        connection.start_transaction()
                        cursor = connection.cursor()
                        cursor.execute(
                            """UPDATE employee_salary_structures
                               SET structure_status='Inactive',
                                   approval_status='Rejected',
                                   reviewed_by=%s, reviewed_at=NOW(),
                                   review_remarks=%s
                               WHERE salary_structure_id=%s
                                 AND structure_status='Draft'
                                 AND approval_status='Pending'""",
                            (user["user_id"], review_remarks.strip(), structure_id),
                        )
                        if cursor.rowcount != 1:
                            raise ValueError("This salary draft has already been reviewed. Refresh the page.")
                        connection.commit()
                        st.success(
                            f"Salary structure {structure_id} rejected. It remains in history "
                            "with the review remarks."
                        )
                        st.rerun()
                    except ValueError as error:
                        if connection:
                            connection.rollback()
                        st.error(str(error))
                    except mysql.connector.Error as error:
                        if connection:
                            connection.rollback()
                        st.error(f"Could not reject salary structure: {error}")
                    finally:
                        if cursor:
                            cursor.close()
                        if connection and connection.is_connected():
                            connection.close()



def employee_salary_assignment_status_page():
    """Review salary structures, approval status, remarks and manage drafts safely."""
    st.markdown("#### Employee salary assignment status")
    st.caption(
        "Review each employee's salary structure, approval status and review remarks. "
        "Open a record for its component breakdown. Draft records can be deleted; "
        "records you want to retain but not use can be deactivated."
    )
    try:
        # Search options are sourced from the active configuration tables.
        locations = get_rows(
            "SELECT location_id, location_name FROM locations ORDER BY location_name"
        )
        departments = get_rows(
            "SELECT department_id, department_name FROM departments ORDER BY department_name"
        )
        location_options = {"All locations": None}
        location_options.update({row["location_name"]: row["location_id"] for row in locations})
        department_options = {"All departments": None}
        department_options.update({row["department_name"]: row["department_id"] for row in departments})

        if "salary_status_search_filters" not in st.session_state:
            st.session_state.salary_status_search_filters = {
                "location_id": None, "department_id": None,
                "employee_name": "", "employee_id": ""
            }

        with st.form("salary_assignment_status_search", clear_on_submit=False):
            st.markdown("**Search salary assignments**")
            search_col1, search_col2 = st.columns(2)
            with search_col1:
                selected_location = st.selectbox(
                    "Location", list(location_options.keys()), key="salary_status_location"
                )
                employee_name_search = st.text_input(
                    "Employee name", placeholder="Enter full or partial name",
                    key="salary_status_employee_name"
                )
            with search_col2:
                selected_department = st.selectbox(
                    "Department", list(department_options.keys()), key="salary_status_department"
                )
                employee_id_search = st.text_input(
                    "Employee ID", placeholder="Enter employee ID", key="salary_status_employee_id"
                )
            search_submitted = st.form_submit_button("Search", use_container_width=True)

        if search_submitted:
            st.session_state.salary_status_search_filters = {
                "location_id": location_options[selected_location],
                "department_id": department_options[selected_department],
                "employee_name": employee_name_search.strip(),
                "employee_id": employee_id_search.strip(),
            }

        filters = st.session_state.salary_status_search_filters
        where_clauses = []
        query_params = []
        if filters["location_id"] is not None:
            where_clauses.append("e.location_id=%s")
            query_params.append(filters["location_id"])
        if filters["department_id"] is not None:
            where_clauses.append("e.department_id=%s")
            query_params.append(filters["department_id"])
        if filters["employee_name"]:
            where_clauses.append("CONCAT(e.first_name, ' ', e.last_name) LIKE %s")
            query_params.append(f"%{filters['employee_name']}%")
        if filters["employee_id"]:
            if not filters["employee_id"].isdigit():
                st.error("Employee ID must contain digits only.")
                return
            where_clauses.append("e.employee_id=%s")
            query_params.append(int(filters["employee_id"]))

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""
        records = get_rows(
            f"""SELECT ess.salary_structure_id, ess.employee_id, e.employee_code,
                      CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                      ess.gross_salary, ess.currency_code, ess.pay_frequency,
                      ess.effective_from, ess.effective_to, ess.structure_status,
                      ess.approval_status, ess.review_remarks, ess.reviewed_at,
                      reviewer.username AS reviewed_by_username,
                      sst.template_name
               FROM employee_salary_structures ess
               JOIN employees e ON e.employee_id=ess.employee_id
               LEFT JOIN salary_structure_templates sst ON sst.template_id=ess.template_id
               LEFT JOIN users reviewer ON reviewer.user_id=ess.reviewed_by
               {where_sql}
               ORDER BY ess.created_at DESC, ess.salary_structure_id DESC""",
            tuple(query_params),
        )
        if not records:
            st.info("No employee salary structures have been assigned yet.")
            return

        st.dataframe(
            [
                {
                    "Employee code": row["employee_code"],
                    "Employee": row["employee_name"],
                    "Template": row["template_name"] or "—",
                    "Gross salary": f"₹{Decimal(str(row['gross_salary'])):,.2f}",
                    "Frequency": row["pay_frequency"],
                    "Effective from": row["effective_from"],
                    "Effective to": row["effective_to"] or "Ongoing",
                    "Status": row["structure_status"],
                    "Reference": row["salary_structure_id"],
                    "Approval Status": row["approval_status"],
                    "Review Remarks": row["review_remarks"] or "—",
                }
                for row in records
            ],
            use_container_width=True,
            hide_index=True,
        )

        for record in records:
            structure_id = int(record["salary_structure_id"])
            with st.expander(
                f"{record['employee_name']} · {record['employee_code']} · "
                f"{record['approval_status']} · Ref {structure_id}"
            ):
                components = get_rows(
                    """SELECT sc.component_id, sc.component_code, sc.component_name,
                              sc.component_type, esc.percentage_value, esc.amount
                       FROM employee_salary_components esc
                       JOIN salary_components sc ON sc.component_id=esc.component_id
                       WHERE esc.salary_structure_id=%s
                       ORDER BY sc.display_order, sc.component_name""",
                    (structure_id,),
                )

                # Older salary structures were created before deduction/contribution
                # components were added to the assignment workflow. Show any currently
                # active configured non-earning components as a clearly labelled preview.
                saved_component_ids = {int(row["component_id"]) for row in components}
                saved_earning_amounts = {
                    row["component_name"].strip().lower(): Decimal(str(row["amount"] or 0))
                    for row in components if row["component_type"] == "Earning"
                }
                configured_preview = get_rows(
                    """SELECT component_id, component_code, component_name, component_type,
                              calculation_type, default_amount, percentage_value, calculation_base
                       FROM salary_components
                       WHERE is_active=TRUE
                         AND component_type IN ('Deduction', 'Employer Contribution')
                       ORDER BY display_order, component_name"""
                )
                for configured in configured_preview:
                    if int(configured["component_id"]) in saved_component_ids:
                        continue
                    if configured["calculation_type"] == "Fixed":
                        preview_amount = Decimal(str(configured["default_amount"] or 0))
                        preview_pct = None
                    elif configured["calculation_type"] == "Percentage":
                        base_name = (configured.get("calculation_base") or "").strip()
                        if base_name.lower() in ("gross salary", "monthly gross", "gross"):
                            base_amount = Decimal(str(record["gross_salary"] or 0))
                        else:
                            base_amount = saved_earning_amounts.get(base_name.lower())
                        if base_amount is None:
                            continue
                        preview_pct = Decimal(str(configured["percentage_value"] or 0))
                        preview_amount = (base_amount * preview_pct / Decimal("100")).quantize(
                            Decimal("0.01"), rounding=ROUND_HALF_UP
                        )
                    else:
                        continue
                    components.append({
                        "component_id": int(configured["component_id"]),
                        "component_code": configured["component_code"],
                        "component_name": configured["component_name"],
                        "component_type": configured["component_type"],
                        "percentage_value": preview_pct,
                        "amount": preview_amount,
                        "is_configuration_preview": True,
                    })

                st.markdown("**Salary structure details**")
                st.write(
                    f"Template: {record['template_name'] or '—'}  ·  "
                    f"Gross: ₹{Decimal(str(record['gross_salary'])):,.2f}  ·  "
                    f"Effective from: {record['effective_from']}  ·  "
                    f"Status: {record['structure_status']}"
                )
                st.markdown("**Approval Status**")
                st.write(record["approval_status"] or "—")
                st.markdown("**Review Remarks**")
                st.write(record["review_remarks"] or "—")
                if components:
                    st.dataframe(
                        [
                            {
                                "Component": row["component_name"],
                                "Type": row.get("component_type", "Earning"),
                                "%": (
                                    f"{Decimal(str(row['percentage_value'])):.2f}%"
                                    if row["percentage_value"] is not None else "—"
                                ),
                                "Amount": f"₹{Decimal(str(row['amount'])):,.2f}",
                                "Note": (
                                    "Current configuration preview — not saved in this older structure"
                                    if row.get("is_configuration_preview") else "Saved assignment"
                                ),
                            }
                            for row in components
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.caption("No component assignments are stored for this structure.")

                action_col1, action_col2 = st.columns(2)

                # Drafts can be removed only when no payroll detail references them.
                if record["structure_status"] == "Draft":
                    with action_col1:
                        confirm_delete = st.checkbox(
                            "I confirm this draft is incorrect and should be permanently deleted",
                            key=f"confirm_delete_salary_{structure_id}",
                        )
                        if st.button(
                            "Delete Draft",
                            key=f"delete_salary_draft_{structure_id}",
                            disabled=not confirm_delete,
                            use_container_width=True,
                        ):
                            connection = None
                            cursor = None
                            try:
                                connection = get_connection()
                                connection.start_transaction()
                                cursor = connection.cursor()
                                cursor.execute(
                                    """SELECT payroll_detail_id
                                       FROM payroll_details
                                       WHERE salary_structure_id=%s
                                       LIMIT 1
                                       FOR UPDATE""",
                                    (structure_id,),
                                )
                                payroll_reference = cursor.fetchone()
                                if payroll_reference:
                                    raise ValueError(
                                        "This salary structure is referenced by payroll. "
                                        "It cannot be deleted; deactivate it instead."
                                    )
                                cursor.execute(
                                    """DELETE FROM employee_salary_components
                                       WHERE salary_structure_id=%s""",
                                    (structure_id,),
                                )
                                cursor.execute(
                                    """DELETE FROM employee_salary_structures
                                       WHERE salary_structure_id=%s
                                         AND structure_status='Draft'""",
                                    (structure_id,),
                                )
                                if cursor.rowcount != 1:
                                    raise ValueError(
                                        "The record is no longer a Draft. Refresh the page and review it."
                                    )
                                connection.commit()
                                st.success(
                                    f"Draft salary structure {structure_id} was deleted."
                                )
                                st.rerun()
                            except ValueError as error:
                                if connection:
                                    connection.rollback()
                                st.error(str(error))
                            except mysql.connector.Error as error:
                                if connection:
                                    connection.rollback()
                                st.error(f"Could not delete the draft: {error}")
                            finally:
                                if cursor:
                                    cursor.close()
                                if connection and connection.is_connected():
                                    connection.close()
                else:
                    with action_col1:
                        st.caption("Only Draft records can be permanently deleted.")

                with action_col2:
                    if record["structure_status"] in ("Draft", "Active"):
                        confirm_deactivate = st.checkbox(
                            "Confirm deactivation",
                            key=f"confirm_deactivate_salary_{structure_id}",
                        )
                        if st.button(
                            "Deactivate",
                            key=f"deactivate_salary_structure_{structure_id}",
                            disabled=not confirm_deactivate,
                            use_container_width=True,
                        ):
                            connection = None
                            cursor = None
                            try:
                                connection = get_connection()
                                cursor = connection.cursor()
                                cursor.execute(
                                    """UPDATE employee_salary_structures
                                       SET structure_status='Inactive'
                                       WHERE salary_structure_id=%s
                                         AND structure_status IN ('Draft', 'Active')""",
                                    (structure_id,),
                                )
                                connection.commit()
                                if cursor.rowcount:
                                    st.success(
                                        f"Salary structure {structure_id} is now Inactive. "
                                        "The record remains available for audit/history."
                                    )
                                else:
                                    st.info("The record was already changed. Refresh and review it.")
                                st.rerun()
                            except mysql.connector.Error as error:
                                if connection:
                                    connection.rollback()
                                st.error(f"Could not deactivate the salary structure: {error}")
                            finally:
                                if cursor:
                                    cursor.close()
                                if connection and connection.is_connected():
                                    connection.close()
                    else:
                        st.caption("This record is already Inactive.")
    except mysql.connector.Error as error:
        st.error(f"Could not load salary assignment status: {error}")




def monthly_payroll_run_page(user):
    """Calculate and save a monthly payroll run using approved active salary structures."""
    if user.get("role") != "Administrator":
        st.error("Only Administrators can create and calculate monthly payroll runs.")
        return
    st.markdown("#### Create monthly payroll run")
    st.caption(
        "Select a payroll period to preview eligible employees, approved salary components "
        "and approved unpaid-leave adjustments. Statutory deductions are not applied in this first stage."
    )

    today = date.today()
    c1, c2 = st.columns(2)
    month_name_to_num = {name: number for number, name in enumerate(
        ["", "January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"]) if name}
    month_name = c1.selectbox(
        "Payroll month", list(month_name_to_num.keys()),
        index=today.month - 1, key="monthly_payroll_month"
    )
    year = c2.number_input(
        "Payroll year", min_value=2000, max_value=2100, value=today.year,
        step=1, key="monthly_payroll_year"
    )
    month = month_name_to_num[month_name]
    period_start = date(int(year), month, 1)
    if month == 12:
        period_end = date(int(year), 12, 31)
    else:
        period_end = date(int(year), month + 1, 1) - timedelta(days=1)
    working_days = sum(
        1 for day in range(1, period_end.day + 1)
        if date(int(year), month, day).weekday() < 5
    )

    st.info(
        f"Payroll period: {period_start.strftime('%d %b %Y')} – "
        f"{period_end.strftime('%d %b %Y')} · {working_days} Monday–Friday working days. "
        "Public holidays are not excluded yet."
    )

    try:
        existing = get_rows(
            """SELECT payroll_run_id, run_status, run_name
               FROM payroll_runs WHERE payroll_month=%s AND payroll_year=%s""",
            (month, int(year)),
        )
        if existing:
            run = existing[0]
            st.warning(
                f"A payroll run already exists for {month_name} {year} "
                f"(Run #{run['payroll_run_id']}, status: {run['run_status']}). "
                "A second run for the same month cannot be created."
            )
            st.markdown("**Existing run**")
            st.write(run["run_name"] or f"{month_name} {year}")
            return

        structures = get_rows(
            """SELECT ess.salary_structure_id, ess.employee_id, ess.effective_from,
                      ess.effective_to, ess.gross_salary, e.employee_code,
                      e.first_name, e.last_name, e.employment_status
               FROM employee_salary_structures ess
               JOIN employees e ON e.employee_id=ess.employee_id
               WHERE ess.structure_status='Active'
                 AND ess.approval_status='Approved'
                 AND ess.pay_frequency='Monthly'
                 AND ess.effective_from <= %s
                 AND (ess.effective_to IS NULL OR ess.effective_to >= %s)
                 AND e.employment_status='Active'
               ORDER BY ess.employee_id, ess.effective_from DESC, ess.salary_structure_id DESC""",
            (period_end, period_start),
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load payroll eligibility: {error}")
        return

    # Select one applicable salary structure per employee. Ambiguous same-date overlaps
    # are excluded and reported rather than silently choosing a salary.
    selected_structures = {}
    ambiguous_employees = set()
    for row in structures:
        employee_id = int(row["employee_id"])
        if employee_id not in selected_structures:
            selected_structures[employee_id] = row
        elif selected_structures[employee_id]["effective_from"] == row["effective_from"]:
            ambiguous_employees.add(employee_id)
    for employee_id in ambiguous_employees:
        selected_structures.pop(employee_id, None)

    if ambiguous_employees:
        st.error(
            "Some employees have multiple active, approved salary structures with the same "
            "effective date. Resolve those overlaps in Salary Assignment Status before payroll: "
            + ", ".join(str(value) for value in sorted(ambiguous_employees))
        )

    if not selected_structures:
        st.warning("No eligible employees have an approved, active monthly salary structure for this period.")
        return

    preview_rows = []
    component_snapshots = {}
    calculation_errors = []
    for employee_id, structure in selected_structures.items():
        try:
            components = get_rows(
                """SELECT esc.component_id, sc.component_name, sc.component_type,
                          esc.amount, sc.calculation_type, sc.default_amount,
                          sc.percentage_value, sc.calculation_base
                   FROM employee_salary_components esc
                   JOIN salary_components sc ON sc.component_id=esc.component_id
                   WHERE esc.salary_structure_id=%s
                   ORDER BY sc.display_order, sc.component_name""",
                (structure["salary_structure_id"],),
            )
            if not components:
                calculation_errors.append(
                    f"{structure['first_name']} {structure['last_name']}: no salary components assigned"
                )
                continue
            # Count approved unpaid leave weekdays and additional Absent attendance dates.
            # Attendance dates already covered by approved unpaid leave are counted only once.
            leave_rows = get_rows(
                """SELECT lr.start_date, lr.end_date, lr.total_days
                   FROM leave_requests lr
                   JOIN leave_types lt ON lt.leave_type_id=lr.leave_type_id
                   WHERE lr.employee_id=%s
                     AND lr.request_status='Approved'
                     AND lt.is_paid=FALSE
                     AND lr.start_date <= %s AND lr.end_date >= %s""",
                (employee_id, period_end, period_start),
            )
            unpaid_leave_dates = set()
            unpaid_leave_days = Decimal("0.00")
            for leave in leave_rows:
                request_weekdays = [
                    leave["start_date"] + timedelta(days=offset)
                    for offset in range((leave["end_date"] - leave["start_date"]).days + 1)
                    if (leave["start_date"] + timedelta(days=offset)).weekday() < 5
                ]
                overlap_weekdays = {
                    leave["start_date"] + timedelta(days=offset)
                    for offset in range((leave["end_date"] - leave["start_date"]).days + 1)
                    if period_start <= leave["start_date"] + timedelta(days=offset) <= period_end
                    and (leave["start_date"] + timedelta(days=offset)).weekday() < 5
                }
                if request_weekdays:
                    unpaid_leave_dates.update(overlap_weekdays)
                    unpaid_leave_days += (
                        Decimal(str(leave["total_days"])) *
                        Decimal(len(overlap_weekdays)) / Decimal(len(request_weekdays))
                    )

            absent_rows = get_rows(
                """SELECT attendance_date
                   FROM attendance
                   WHERE employee_id=%s
                     AND attendance_status='Absent'
                     AND attendance_date BETWEEN %s AND %s""",
                (employee_id, period_start, period_end),
            )
            absent_dates = {
                row["attendance_date"] for row in absent_rows
                if row["attendance_date"].weekday() < 5
                and row["attendance_date"] not in unpaid_leave_dates
            }
            absent_days = Decimal(len(absent_dates))
            total_lop_days = min(
                (unpaid_leave_days + absent_days).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                ),
                Decimal(str(working_days))
            )

            earning_components = [
                component for component in components
                if component["component_type"] == "Earning"
            ]
            if not earning_components or len(earning_components) != len(components):
                calculation_errors.append(
                    f"{structure['first_name']} {structure['last_name']}: salary structure must contain "
                    "earning components only. Configure statutory deductions separately in Salary Components."
                )
                continue

            monthly_component_amounts = {
                component["component_name"]: Decimal(str(component["amount"] or 0))
                for component in earning_components
            }
            monthly_gross = sum(monthly_component_amounts.values(), Decimal("0.00"))
            expected_gross = Decimal(str(structure["gross_salary"] or 0))
            if abs(monthly_gross - expected_gross) > Decimal("0.01"):
                calculation_errors.append(
                    f"{structure['first_name']} {structure['last_name']}: assigned components "
                    f"({monthly_gross:.2f}) do not match gross salary ({expected_gross:.2f})"
                )
                continue

            # Fixed 30-day LOP basis agreed for HR Nexus.
            lop_amount = (
                (monthly_gross / Decimal("30")) * total_lop_days
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            gross_payable = max(Decimal("0.00"), monthly_gross - lop_amount)
            payable_days = max(
                Decimal("0.00"), Decimal(str(working_days)) - total_lop_days
            )
            factor = (
                gross_payable / monthly_gross
                if monthly_gross > 0 else Decimal("0")
            )

            component_rows = []
            for component in earning_components:
                monthly_amount = Decimal(str(component["amount"] or 0)).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                component_rows.append({
                    "component_id": int(component["component_id"]),
                    "component_name": component["component_name"],
                    "component_type": "Earning",
                    "amount": monthly_amount,
                })

            # Fetch active employee deduction and employer-contribution rules.
            configured_rules = get_rows(
                """SELECT component_id, component_name, component_type,
                          calculation_type, default_amount, percentage_value,
                          calculation_base, is_active
                   FROM salary_components
                   WHERE is_active=TRUE
                     AND component_type IN ('Deduction', 'Employer Contribution')
                   ORDER BY display_order, component_name"""
            )
            total_employee_deductions = Decimal("0.00")
            total_employer_contributions = Decimal("0.00")
            deduction_breakdown = []
            employer_breakdown = []

            # Calculate percentage rules against a named earning component or gross payable.
            for rule in configured_rules:
                rule_name = (rule["component_name"] or "").strip().lower()
                if rule_name in ("loss of pay", "lop"):
                    continue
                calculation_type = rule["calculation_type"]
                if calculation_type == "Fixed":
                    amount = Decimal(str(rule["default_amount"] or 0))
                elif calculation_type == "Percentage":
                    base_name = (rule["calculation_base"] or "").strip()
                    if base_name.lower() in ("gross salary", "monthly gross", "gross"):
                        base_amount = monthly_gross
                    elif base_name.lower() in ("gross payable", "payable gross"):
                        base_amount = gross_payable
                    else:
                        matched_name = next(
                            (name for name in monthly_component_amounts
                             if name.lower() == base_name.lower()), None
                        )
                        if not matched_name:
                            calculation_errors.append(
                                f"{structure['first_name']} {structure['last_name']}: "
                                f"{rule['component_name']} uses unknown calculation base '{base_name}'."
                            )
                            continue
                        base_amount = (
                            monthly_component_amounts[matched_name] * factor
                        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                    amount = (
                        base_amount * Decimal(str(rule["percentage_value"] or 0))
                        / Decimal("100")
                    )
                else:
                    calculation_errors.append(
                        f"{structure['first_name']} {structure['last_name']}: "
                        f"{rule['component_name']} uses Formula calculation, which is not yet supported."
                    )
                    continue

                amount = max(Decimal("0.00"), amount.quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                ))
                snapshot = {
                    "component_id": int(rule["component_id"]),
                    "component_name": rule["component_name"],
                    "component_type": rule["component_type"],
                    "amount": amount,
                }
                if rule["component_type"] == "Deduction":
                    total_employee_deductions += amount
                    deduction_breakdown.append(snapshot)
                else:
                    total_employer_contributions += amount
                    employer_breakdown.append(snapshot)

            # If a Loss of Pay component exists, preserve the LOP amount in the component snapshot.
            lop_rule = get_rows(
                """SELECT component_id, component_name FROM salary_components
                   WHERE is_active=TRUE AND component_type='Deduction'
                     AND LOWER(component_name) IN ('loss of pay', 'lop')
                   LIMIT 1"""
            )
            if lop_amount > 0:
                deduction_breakdown.insert(0, {
                    "component_id": int(lop_rule[0]["component_id"]) if lop_rule else None,
                    "component_name": "Loss of Pay",
                    "component_type": "Deduction",
                    "amount": lop_amount,
                })

            total_deductions = lop_amount + total_employee_deductions
            net_salary = max(Decimal("0.00"), gross_payable - total_employee_deductions)

            component_rows.extend(deduction_breakdown)
            component_rows.extend(employer_breakdown)

            preview_rows.append({
                "employee_id": employee_id,
                "employee_code": structure["employee_code"],
                "employee": f"{structure['first_name']} {structure['last_name']}",
                "salary_structure_id": int(structure["salary_structure_id"]),
                "monthly_gross": monthly_gross,
                "lop_amount": lop_amount,
                "total_earnings": monthly_gross,
                "total_deductions": total_deductions,
                "employee_deductions": total_employee_deductions,
                "professional_tax": sum(
                    (item["amount"] for item in deduction_breakdown
                     if "professional tax" in item["component_name"].strip().lower()
                     or item["component_name"].strip().lower() in {"pt", "prof tax"}),
                    Decimal("0.00"),
                ),
                "employer_pf": sum(
                    (item["amount"] for item in employer_breakdown
                     if ("pf" in item["component_name"].strip().lower()
                         or "provident fund" in item["component_name"].strip().lower())
                     and ("employer" in item["component_name"].strip().lower()
                          or item["component_name"].strip().lower() in {"er_pf", "er pf"})),
                    Decimal("0.00"),
                ),
                "employer_contributions": total_employer_contributions,
                "gross_payable": gross_payable,
                "net_salary": net_salary,
                "working_days": working_days,
                "payable_days": payable_days,
                "unpaid_leave_days": total_lop_days,
                "approved_unpaid_leave_days": unpaid_leave_days,
                "absent_days": absent_days,
                "components": component_rows,
            })
            component_snapshots[employee_id] = component_rows
        except mysql.connector.Error as error:
            calculation_errors.append(
                f"{structure['first_name']} {structure['last_name']}: {error}"
            )

    if calculation_errors:
        with st.expander(f"Calculation issues ({len(calculation_errors)})", expanded=True):
            for message in calculation_errors:
                st.error(message)

    if not preview_rows:
        st.warning("No employees passed payroll validation. Correct the issues above before continuing.")
        return

    st.markdown("#### Payroll calculation preview")
    totals = {
        "employees": len(preview_rows),
        "monthly_gross": sum((row["monthly_gross"] for row in preview_rows), Decimal("0.00")),
        "gross": sum((row["gross_payable"] for row in preview_rows), Decimal("0.00")),
        "deductions": sum((row["total_deductions"] for row in preview_rows), Decimal("0.00")),
        "net": sum((row["net_salary"] for row in preview_rows), Decimal("0.00")) ,
    }
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Eligible employees", totals["employees"])
    k2.metric("Monthly gross", f"₹{totals['monthly_gross']:,.2f}")
    k3.metric("Gross payable", f"₹{totals['gross']:,.2f}")
    k4.metric("Net salary", f"₹{totals['net']:,.2f}")
    st.dataframe(
        [{
            "Employee code": row["employee_code"],
            "Employee": row["employee"],
            "Monthly gross": f"₹{row['monthly_gross']:,.2f}",
            "Working days": row["working_days"],
            "Approved unpaid leave": f"{row['approved_unpaid_leave_days']:.2f}",
            "Absent days": f"{row['absent_days']:.2f}",
            "Total LOP days": f"{row['unpaid_leave_days']:.2f}",
            "Loss of Pay": f"₹{row['lop_amount']:,.2f}",
            "Gross payable": f"₹{row['gross_payable']:,.2f}",
            "Professional Tax": f"₹{row['professional_tax']:,.2f}",
            "Employee deductions": f"₹{row['employee_deductions']:,.2f}",
            "Net salary": f"₹{row['net_salary']:,.2f}",
            "Employer PF": f"₹{row['employer_pf']:,.2f}",
        } for row in preview_rows],
        use_container_width=True, hide_index=True
    )

    for row in preview_rows:
        with st.expander(f"{row['employee']} · {row['employee_code']} · Net ₹{row['net_salary']:,.2f}"):
            st.dataframe(
                [{
                    "Description": component["component_name"],
                    "Type": component["component_type"],
                    "Amount (₹)": f"{component['amount']:,.2f}",
                } for component in row["components"]],
                use_container_width=True, hide_index=True
            )

    st.info(
        "Monthly Gross is the full configured earning total. Loss of Pay uses Monthly Gross / 30 "
        "multiplied by approved unpaid leave days plus Absent attendance days, counting each "
        "date only once. Gross Payable is Monthly Gross minus Loss of Pay. Net Salary is Gross "
        "Payable minus configured active employee deductions. Public holidays and Half Day "
        "attendance are not included in this LOP calculation yet."
    )
    confirm = st.checkbox(
        f"I reviewed the {month_name} {year} payroll preview and want to save it as a Calculated run.",
        key=f"confirm_payroll_{year}_{month}"
    )
    if st.button("Save Monthly Payroll Run", type="primary", disabled=not confirm,
                 use_container_width=True, key=f"save_payroll_{year}_{month}"):
        connection = None
        cursor = None
        try:
            connection = get_connection()
            connection.start_transaction()
            cursor = connection.cursor()
            cursor.execute(
                """SELECT payroll_run_id, run_status FROM payroll_runs
                   WHERE payroll_month=%s AND payroll_year=%s FOR UPDATE""",
                (month, int(year))
            )
            if cursor.fetchone():
                raise ValueError("A payroll run for this month already exists.")
            cursor.execute(
                """INSERT INTO payroll_runs
                   (payroll_month, payroll_year, run_name, run_status, created_by)
                   VALUES (%s, %s, %s, 'Calculated', %s)""",
                (month, int(year), f"{month_name} {year} Payroll", user["user_id"])
            )
            payroll_run_id = cursor.lastrowid
            for row in preview_rows:
                cursor.execute(
                    """INSERT INTO payroll_details
                       (payroll_run_id, employee_id, salary_structure_id,
                        total_earnings, total_deductions, employer_contributions,
                        gross_salary, net_salary, working_days, payable_days,
                        unpaid_leave_days, payment_status, calculated_at)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Pending',NOW())""",
                    (
                        payroll_run_id, row["employee_id"], row["salary_structure_id"],
                        row["total_earnings"], row["total_deductions"],
                        row["employer_contributions"], row["gross_payable"],
                        row["net_salary"], row["working_days"], row["payable_days"],
                        row["unpaid_leave_days"],
                    )
                )
                payroll_detail_id = cursor.lastrowid
                for component in row["components"]:
                    if component["component_id"] is None:
                        continue
                    cursor.execute(
                        """INSERT INTO payroll_component_details
                           (payroll_detail_id, component_id, component_name, component_type, amount)
                           VALUES (%s,%s,%s,%s,%s)""",
                        (
                            payroll_detail_id, component["component_id"],
                            component["component_name"], component["component_type"],
                            component["amount"],
                        )
                    )
            connection.commit()
            st.success(
                f"Payroll run #{payroll_run_id} for {month_name} {year} saved successfully "
                "with status Calculated. No payments have been made."
            )
            st.rerun()
        except ValueError as error:
            if connection:
                connection.rollback()
            st.error(str(error))
        except mysql.connector.Error as error:
            if connection:
                connection.rollback()
            st.error(f"Could not save payroll run: {error}")
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()



def payroll_review_approval_page(user):
    """Review, approve/reject, and finalise saved monthly payroll runs."""
    role = user.get("role")
    st.markdown("#### Payroll review, approval and finalisation")
    st.caption(
        "Administrators create, calculate and submit payroll runs. Administrators and "
        "HR Managers can approve or reject submitted runs. HR Managers alone can "
        "finalise approved payroll. Rejection requires remarks."
    )
    try:
        runs = get_rows(
            """SELECT pr.payroll_run_id, pr.payroll_month, pr.payroll_year,
                      pr.run_name, pr.run_status, pr.created_by, pr.approved_by,
                      pr.approved_at, pr.processed_at, pr.reviewed_by,
                      pr.reviewed_at, pr.review_remarks,
                      COUNT(pd.payroll_detail_id) AS employee_count,
                      COALESCE(SUM(pd.gross_salary), 0) AS gross_payable_total,
                      COALESCE(SUM(pd.net_salary), 0) AS net_payable_total,
                      COALESCE(SUM(pd.employer_contributions), 0) AS employer_contributions_total
               FROM payroll_runs pr
               LEFT JOIN payroll_details pd ON pd.payroll_run_id=pr.payroll_run_id
               GROUP BY pr.payroll_run_id, pr.payroll_month, pr.payroll_year,
                        pr.run_name, pr.run_status, pr.created_by, pr.approved_by,
                        pr.approved_at, pr.processed_at, pr.reviewed_by,
                        pr.reviewed_at, pr.review_remarks
               ORDER BY pr.payroll_year DESC, pr.payroll_month DESC, pr.payroll_run_id DESC"""
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load payroll runs: {error}")
        return

    if not runs:
        st.info("No saved payroll runs yet. Create a monthly payroll run first.")
        return

    for run in runs:
        title = (
            f"Run #{run['payroll_run_id']} · {run['run_name']} · "
            f"{run['run_status']} · {run['employee_count']} employees"
        )
        with st.expander(title):
            c1, c2, c3 = st.columns(3)
            c1.metric("Gross payable", f"₹{Decimal(str(run['gross_payable_total'])):,.2f}")
            c2.metric("Net salary total", f"₹{Decimal(str(run['net_payable_total'])):,.2f}")
            c3.metric("Employer contributions", f"₹{Decimal(str(run['employer_contributions_total'])):,.2f}")
            if run.get("review_remarks"):
                st.markdown("**Review remarks**")
                st.write(run["review_remarks"])
            if run["approved_at"]:
                st.caption(f"Approved at: {run['approved_at']}")
            if run["processed_at"]:
                st.caption(f"Finalised at: {run['processed_at']}")

            status = run["run_status"]
            remarks = st.text_area(
                "Review remarks (mandatory for rejection)",
                key=f"payroll_review_remarks_{run['payroll_run_id']}",
            )
            action_cols = st.columns(3)
            if status == "Calculated":
                if role == "Administrator":
                    if action_cols[0].button(
                        "Submit for approval", key=f"payroll_submit_{run['payroll_run_id']}",
                        use_container_width=True
                    ):
                        _update_payroll_run_status(
                            run["payroll_run_id"], "Pending Approval", user["user_id"],
                            role, None, None
                        )
                        st.rerun()
                else:
                    st.info("Only an Administrator can submit this calculated payroll run.")
            elif status == "Pending Approval":
                if role in ("Administrator", "HR Manager"):
                    if action_cols[0].button(
                        "Approve payroll", type="primary",
                        key=f"payroll_approve_{run['payroll_run_id']}",
                        use_container_width=True
                    ):
                        _update_payroll_run_status(
                            run["payroll_run_id"], "Approved", user["user_id"],
                            role, "approved", remarks
                        )
                        st.rerun()
                    if action_cols[1].button(
                            "Reject payroll", key=f"payroll_reject_{run['payroll_run_id']}",
                            use_container_width=True
                        ):
                            if not remarks.strip():
                                st.error("Remarks are mandatory when rejecting payroll.")
                            else:
                                _update_payroll_run_status(
                                    run["payroll_run_id"], "Rejected", user["user_id"],
                                    role, "rejected", remarks
                                )
                                st.rerun()
                else:
                    st.info("Only Administrators and HR Managers can approve or reject payroll runs.")
            elif status == "Approved":
                if role == "HR Manager":
                    confirm = st.checkbox(
                        "I confirm this payroll has been reviewed and should be finalised.",
                        key=f"payroll_final_confirm_{run['payroll_run_id']}",
                    )
                    if action_cols[0].button(
                        "Finalise and lock payroll",
                        type="primary",
                        disabled=not confirm,
                        key=f"payroll_finalise_{run['payroll_run_id']}",
                        use_container_width=True,
                    ):
                        _update_payroll_run_status(
                            run["payroll_run_id"], "Processed", user["user_id"],
                            role, "finalised", remarks
                        )
                        st.rerun()
                else:
                    st.info("Payroll is approved and awaiting finalisation by an HR Manager.")
            elif status == "Rejected":
                st.warning("This payroll run was rejected. Create a corrected run for this period.")
            elif status == "Processed":
                st.success("Finalised and locked. Payment status is managed separately.")


def _update_payroll_run_status(run_id, new_status, actor_id, actor_role, action, remarks):
    connection = None
    cursor = None
    try:
        connection = get_connection()
        connection.start_transaction()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT run_status, created_by, approved_by FROM payroll_runs WHERE payroll_run_id=%s FOR UPDATE",
            (run_id,),
        )
        current = cursor.fetchone()
        if not current:
            raise ValueError("Payroll run was not found.")
        allowed = {
            "Pending Approval": {"Calculated"},
            "Approved": {"Pending Approval"},
            "Rejected": {"Pending Approval"},
            "Processed": {"Approved"},
        }
        if current["run_status"] not in allowed.get(new_status, set()):
            raise ValueError(
                f"Cannot change payroll from {current['run_status']} to {new_status}."
            )
        if new_status == "Pending Approval" and actor_role != "Administrator":
            raise ValueError("Only an Administrator can submit payroll for approval.")
        if new_status in ("Approved", "Rejected"):
            if actor_role not in ("Administrator", "HR Manager"):
                raise ValueError("Only an Administrator or HR Manager can approve or reject payroll.")
        if new_status == "Processed":
            if actor_role != "HR Manager":
                raise ValueError("Only an HR Manager can finalise payroll.")
            if not current["approved_by"]:
                raise ValueError("Payroll must be approved before it can be finalised.")
        if new_status == "Rejected" and not (remarks or "").strip():
            raise ValueError("Rejection remarks are mandatory.")
        if action == "approved":
            cursor.execute(
                """UPDATE payroll_runs
                   SET run_status='Approved', approved_by=%s, approved_at=NOW(),
                       reviewed_by=%s, reviewed_at=NOW(), review_remarks=%s
                   WHERE payroll_run_id=%s""",
                (actor_id, actor_id, (remarks or "").strip() or None, run_id),
            )
        elif action == "rejected":
            cursor.execute(
                """UPDATE payroll_runs
                   SET run_status='Rejected', reviewed_by=%s, reviewed_at=NOW(),
                       review_remarks=%s
                   WHERE payroll_run_id=%s""",
                (actor_id, actor_id, (remarks or "").strip(), run_id),
            )
        elif action == "finalised":
            cursor.execute(
                """UPDATE payroll_runs
                   SET run_status='Processed', processed_at=NOW()
                   WHERE payroll_run_id=%s""",
                (run_id,),
            )
        else:
            cursor.execute(
                "UPDATE payroll_runs SET run_status=%s WHERE payroll_run_id=%s",
                (new_status, run_id),
            )
        connection.commit()
        st.success(f"Payroll run #{run_id} updated to {new_status}.")
    except (mysql.connector.Error, ValueError) as error:
        if connection:
            connection.rollback()
        st.error(f"Could not update payroll run: {error}")
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def payroll_management_page(user):
    """Administrator/HR Manager payroll setup workspace."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to manage payroll.")
        return

    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · PAYROLL OPERATIONS</div>'
        '<h1>Payroll Management</h1>'
        '<p>Configure reusable earnings, deductions and employer contributions.</p></div>',
        unsafe_allow_html=True,
    )

    tab_labels = [
        "Add Salary Component",
        "Salary Components",
        "Employee Salary Assignment",
        "Salary Assignment Status",
    ]
    if user.get("role") in ("Administrator", "HR Manager"):
        tab_labels.append("Salary Approvals")
    if user.get("role") == "Administrator":
        tab_labels.append("Salary Structure Templates")
    tab_labels.extend(["Monthly Payroll Run", "Payroll Review & Approval"])
    tabs = st.tabs(tab_labels)
    configure_tab, list_tab = tabs[0], tabs[1]

    with tabs[2]:
        employee_salary_assignment_page(user)

    with tabs[3]:
        employee_salary_assignment_status_page()

    with tabs[-1]:
        payroll_review_approval_page(user)

    with configure_tab:
        st.markdown("#### Create a salary component")
        with st.form("create_salary_component_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            component_code = c1.text_input("Component code *", max_chars=30).strip().upper()
            component_name = c2.text_input("Component name *").strip()
            c3, c4 = st.columns(2)
            component_type = c3.selectbox(
                "Component type",
                ["Earning", "Deduction", "Employer Contribution"],
            )
            calculation_type = c4.selectbox(
                "Calculation type", ["Fixed", "Percentage", "Formula"]
            )
            c5, c6 = st.columns(2)
            default_amount = c5.number_input(
                "Default amount (₹)", min_value=0.0, value=0.0, step=500.0,
                disabled=calculation_type != "Fixed",
            )
            percentage_value = c6.number_input(
                "Percentage (%)", min_value=0.0, max_value=100.0, value=0.0,
                step=0.5, disabled=calculation_type != "Percentage",
            )
            calculation_base = st.text_input(
                "Calculation base (for percentage/formula)",
                placeholder="e.g. Basic Salary",
                disabled=calculation_type == "Fixed",
            )
            c7, c8, c9 = st.columns(3)
            is_taxable = c7.checkbox("Taxable", value=(component_type == "Earning"))
            is_statutory = c8.checkbox("Statutory component", value=False)
            display_order = c9.number_input(
                "Display order", min_value=0, max_value=999, value=0, step=1
            )
            submitted = st.form_submit_button(
                "Save salary component", use_container_width=True
            )

        if submitted:
            if not component_code or not component_name:
                st.error("Component code and component name are required.")
            elif calculation_type == "Percentage" and (
                percentage_value <= 0 or not calculation_base.strip()
            ):
                st.error("Percentage components require a percentage and calculation base.")
            elif calculation_type == "Formula" and not calculation_base.strip():
                st.error("Formula components require a calculation base or formula reference.")
            else:
                connection = None
                cursor = None
                try:
                    connection = get_connection()
                    cursor = connection.cursor()
                    cursor.execute(
                        """INSERT INTO salary_components (
                               component_code, component_name, component_type,
                               calculation_type, default_amount, percentage_value,
                               calculation_base, is_taxable, is_statutory,
                               is_active, display_order
                           ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE, %s)""",
                        (
                            component_code, component_name, component_type,
                            calculation_type,
                            default_amount if calculation_type == "Fixed" else 0,
                            percentage_value if calculation_type == "Percentage" else None,
                            calculation_base.strip() or None,
                            is_taxable, is_statutory, int(display_order),
                        ),
                    )
                    connection.commit()
                    st.success(f"Salary component '{component_name}' created.")
                    st.rerun()
                except mysql.connector.IntegrityError as error:
                    if getattr(error, "errno", None) == 1062:
                        st.error("That component code is already in use.")
                    else:
                        st.error(f"Could not create salary component: {error}")
                except mysql.connector.Error as error:
                    if connection:
                        connection.rollback()
                    st.error(f"Could not create salary component: {error}")
                finally:
                    if cursor:
                        cursor.close()
                    if connection and connection.is_connected():
                        connection.close()

    with list_tab:
        st.markdown("#### Configured salary components")
        try:
            components = get_rows(
                """SELECT component_id, component_code, component_name,
                          component_type, calculation_type, default_amount,
                          percentage_value, calculation_base, is_taxable,
                          is_statutory, is_active, display_order
                   FROM salary_components
                   ORDER BY display_order, component_name"""
            )
            if not components:
                st.info("No salary components configured yet.")
            else:
                st.dataframe(
                    [
                        {
                            "Code": row["component_code"],
                            "Component": row["component_name"],
                            "Type": row["component_type"],
                            "Calculation": row["calculation_type"],
                            "Default amount (₹)": float(row["default_amount"] or 0),
                            "Percentage": (
                                float(row["percentage_value"])
                                if row["percentage_value"] is not None else None
                            ),
                            "Taxable": bool(row["is_taxable"]),
                            "Statutory": bool(row["is_statutory"]),
                            "Status": "Active" if row["is_active"] else "Inactive",
                        }
                        for row in components
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
                st.caption(
                    "Component setup only. Percentage and formula calculations will be "
                    "applied by the payroll calculation engine in a later stage."
                )
                for component in components:
                    with st.expander(
                        f"Edit {component['component_name']} · {component['component_code']}"
                    ):
                        with st.form(f"edit_salary_component_{component['component_id']}"):
                            ec1, ec2 = st.columns(2)
                            edit_name = ec1.text_input(
                                "Component name", value=component["component_name"]
                            )
                            edit_type = ec2.selectbox(
                                "Component type",
                                ["Earning", "Deduction", "Employer Contribution"],
                                index=["Earning", "Deduction", "Employer Contribution"].index(
                                    component["component_type"]
                                ),
                            )
                            edit_calc = st.selectbox(
                                "Calculation type", ["Fixed", "Percentage", "Formula"],
                                index=["Fixed", "Percentage", "Formula"].index(
                                    component["calculation_type"]
                                ),
                            )
                            edit_amount = st.number_input(
                                "Default amount (₹)", min_value=0.0,
                                value=float(component["default_amount"] or 0),
                                step=500.0, disabled=edit_calc != "Fixed",
                            )
                            edit_percentage = st.number_input(
                                "Percentage (%)", min_value=0.0, max_value=100.0,
                                value=float(component["percentage_value"] or 0),
                                step=0.5, disabled=edit_calc != "Percentage",
                            )
                            edit_base = st.text_input(
                                "Calculation base",
                                value=component["calculation_base"] or "",
                                disabled=edit_calc == "Fixed",
                            )
                            ec3, ec4, ec5 = st.columns(3)
                            edit_taxable = ec3.checkbox(
                                "Taxable", value=bool(component["is_taxable"])
                            )
                            edit_statutory = ec4.checkbox(
                                "Statutory", value=bool(component["is_statutory"])
                            )
                            edit_active = ec5.checkbox(
                                "Active", value=bool(component["is_active"])
                            )
                            edit_order = st.number_input(
                                "Display order", min_value=0, max_value=999,
                                value=int(component["display_order"] or 0), step=1,
                            )
                            save_component = st.form_submit_button("Save changes")
                        if save_component:
                            if not edit_name.strip():
                                st.error("Component name is required.")
                            elif edit_calc == "Percentage" and (
                                edit_percentage <= 0 or not edit_base.strip()
                            ):
                                st.error("Percentage components require a percentage and calculation base.")
                            elif edit_calc == "Formula" and not edit_base.strip():
                                st.error("Formula components require a calculation base or formula reference.")
                            else:
                                connection = None
                                cursor = None
                                try:
                                    connection = get_connection()
                                    cursor = connection.cursor()
                                    cursor.execute(
                                        """UPDATE salary_components
                                           SET component_name=%s, component_type=%s,
                                               calculation_type=%s, default_amount=%s,
                                               percentage_value=%s, calculation_base=%s,
                                               is_taxable=%s, is_statutory=%s,
                                               is_active=%s, display_order=%s
                                           WHERE component_id=%s""",
                                        (
                                            edit_name.strip(), edit_type, edit_calc,
                                            edit_amount if edit_calc == "Fixed" else 0,
                                            edit_percentage if edit_calc == "Percentage" else None,
                                            edit_base.strip() or None,
                                            edit_taxable, edit_statutory, edit_active,
                                            int(edit_order), component["component_id"],
                                        ),
                                    )
                                    connection.commit()
                                    st.success("Salary component updated.")
                                    st.rerun()
                                except mysql.connector.Error as error:
                                    if connection:
                                        connection.rollback()
                                    st.error(f"Could not update salary component: {error}")
                                finally:
                                    if cursor:
                                        cursor.close()
                                    if connection and connection.is_connected():
                                        connection.close()
        except mysql.connector.Error as error:
            st.error(f"Could not load salary components: {error}")

    if user.get("role") in ("Administrator", "HR Manager"):
        with tabs[4]:
            salary_approval_page(user)

    if user.get("role") == "Administrator":
        with tabs[5]:
            st.markdown("#### Salary structure templates")
            st.caption(
                "Define how gross monthly salary is distributed. Percentages must total exactly 100%. "
                "Changing a template affects future assignments only; existing employee salary records "
                "and processed payroll snapshots are not changed automatically."
            )
            try:
                earning_components = get_rows(
                    """SELECT component_id, component_code, component_name, is_active
                       FROM salary_components
                       WHERE component_type='Earning'
                       ORDER BY display_order, component_name"""
                )
                non_earning_components = get_rows(
                    """SELECT component_id, component_code, component_name,
                              component_type, is_active
                       FROM salary_components
                       WHERE component_type IN ('Deduction', 'Employer Contribution')
                       ORDER BY component_type, display_order, component_name"""
                )
                templates = get_rows(
                    """SELECT template_id, template_code, template_name, description, is_active
                       FROM salary_structure_templates
                       ORDER BY template_name"""
                )
                if not earning_components:
                    st.warning("Create at least one Earning component before configuring a template.")
                else:
                    template_mode = st.radio(
                        "Template action",
                        ["Create template", "Edit existing template"],
                        horizontal=True,
                        key="salary_template_mode",
                    )
                    selected_template = None
                    if template_mode == "Edit existing template":
                        if not templates:
                            st.info("No templates exist yet. Choose Create template.")
                        else:
                            template_labels = {
                                f"{t['template_name']} ({t['template_code']})": t
                                for t in templates
                            }
                            selected_label = st.selectbox(
                                "Select template to edit",
                                list(template_labels),
                                key="salary_template_to_edit",
                            )
                            selected_template = template_labels[selected_label]

                    if template_mode == "Create template" or selected_template:
                        existing_components = []
                        if selected_template:
                            existing_components = get_rows(
                                """SELECT component_id, percentage_of_gross
                                   FROM salary_template_components
                                   WHERE template_id=%s""",
                                (selected_template["template_id"],),
                            )
                        existing_pct = {
                            int(row["component_id"]): float(row["percentage_of_gross"])
                            for row in existing_components
                        }
                        with st.form(
                            f"salary_template_form_{selected_template['template_id'] if selected_template else 'new'}"
                        ):
                            c1, c2 = st.columns(2)
                            template_code = c1.text_input(
                                "Template code *",
                                value=selected_template["template_code"] if selected_template else "STANDARD",
                            ).strip().upper()
                            template_name = c2.text_input(
                                "Template name *",
                                value=selected_template["template_name"] if selected_template else "Standard Salary Structure",
                            ).strip()
                            description = st.text_area(
                                "Description",
                                value=(selected_template.get("description") or "") if selected_template else
                                      "Default salary distribution: Basic 50%, HRA 20%, Special 25%, Other 5%.",
                            )
                            st.markdown("**All components available for this template**")
                            all_template_components = earning_components + non_earning_components
                            all_component_options = {
                                f"{component['component_name']} ({component['component_code']}) · {component.get('component_type', 'Earning')}"
                                + ("" if component["is_active"] else " · INACTIVE"):
                                    int(component["component_id"])
                                for component in all_template_components
                            }
                            default_all_ids = (
                                list(existing_pct.keys()) if selected_template
                                else [
                                    int(component["component_id"])
                                    for component in all_template_components
                                    if component["is_active"]
                                ]
                            )
                            selected_all_labels = st.multiselect(
                                "Add or remove components",
                                options=list(all_component_options.keys()),
                                default=[
                                    label for label, component_id in all_component_options.items()
                                    if component_id in default_all_ids
                                ],
                                help="All created Earning, Deduction and Employer Contribution components are listed here. "
                                     "Only Earnings receive a percentage of gross; deductions and employer contributions "
                                     "are configured separately and do not count toward the 100% allocation.",
                                key=f"salary_template_all_components_{selected_template['template_id'] if selected_template else 'new'}",
                            )
                            selected_all_ids = {
                                all_component_options[label] for label in selected_all_labels
                            }
                            earning_ids = {
                                int(component["component_id"]) for component in earning_components
                            }
                            selected_component_ids = selected_all_ids & earning_ids
                            selected_non_earning_ids = selected_all_ids - earning_ids

                            st.markdown("**Earning component percentages of gross salary**")
                            percentages = {}
                            defaults = {"BASIC": 50.0, "HRA": 20.0, "SPECIAL": 25.0, "OTHER": 5.0}
                            for component in earning_components:
                                component_id = int(component["component_id"])
                                if component_id not in selected_component_ids or not component["is_active"]:
                                    continue
                                default_pct = existing_pct.get(
                                    component_id,
                                    defaults.get(component["component_code"], 0.0)
                                )
                                percentages[component_id] = st.number_input(
                                    f"{component['component_name']} ({component['component_code']}) · %",
                                    min_value=0.0,
                                    max_value=100.0,
                                    value=float(default_pct),
                                    step=0.5,
                                    key=f"salary_template_pct_{selected_template['template_id'] if selected_template else 'new'}_{component_id}",
                                )
                            if not selected_component_ids:
                                st.warning("Select at least one active Earning component.")
                            st.caption(
                                "Selected deductions and employer contributions are included separately. "
                                "They do not affect the 100% earning allocation."
                            )
                            total_percentage = sum(percentages.values())
                            st.metric("Total earnings allocation", f"{total_percentage:.2f}%")
                            st.caption("The template can only be saved when the total is exactly 100%.")
                            save_template = st.form_submit_button(
                                "Save salary template", use_container_width=True
                            )

                        if save_template:
                            for non_earning_component_id in selected_non_earning_ids:
                                percentages[non_earning_component_id] = 0.0
                            inactive_selected_ids = {
                                int(component["component_id"])
                                for component in earning_components + non_earning_components
                                if not component["is_active"]
                            } & selected_all_ids
                            if not template_code or not template_name:
                                st.error("Template code and name are required.")
                            elif inactive_selected_ids:
                                st.error("Inactive components are shown for visibility but cannot be added to a template. Activate them under Salary Components first.")
                            elif not selected_component_ids:
                                st.error("Select at least one earning component.")
                            elif abs(total_percentage - 100.0) > 0.0001:
                                st.error(
                                    f"Percentages currently total {total_percentage:.2f}%. "
                                    "Adjust them to exactly 100% before saving."
                                )
                            else:
                                connection = None
                                cursor = None
                                try:
                                    connection = get_connection()
                                    connection.start_transaction()
                                    cursor = connection.cursor()
                                    if selected_template:
                                        template_id = int(selected_template["template_id"])
                                        cursor.execute(
                                            """UPDATE salary_structure_templates
                                               SET template_code=%s, template_name=%s,
                                                   description=%s
                                               WHERE template_id=%s""",
                                            (template_code, template_name, description.strip() or None, template_id),
                                        )
                                        cursor.execute(
                                            "DELETE FROM salary_template_components WHERE template_id=%s",
                                            (template_id,),
                                        )
                                    else:
                                        cursor.execute(
                                            """INSERT INTO salary_structure_templates
                                               (template_code, template_name, description, is_active, created_by)
                                               VALUES (%s, %s, %s, TRUE, %s)""",
                                            (template_code, template_name, description.strip() or None, user["user_id"]),
                                        )
                                        template_id = cursor.lastrowid

                                    for component_id, percentage in percentages.items():
                                        cursor.execute(
                                            """INSERT INTO salary_template_components
                                               (template_id, component_id, percentage_of_gross)
                                               VALUES (%s, %s, %s)""",
                                            (template_id, component_id, percentage),
                                        )
                                    connection.commit()
                                    st.success(
                                        f"Salary template '{template_name}' saved with a 100% allocation."
                                    )
                                    st.rerun()
                                except mysql.connector.IntegrityError as error:
                                    if connection:
                                        connection.rollback()
                                    if getattr(error, "errno", None) == 1062:
                                        st.error("That template code is already in use.")
                                    else:
                                        st.error(f"Could not save template: {error}")
                                except (mysql.connector.Error, RuntimeError) as error:
                                    if connection:
                                        connection.rollback()
                                    st.error(f"Could not save template: {error}")
                                finally:
                                    if cursor:
                                        cursor.close()
                                    if connection and connection.is_connected():
                                        connection.close()

                if templates:
                    st.markdown("#### Existing templates")
                    for template in templates:
                        with st.expander(
                            f"{template['template_name']} · {template['template_code']} "
                            f"({'Active' if template['is_active'] else 'Inactive'})"
                        ):
                            details = get_rows(
                                """SELECT sc.component_code, sc.component_name, sc.component_type,
                                          stc.percentage_of_gross
                                   FROM salary_template_components stc
                                   JOIN salary_components sc ON sc.component_id=stc.component_id
                                   WHERE stc.template_id=%s
                                   ORDER BY sc.display_order, sc.component_name""",
                                (template["template_id"],),
                            )
                            st.dataframe(
                                [
                                    {
                                        "Code": row["component_code"],
                                        "Component": row["component_name"],
                                        "Type": row["component_type"],
                                        "% of gross": (
                                            f"{float(row['percentage_of_gross']):.2f}%"
                                            if row["component_type"] == "Earning" else "Configured separately"
                                        ),
                                    }
                                    for row in details
                                ],
                                use_container_width=True,
                                hide_index=True,
                            )
                            if template["is_active"]:
                                if st.button(
                                    "Deactivate template",
                                    key=f"deactivate_salary_template_{template['template_id']}",
                                ):
                                    try:
                                        connection = get_connection()
                                        cursor = connection.cursor()
                                        cursor.execute(
                                            """UPDATE salary_structure_templates
                                               SET is_active=FALSE WHERE template_id=%s""",
                                            (template["template_id"],),
                                        )
                                        connection.commit()
                                        cursor.close()
                                        connection.close()
                                        st.success("Template deactivated.")
                                        st.rerun()
                                    except mysql.connector.Error as error:
                                        st.error(f"Could not deactivate template: {error}")
            except mysql.connector.Error as error:
                st.error(f"Could not load salary template configuration: {error}")




    with tabs[-2]:
        monthly_payroll_run_page(user)



def _money(value):
    return f"₹{Decimal(str(value or 0)):,.2f}"


def _build_payslip_pdf(employee, payroll, components):
    """Build a downloadable PDF payslip from immutable payroll snapshots."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

    # Helvetica does not contain the Indian Rupee glyph (U+20B9). Register a
    # Unicode TrueType font and embed it in the PDF so ₹ renders correctly.
    font_candidates = [
        (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
        (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
         "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
    ]
    regular_font_path = bold_font_path = None
    for regular_candidate, bold_candidate in font_candidates:
        if os.path.isfile(regular_candidate):
            regular_font_path = regular_candidate
            bold_font_path = bold_candidate if os.path.isfile(bold_candidate) else regular_candidate
            break
    if regular_font_path:
        pdfmetrics.registerFont(TTFont("HRNexusUnicode", regular_font_path))
        pdfmetrics.registerFont(TTFont("HRNexusUnicode-Bold", bold_font_path))
        pdfmetrics.registerFontFamily(
            "HRNexusUnicode", normal="HRNexusUnicode",
            bold="HRNexusUnicode-Bold", italic="HRNexusUnicode",
            boldItalic="HRNexusUnicode-Bold",
        )
        pdf_font = "HRNexusUnicode"
        pdf_bold_font = "HRNexusUnicode-Bold"
    else:
        # Last-resort readable fallback for machines without a known Unicode font.
        pdf_font = "Helvetica"
        pdf_bold_font = "Helvetica-Bold"

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=42, leftMargin=42,
                            topMargin=38, bottomMargin=38)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("PayslipTitle", parent=styles["Title"],
                                 fontName=pdf_bold_font,
                                 textColor=colors.HexColor("#17224B"), spaceAfter=5)
    small = ParagraphStyle("PayslipSmall", parent=styles["Normal"], fontName=pdf_font,
                           fontSize=8, textColor=colors.HexColor("#5B6478"))
    heading_style = ParagraphStyle("PayslipSectionHeading", parent=styles["Heading2"],
                                   fontName=pdf_bold_font)
    story = [Paragraph("HR NEXUS", title_style),
             Paragraph("MONTHLY SALARY PAYSLIP · CONFIDENTIAL", small), Spacer(1, 16)]
    month_name = date(int(payroll["payroll_year"]), int(payroll["payroll_month"]), 1).strftime("%B %Y")
    info = [
        ["Employee", employee.get("employee_name", ""), "Employee ID", employee.get("employee_code", "")],
        ["Department", employee.get("department_name") or "—", "Location", employee.get("location_name") or "—"],
        ["Pay period", month_name, "Payroll run", f"#{payroll['payroll_run_id']}"],
    ]
    info_table = Table(info, colWidths=[75, 175, 75, 175])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (0,-1), colors.HexColor("#EEF1F8")),
        ("BACKGROUND", (2,0), (2,-1), colors.HexColor("#EEF1F8")),
        ("TEXTCOLOR", (0,0), (0,-1), colors.HexColor("#34405F")),
        ("TEXTCOLOR", (2,0), (2,-1), colors.HexColor("#34405F")),
        ("FONTNAME", (0,0), (-1,-1), pdf_font),
        ("FONTNAME", (0,0), (0,-1), pdf_bold_font),
        ("FONTNAME", (2,0), (2,-1), pdf_bold_font),
        ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#D9DEEA")),
        ("PADDING", (0,0), (-1,-1), 7),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ]))
    story += [info_table, Spacer(1, 18)]
    rows = [["Salary component", "Category", "Amount (INR)"]]
    for item in components:
        rows.append([item["component_name"], item["component_type"], _money(item["amount"])])
    monthly_gross = Decimal(str(payroll.get("total_earnings") or 0))
    gross_payable = Decimal(str(payroll.get("gross_salary") or 0))
    lop = max(Decimal("0.00"), monthly_gross - gross_payable)
    # LOP is shown separately because it is a payroll adjustment, not an earning.
    if lop > 0 and not any("loss of pay" in str(x["component_name"]).lower() or str(x["component_name"]).lower() == "lop" for x in components):
        rows.append(["Loss of Pay", "Deduction", _money(lop)])
    comp_table = Table(rows, colWidths=[250, 105, 145], repeatRows=1)
    comp_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17224B")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("ALIGN", (2,1), (2,-1), "RIGHT"),
        ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#D9DEEA")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F7F8FC")]),
        ("PADDING", (0,0), (-1,-1), 7),
    ]))
    comp_table.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,-1), pdf_font),
        ("FONTNAME", (0,0), (-1,0), pdf_bold_font),
    ]))
    story += [Paragraph("Salary breakdown", heading_style), comp_table, Spacer(1, 16)]
    deductions = Decimal(str(payroll.get("total_deductions") or 0))
    employer = Decimal(str(payroll.get("employer_contributions") or 0))
    summary = [
        ["Monthly gross earnings", _money(monthly_gross)],
        ["Loss of Pay", _money(lop)],
        ["Gross payable", _money(gross_payable)],
        ["Total deductions (including LOP)", _money(deductions)],
        ["Net salary payable", _money(payroll.get("net_salary"))],
        ["Employer contributions (informational)", _money(employer)],
    ]
    summary_table = Table(summary, colWidths=[350, 150])
    summary_table.setStyle(TableStyle([
        ("FONTNAME", (0,0), (-1,-1), pdf_font),
        ("ALIGN", (1,0), (1,-1), "RIGHT"),
        ("FONTNAME", (0,2), (-1,2), pdf_bold_font),
        ("BACKGROUND", (0,4), (-1,4), colors.HexColor("#E9F4EE")),
        ("FONTNAME", (0,4), (-1,4), pdf_bold_font),
        ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#D9DEEA")),
        ("PADDING", (0,0), (-1,-1), 7),
    ]))
    story += [summary_table, Spacer(1, 18),
              Paragraph("This payslip is generated from the finalised payroll record in HR Nexus. "
                        "Employer contributions are shown for information and are not deducted from net salary.", small)]
    doc.build(story)
    return buffer.getvalue()


def employee_payslips_page(user):
    """Employees can access only their own payslips from finalised payroll runs."""
    st.markdown("#### My monthly payslips")
    st.caption("Only payroll runs finalised by an HR Manager are available here.")
    employee_id = get_employee_id_for_user(user)
    if not employee_id:
        st.warning("Your login is not linked to an employee record. Please contact HR.")
        return
    try:
        payslips = get_rows(
            """SELECT pd.payroll_detail_id, pd.payroll_run_id, pd.total_earnings,
                      pd.total_deductions, pd.employer_contributions, pd.gross_salary,
                      pd.net_salary, pd.working_days, pd.payable_days, pd.unpaid_leave_days,
                      pr.payroll_month, pr.payroll_year, pr.processed_at,
                      e.employee_code, CONCAT(e.first_name,' ',e.last_name) AS employee_name,
                      d.department_name, l.location_name
               FROM payroll_details pd
               JOIN payroll_runs pr ON pr.payroll_run_id=pd.payroll_run_id
               JOIN employees e ON e.employee_id=pd.employee_id
               LEFT JOIN departments d ON d.department_id=e.department_id
               LEFT JOIN locations l ON l.location_id=e.location_id
               WHERE pd.employee_id=%s AND pr.run_status='Processed'
               ORDER BY pr.payroll_year DESC, pr.payroll_month DESC, pr.payroll_run_id DESC""",
            (employee_id,),
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load your payslips: {error}")
        return
    if not payslips:
        st.info("No finalised payslips are available yet. Your payslip will appear after HR finalises payroll.")
        return
    options = {
        f"{date(int(row['payroll_year']), int(row['payroll_month']), 1):%B %Y} · Run #{row['payroll_run_id']}": row
        for row in payslips
    }
    selected_label = st.selectbox("Select pay period", list(options.keys()), key="employee_payslip_period")
    payroll = options[selected_label]
    components = get_rows(
        """SELECT component_name, component_type, amount
           FROM payroll_component_details WHERE payroll_detail_id=%s
           ORDER BY component_type, component_name""",
        (payroll["payroll_detail_id"],),
    )
    monthly_gross = Decimal(str(payroll.get("total_earnings") or 0))
    gross_payable = Decimal(str(payroll.get("gross_salary") or 0))
    lop = max(Decimal("0.00"), monthly_gross - gross_payable)
    k1, k2, k3 = st.columns(3)
    k1.metric("Monthly gross", _money(monthly_gross))
    k2.metric("Loss of Pay", _money(lop))
    k3.metric("Net salary", _money(payroll["net_salary"]))
    st.markdown("**Earnings, deductions and employer contributions**")
    display = [{"Component": x["component_name"], "Category": x["component_type"],
                "Amount": _money(x["amount"])} for x in components]
    if lop > 0 and not any("loss of pay" in str(x["component_name"]).lower() or str(x["component_name"]).lower() == "lop" for x in components):
        display.insert(0, {"Component": "Loss of Pay", "Category": "Deduction", "Amount": _money(lop)})
    st.dataframe(display, use_container_width=True, hide_index=True)
    st.markdown("**Payroll summary**")
    st.dataframe([
        {"Description": "Gross payable", "Amount": _money(gross_payable)},
        {"Description": "Total deductions (including LOP)", "Amount": _money(payroll["total_deductions"])},
        {"Description": "Net salary payable", "Amount": _money(payroll["net_salary"])},
        {"Description": "Employer contributions (informational)", "Amount": _money(payroll["employer_contributions"])},
    ], use_container_width=True, hide_index=True)
    employee = {"employee_name": payroll["employee_name"], "employee_code": payroll["employee_code"],
                "department_name": payroll.get("department_name"), "location_name": payroll.get("location_name")}
    try:
        pdf = _build_payslip_pdf(employee, payroll, components)
    except ModuleNotFoundError as error:
        if error.name == "reportlab":
            st.error("PDF generation needs the ReportLab package, which is not installed in this Python environment.")
            st.code("python -m pip install reportlab", language="powershell")
            st.caption("After installation, restart Streamlit and reopen My Payslips. Your payroll data is unaffected.")
        else:
            st.error(f"Could not generate the payslip PDF: missing dependency {error.name}.")
        return
    except Exception as error:
        st.error(f"Could not generate the payslip PDF: {error}")
        return
    filename = f"Payslip_{payroll['payroll_year']}_{int(payroll['payroll_month']):02d}_{payroll['employee_code']}.pdf"
    st.download_button("Download payslip (PDF)", data=pdf, file_name=filename,
                       mime="application/pdf", type="primary")


def payroll_reports_page(user):
    """Payroll reporting for Administrators and HR Managers, limited to finalised runs."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to access payroll reports.")
        return
    st.markdown("#### Payroll reports")
    st.caption("Reports include finalised payroll runs only, so provisional figures are excluded.")
    try:
        rows = get_rows(
            """SELECT pr.payroll_run_id, pr.payroll_month, pr.payroll_year, pr.processed_at,
                      pd.employee_id, e.employee_code,
                      CONCAT(e.first_name,' ',e.last_name) AS employee_name,
                      d.department_name, l.location_name, pd.total_earnings,
                      pd.total_deductions, pd.employer_contributions, pd.gross_salary,
                      pd.net_salary, pd.working_days, pd.payable_days, pd.unpaid_leave_days
               FROM payroll_runs pr
               JOIN payroll_details pd ON pd.payroll_run_id=pr.payroll_run_id
               JOIN employees e ON e.employee_id=pd.employee_id
               LEFT JOIN departments d ON d.department_id=e.department_id
               LEFT JOIN locations l ON l.location_id=e.location_id
               WHERE pr.run_status='Processed'
               ORDER BY pr.payroll_year DESC, pr.payroll_month DESC, e.employee_code"""
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load payroll reports: {error}")
        return
    if not rows:
        st.info("No finalised payroll data is available for reporting yet.")
        return

    available_years = sorted({int(r["payroll_year"]) for r in rows}, reverse=True)
    month_names = ["January", "February", "March", "April", "May", "June",
                   "July", "August", "September", "October", "November", "December"]
    available_months = [
        month_names[number - 1]
        for number in sorted({int(r["payroll_month"]) for r in rows})
    ]
    available_departments = sorted({
        r["department_name"] for r in rows if r.get("department_name")
    })

    st.markdown("**Report filters**")
    c1, c2, c3 = st.columns(3)
    year_options = ["All"] + available_years
    month_options = ["All"] + available_months
    department_options = ["All"] + available_departments

    selected_years = c1.multiselect(
        "Year",
        options=year_options,
        default=["All"],
        key="payroll_report_years",
        help="Choose one or more years, or keep All selected to include every year.",
    )
    selected_months = c2.multiselect(
        "Month",
        options=month_options,
        default=["All"],
        key="payroll_report_months",
        help="Choose one or more months, or keep All selected to include every month.",
    )
    selected_departments = c3.multiselect(
        "Department",
        options=department_options,
        default=["All"],
        key="payroll_report_departments",
        help="Choose one or more departments, or keep All selected to include every department.",
    )

    if not selected_years:
        st.warning("Select at least one year or choose All.")
        return
    if not selected_months:
        st.warning("Select at least one month or choose All.")
        return
    if not selected_departments:
        st.warning("Select at least one department or choose All.")
        return

    all_years = "All" in selected_years
    all_months = "All" in selected_months
    all_departments = "All" in selected_departments
    year_set = set(available_years if all_years else selected_years)
    month_set = set(range(1, 13) if all_months else [
        month_names.index(name) + 1 for name in selected_months
    ])
    department_set = set(available_departments if all_departments else selected_departments)

    filtered = [
        r for r in rows
        if int(r["payroll_year"]) in year_set
        and int(r["payroll_month"]) in month_set
        and (r.get("department_name") or "") in department_set
    ]
    if not filtered:
        st.info("No finalised payroll records match the selected filters.")
        return

    gross_total = sum((Decimal(str(r["total_earnings"] or 0)) for r in filtered), Decimal("0.00"))
    net_total = sum((Decimal(str(r["net_salary"] or 0)) for r in filtered), Decimal("0.00"))
    employer_total = sum((Decimal(str(r["employer_contributions"] or 0)) for r in filtered), Decimal("0.00"))
    a, b, c, d = st.columns(4)
    a.metric("Payroll records", len(filtered))
    b.metric("Monthly gross total", _money(gross_total))
    c.metric("Net salary total", _money(net_total))
    d.metric("Employer contributions", _money(employer_total))

    report_rows = []
    for r in filtered:
        lop = max(
            Decimal("0.00"),
            Decimal(str(r["total_earnings"] or 0)) - Decimal(str(r["gross_salary"] or 0)),
        )
        report_rows.append({
            "Payroll period": f"{date(int(r['payroll_year']), int(r['payroll_month']), 1):%B %Y}",
            "Employee code": r["employee_code"],
            "Employee": r["employee_name"],
            "Department": r.get("department_name") or "",
            "Location": r.get("location_name") or "",
            "Monthly gross (INR)": float(r["total_earnings"] or 0),
            "LOP (INR)": float(lop),
            "Gross payable (INR)": float(r["gross_salary"] or 0),
            "Total deductions (INR)": float(r["total_deductions"] or 0),
            "Net salary (INR)": float(r["net_salary"] or 0),
            "Employer contributions (INR)": float(r["employer_contributions"] or 0),
            "Working days": r["working_days"],
            "Payable days": r["payable_days"],
            "LOP days": float(r["unpaid_leave_days"] or 0),
        })

    st.dataframe(report_rows, use_container_width=True, hide_index=True)
    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=list(report_rows[0].keys()))
    writer.writeheader()
    writer.writerows(report_rows)
    st.download_button(
        "Export payroll report (CSV)",
        data=csv_buffer.getvalue().encode("utf-8-sig"),
        file_name="HR_Nexus_Payroll_Report.csv",
        mime="text/csv",
    )


def leave_reports_page(user):
    """Organisation-wide leave utilisation, request trends and balance reports."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to access leave reports.")
        return

    st.markdown("#### Leave reports & analytics")
    st.caption(
        "Review employee leave applications, department-wise utilisation, "
        "request statuses and annual paid-leave balances."
    )

    try:
        requests = get_rows(
            """SELECT lr.leave_request_id, lr.employee_id, e.employee_code,
                      CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                      d.department_name, l.location_name,
                      lt.leave_type_name, lt.is_paid,
                      lr.start_date, lr.end_date, lr.total_days,
                      lr.request_status, lr.reason, lr.approval_remarks
               FROM leave_requests lr
               JOIN employees e ON e.employee_id = lr.employee_id
               LEFT JOIN departments d ON d.department_id = e.department_id
               LEFT JOIN locations l ON l.location_id = e.location_id
               JOIN leave_types lt ON lt.leave_type_id = lr.leave_type_id
               ORDER BY lr.start_date DESC, e.employee_code"""
        )
        employees = get_rows(
            """SELECT e.employee_id, e.employee_code,
                      CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                      d.department_name
               FROM employees e
               LEFT JOIN departments d ON d.department_id = e.department_id
               WHERE e.employment_status = 'Active'
               ORDER BY e.employee_code"""
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load leave reports: {error}")
        return

    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    available_years = sorted(
        {r["start_date"].year for r in requests if r.get("start_date")},
        reverse=True,
    )
    available_months = sorted(
        {r["start_date"].month for r in requests if r.get("start_date")}
    )
    available_departments = sorted({
        r["department_name"] for r in requests if r.get("department_name")
    })
    available_types = sorted({r["leave_type_name"] for r in requests})
    available_statuses = sorted({r["request_status"] for r in requests})

    st.markdown("**Leave request filters**")
    c1, c2, c3 = st.columns(3)
    c4, c5 = st.columns(2)
    selected_years = c1.multiselect(
        "Year", ["All"] + available_years, default=["All"],
        key="leave_report_years",
    )
    selected_months = c2.multiselect(
        "Month", ["All"] + [month_names[m - 1] for m in available_months],
        default=["All"], key="leave_report_months",
    )
    selected_departments = c3.multiselect(
        "Department", ["All"] + available_departments, default=["All"],
        key="leave_report_departments",
    )
    selected_types = c4.multiselect(
        "Leave type", ["All"] + available_types, default=["All"],
        key="leave_report_types",
    )
    selected_statuses = c5.multiselect(
        "Request status", ["All"] + available_statuses, default=["All"],
        key="leave_report_statuses",
    )

    if not all([
        selected_years, selected_months, selected_departments,
        selected_types, selected_statuses
    ]):
        st.warning("Select at least one value in each filter, or choose All.")
        return

    filtered = [
        r for r in requests
        if ("All" in selected_years or r["start_date"].year in selected_years)
        and ("All" in selected_months or
             month_names[r["start_date"].month - 1] in selected_months)
        and ("All" in selected_departments or
             (r.get("department_name") or "") in selected_departments)
        and ("All" in selected_types or r["leave_type_name"] in selected_types)
        and ("All" in selected_statuses or r["request_status"] in selected_statuses)
    ]

    approved_days = sum(
        (Decimal(str(r["total_days"] or 0)) for r in filtered
         if r["request_status"] == "Approved"),
        Decimal("0.00"),
    )
    pending_days = sum(
        (Decimal(str(r["total_days"] or 0)) for r in filtered
         if r["request_status"] == "Pending"),
        Decimal("0.00"),
    )
    pending_count = sum(1 for r in filtered if r["request_status"] == "Pending")
    rejected_count = sum(1 for r in filtered if r["request_status"] == "Rejected")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Leave requests", len(filtered))
    k2.metric("Approved leave days", f"{approved_days:.2f}")
    k3.metric("Pending requests", pending_count)
    k4.metric("Rejected requests", rejected_count)

    if filtered:
        report_rows = [{
            "Employee code": r["employee_code"],
            "Employee": r["employee_name"],
            "Department": r.get("department_name") or "",
            "Location": r.get("location_name") or "",
            "Leave type": r["leave_type_name"],
            "Paid leave": "Yes" if r["is_paid"] else "No",
            "From": r["start_date"].isoformat(),
            "To": r["end_date"].isoformat(),
            "Working days": float(r["total_days"] or 0),
            "Status": r["request_status"],
            "Reason": r.get("reason") or "",
            "HR remarks": r.get("approval_remarks") or "",
        } for r in filtered]
        st.markdown("**Employee leave request details**")
        st.dataframe(report_rows, use_container_width=True, hide_index=True)

        csv_buffer = io.StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=list(report_rows[0].keys()))
        writer.writeheader()
        writer.writerows(report_rows)
        st.download_button(
            "Export leave request report (CSV)",
            data=csv_buffer.getvalue().encode("utf-8-sig"),
            file_name="HR_Nexus_Leave_Request_Report.csv",
            mime="text/csv",
        )
    else:
        st.info("No leave requests match the selected filters.")

    st.markdown("---")
    st.markdown("#### Department-wise leave utilisation")
    department_totals = {}
    for row in filtered:
        department = row.get("department_name") or "Unassigned"
        totals = department_totals.setdefault(
            department, {"Approved days": Decimal("0.00"),
                         "Pending days": Decimal("0.00"),
                         "Requests": 0}
        )
        totals["Requests"] += 1
        if row["request_status"] == "Approved":
            totals["Approved days"] += Decimal(str(row["total_days"] or 0))
        elif row["request_status"] == "Pending":
            totals["Pending days"] += Decimal(str(row["total_days"] or 0))

    if department_totals:
        department_rows = [{
            "Department": department,
            "Requests": values["Requests"],
            "Approved leave days": float(values["Approved days"]),
            "Pending leave days": float(values["Pending days"]),
        } for department, values in sorted(department_totals.items())]
        st.dataframe(department_rows, use_container_width=True, hide_index=True)
        department_csv = io.StringIO()
        department_writer = csv.DictWriter(
            department_csv, fieldnames=list(department_rows[0].keys())
        )
        department_writer.writeheader()
        department_writer.writerows(department_rows)
        st.download_button(
            "Export department utilisation (CSV)",
            data=department_csv.getvalue().encode("utf-8-sig"),
            file_name="HR_Nexus_Department_Leave_Utilisation.csv",
            mime="text/csv",
        )
    else:
        st.info("No department leave utilisation is available for the selected filters.")

    st.markdown("---")
    st.markdown("#### Current annual paid-leave balances")
    balance_years = sorted(
        {date.today().year} |
        {r["start_date"].year for r in requests if r.get("start_date")},
        reverse=True,
    )
    balance_year = st.selectbox(
        "Balance year", balance_years, key="leave_balance_report_year"
    )
    balance_rows = []
    try:
        for employee in employees:
            for balance in leave_balance_rows(employee["employee_id"], int(balance_year)):
                balance_rows.append({
                    "Employee code": employee["employee_code"],
                    "Employee": employee["employee_name"],
                    "Department": employee.get("department_name") or "",
                    "Leave type": balance["Leave type"],
                    "Annual entitlement": balance["Annual entitlement"],
                    "Used": balance["Used"],
                    "Pending": balance["Pending"],
                    "Available": balance["Available"],
                })
    except mysql.connector.Error as error:
        st.error(f"Could not calculate annual leave balances: {error}")
        return

    if balance_rows:
        st.dataframe(balance_rows, use_container_width=True, hide_index=True)
        balance_csv = io.StringIO()
        balance_writer = csv.DictWriter(
            balance_csv, fieldnames=list(balance_rows[0].keys())
        )
        balance_writer.writeheader()
        balance_writer.writerows(balance_rows)
        st.download_button(
            "Export annual leave balances (CSV)",
            data=balance_csv.getvalue().encode("utf-8-sig"),
            file_name=f"HR_Nexus_Leave_Balances_{balance_year}.csv",
            mime="text/csv",
        )
    else:
        st.info("No active paid-leave balances are available for this year.")



def attendance_reports_page(user):
    """Organisation-wide attendance summaries, employee history and trends."""
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to access attendance reports.")
        return

    st.markdown("#### Attendance reports & analytics")
    st.caption(
        "Analyse recorded attendance by period, department, employee and status. "
        "Only saved attendance entries are included; dates without an attendance record "
        "are not assumed to be Absent."
    )

    try:
        rows = get_rows(
            """SELECT a.attendance_date, e.employee_id, e.employee_code,
                      CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
                      d.department_name, l.location_name,
                      a.attendance_status, a.check_in_time, a.check_out_time,
                      a.remarks
               FROM attendance a
               JOIN employees e ON e.employee_id = a.employee_id
               LEFT JOIN departments d ON d.department_id = e.department_id
               LEFT JOIN locations l ON l.location_id = e.location_id
               ORDER BY a.attendance_date DESC, e.employee_code"""
        )
    except mysql.connector.Error as error:
        st.error(f"Could not load attendance reports: {error}")
        return

    if not rows:
        st.info("No attendance records are available for reporting yet.")
        return

    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December"
    ]
    available_years = sorted(
        {r["attendance_date"].year for r in rows if r.get("attendance_date")},
        reverse=True,
    )
    available_months = sorted(
        {r["attendance_date"].month for r in rows if r.get("attendance_date")}
    )
    available_departments = sorted({
        r["department_name"] for r in rows if r.get("department_name")
    })
    available_statuses = sorted({r["attendance_status"] for r in rows})

    st.markdown("**Attendance report filters**")
    c1, c2, c3 = st.columns(3)
    c4 = st.columns(1)[0]
    selected_years = c1.multiselect(
        "Year", ["All"] + available_years, default=["All"],
        key="attendance_report_years",
    )
    selected_months = c2.multiselect(
        "Month", ["All"] + [month_names[m - 1] for m in available_months],
        default=["All"], key="attendance_report_months",
    )
    selected_departments = c3.multiselect(
        "Department", ["All"] + available_departments, default=["All"],
        key="attendance_report_departments",
    )
    selected_statuses = c4.multiselect(
        "Attendance status", ["All"] + available_statuses, default=["All"],
        key="attendance_report_statuses",
    )

    if not all([selected_years, selected_months, selected_departments, selected_statuses]):
        st.warning("Select at least one value in each filter, or choose All.")
        return

    filtered = [
        r for r in rows
        if ("All" in selected_years or r["attendance_date"].year in selected_years)
        and ("All" in selected_months or
             month_names[r["attendance_date"].month - 1] in selected_months)
        and ("All" in selected_departments or
             (r.get("department_name") or "") in selected_departments)
        and ("All" in selected_statuses or r["attendance_status"] in selected_statuses)
    ]

    status_counts = {
        status: sum(1 for r in filtered if r["attendance_status"] == status)
        for status in ("Present", "Absent", "Half Day", "On Leave")
    }
    total_records = len(filtered)
    present_equivalent = status_counts["Present"] + (status_counts["Half Day"] * 0.5)
    attendance_share = (present_equivalent / total_records * 100) if total_records else 0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Attendance records", total_records)
    k2.metric("Present", status_counts["Present"])
    k3.metric("Absent", status_counts["Absent"])
    k4.metric("Half days", status_counts["Half Day"])
    k5.metric("On leave", status_counts["On Leave"])
    st.caption(
        f"Present-equivalent share of recorded entries (Present + 0.5 × Half Day): "
        f"{attendance_share:.1f}%"
    )

    st.markdown("---")
    st.markdown("#### Employee-wise attendance details")
    if filtered:
        detail_rows = [{
            "Date": r["attendance_date"].isoformat(),
            "Employee code": r["employee_code"],
            "Employee": r["employee_name"],
            "Department": r.get("department_name") or "",
            "Location": r.get("location_name") or "",
            "Status": r["attendance_status"],
            "Check-in": str(r["check_in_time"]) if r.get("check_in_time") else "",
            "Check-out": str(r["check_out_time"]) if r.get("check_out_time") else "",
            "Remarks": r.get("remarks") or "",
        } for r in filtered]
        st.dataframe(detail_rows, use_container_width=True, hide_index=True)
        detail_csv = io.StringIO()
        detail_writer = csv.DictWriter(detail_csv, fieldnames=list(detail_rows[0].keys()))
        detail_writer.writeheader()
        detail_writer.writerows(detail_rows)
        st.download_button(
            "Export employee attendance details (CSV)",
            data=detail_csv.getvalue().encode("utf-8-sig"),
            file_name="HR_Nexus_Employee_Attendance_Report.csv",
            mime="text/csv",
        )
    else:
        st.info("No attendance records match the selected filters.")

    st.markdown("---")
    st.markdown("#### Department-wise attendance summary")
    department_totals = {}
    for row in filtered:
        department = row.get("department_name") or "Unassigned"
        totals = department_totals.setdefault(
            department,
            {"Attendance records": 0, "Present": 0, "Absent": 0,
             "Half Day": 0, "On Leave": 0},
        )
        totals["Attendance records"] += 1
        totals[row["attendance_status"]] = totals.get(row["attendance_status"], 0) + 1

    if department_totals:
        department_rows = []
        for department, totals in sorted(department_totals.items()):
            records_count = totals["Attendance records"]
            equivalent = totals["Present"] + totals["Half Day"] * 0.5
            department_rows.append({
                "Department": department,
                **totals,
                "Present-equivalent share (%)": round(
                    equivalent / records_count * 100, 1
                ) if records_count else 0,
            })
        st.dataframe(department_rows, use_container_width=True, hide_index=True)
        department_csv = io.StringIO()
        department_writer = csv.DictWriter(
            department_csv, fieldnames=list(department_rows[0].keys())
        )
        department_writer.writeheader()
        department_writer.writerows(department_rows)
        st.download_button(
            "Export department attendance summary (CSV)",
            data=department_csv.getvalue().encode("utf-8-sig"),
            file_name="HR_Nexus_Department_Attendance_Summary.csv",
            mime="text/csv",
        )
    else:
        st.info("No department attendance data matches the selected filters.")

    st.markdown("---")
    st.markdown("#### Monthly attendance trends")
    monthly_totals = {}
    for row in filtered:
        month_key = (row["attendance_date"].year, row["attendance_date"].month)
        totals = monthly_totals.setdefault(
            month_key,
            {"Attendance records": 0, "Present": 0, "Absent": 0,
             "Half Day": 0, "On Leave": 0},
        )
        totals["Attendance records"] += 1
        totals[row["attendance_status"]] = totals.get(row["attendance_status"], 0) + 1

    if monthly_totals:
        monthly_rows = []
        for (year, month), totals in sorted(monthly_totals.items()):
            monthly_rows.append({
                "Period": f"{month_names[month - 1]} {year}",
                "Year": year,
                "Month": month_names[month - 1],
                **totals,
            })
        st.dataframe(monthly_rows, use_container_width=True, hide_index=True)
        trend_csv = io.StringIO()
        trend_writer = csv.DictWriter(trend_csv, fieldnames=list(monthly_rows[0].keys()))
        trend_writer.writeheader()
        trend_writer.writerows(monthly_rows)
        st.download_button(
            "Export monthly attendance trends (CSV)",
            data=trend_csv.getvalue().encode("utf-8-sig"),
            file_name="HR_Nexus_Monthly_Attendance_Trends.csv",
            mime="text/csv",
        )
    else:
        st.info("No monthly attendance trends match the selected filters.")




# ---------------------------------------------------------------------------
# Training & Development Management
# ---------------------------------------------------------------------------

def ensure_training_development_schema():
    """Create training catalogue, enrolment, attendance and feedback tables."""
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS training_programs (
                training_id INT AUTO_INCREMENT PRIMARY KEY,
                training_code VARCHAR(30) NOT NULL UNIQUE,
                training_title VARCHAR(180) NOT NULL,
                training_category VARCHAR(100) NOT NULL,
                skill_tags VARCHAR(500) NULL,
                training_description TEXT NULL,
                learning_objectives TEXT NULL,
                trainer_name VARCHAR(150) NULL,
                delivery_mode ENUM('Classroom','Virtual','Hybrid','Self-paced') NOT NULL DEFAULT 'Classroom',
                training_location VARCHAR(180) NULL,
                start_date DATE NULL,
                end_date DATE NULL,
                duration_hours DECIMAL(7,2) NOT NULL DEFAULT 1,
                capacity INT NOT NULL DEFAULT 30,
                programme_status ENUM('Draft','Published','In Progress','Completed','Cancelled') NOT NULL DEFAULT 'Draft',
                created_by INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_training_program_created_by FOREIGN KEY (created_by) REFERENCES users(user_id),
                CONSTRAINT chk_training_duration CHECK (duration_hours > 0),
                CONSTRAINT chk_training_capacity CHECK (capacity > 0)
            ) ENGINE=InnoDB
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS training_enrolments (
                enrolment_id INT AUTO_INCREMENT PRIMARY KEY,
                training_id INT NOT NULL,
                employee_id INT NOT NULL,
                nomination_type ENUM('Employee Request','Manager Nomination','HR Nomination') NOT NULL DEFAULT 'Employee Request',
                enrolment_status ENUM('Pending Approval','Approved','Rejected','Waitlisted','In Progress','Completed','Withdrawn') NOT NULL DEFAULT 'Pending Approval',
                request_reason TEXT NULL,
                approval_remarks TEXT NULL,
                approved_by INT NULL,
                approved_at DATETIME NULL,
                attendance_status ENUM('Not Marked','Present','Absent','Partial') NOT NULL DEFAULT 'Not Marked',
                completion_status ENUM('Not Started','In Progress','Completed','Not Completed') NOT NULL DEFAULT 'Not Started',
                assessment_score DECIMAL(5,2) NULL,
                certificate_reference VARCHAR(255) NULL,
                certificate_issued_at DATE NULL,
                nominated_by INT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_training_enrolment_program FOREIGN KEY (training_id) REFERENCES training_programs(training_id),
                CONSTRAINT fk_training_enrolment_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
                CONSTRAINT fk_training_enrolment_approved_by FOREIGN KEY (approved_by) REFERENCES users(user_id),
                CONSTRAINT fk_training_enrolment_nominated_by FOREIGN KEY (nominated_by) REFERENCES users(user_id),
                CONSTRAINT uq_training_employee UNIQUE (training_id,employee_id),
                CONSTRAINT chk_training_score CHECK (assessment_score IS NULL OR (assessment_score >= 0 AND assessment_score <= 100))
            ) ENGINE=InnoDB
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS training_feedback (
                feedback_id INT AUTO_INCREMENT PRIMARY KEY,
                enrolment_id INT NOT NULL UNIQUE,
                employee_id INT NOT NULL,
                programme_rating TINYINT NOT NULL,
                trainer_rating TINYINT NOT NULL,
                usefulness_rating TINYINT NOT NULL,
                feedback_comments TEXT NULL,
                suggested_improvements TEXT NULL,
                submitted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_training_feedback_enrolment FOREIGN KEY (enrolment_id) REFERENCES training_enrolments(enrolment_id),
                CONSTRAINT fk_training_feedback_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
                CONSTRAINT chk_training_programme_rating CHECK (programme_rating BETWEEN 1 AND 5),
                CONSTRAINT chk_training_trainer_rating CHECK (trainer_rating BETWEEN 1 AND 5),
                CONSTRAINT chk_training_usefulness_rating CHECK (usefulness_rating BETWEEN 1 AND 5)
            ) ENGINE=InnoDB
        """)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def training_development_page(user):
    """Simple training catalogue, employee requests, attendance and reports."""
    role = user.get("role")
    is_hr = role in ("Administrator", "HR Manager")
    employee_id = user.get("employee_id")

    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · LEARNING & GROWTH</div>'
        '<h1>Training & Development</h1>'
        '<p>Simple training planning, participation and completion tracking.</p></div>',
        unsafe_allow_html=True,
    )

    try:
        ensure_training_development_schema()

        if is_hr:
            tab_programmes, tab_nominations, tab_completion, tab_reports = st.tabs(
                ["Training Programmes", "Employee Nominations", "Attendance & Completion", "Training Reports"]
            )

            # 1. Training programmes
            with tab_programmes:
                st.markdown("#### Create a training programme")
                with st.form("simple_training_create", clear_on_submit=True):
                    c1, c2 = st.columns(2)
                    training_title = c1.text_input("Training name *")
                    trainer_name = c2.text_input("Trainer name")
                    description = st.text_area("Training description")
                    c1, c2 = st.columns(2)
                    training_date = c1.date_input("Training date", value=date.today())
                    delivery_mode = c2.selectbox("Training mode", ["Online", "Offline"])
                    training_location = st.text_input("Location / meeting link")
                    programme_status = st.selectbox("Training status", ["Upcoming", "Completed", "Cancelled"])
                    save_training = st.form_submit_button("Save training programme", use_container_width=True)

                if save_training:
                    if not training_title.strip():
                        st.error("Training name is required.")
                    else:
                        # Keep the existing schema's status values and required fields.
                        code = "TRN-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
                        mapped_status = {
                            "Upcoming": "Published",
                            "Completed": "Completed",
                            "Cancelled": "Cancelled",
                        }[programme_status]
                        conn = get_connection()
                        cur = conn.cursor()
                        try:
                            cur.execute(
                                """INSERT INTO training_programs
                                   (training_code, training_title, training_category, training_description,
                                    trainer_name, delivery_mode, training_location, start_date, end_date,
                                    duration_hours, capacity, programme_status, created_by)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                                (
                                    code, training_title.strip(), "General",
                                    description.strip() or None, trainer_name.strip() or None,
                                    "Virtual" if delivery_mode == "Online" else "Classroom",
                                    training_location.strip() or None, training_date, training_date,
                                    1, 100, mapped_status, user["user_id"],
                                ),
                            )
                            conn.commit()
                            st.success("Training programme saved.")
                            st.rerun()
                        except Exception as error:
                            conn.rollback()
                            st.error(f"Could not save training programme: {error}")
                        finally:
                            cur.close()
                            conn.close()

                programmes = get_rows(
                    """SELECT training_id, training_code, training_title, training_description,
                              trainer_name, delivery_mode, training_location, start_date,
                              programme_status
                       FROM training_programs ORDER BY start_date DESC, training_id DESC"""
                )
                st.markdown("#### Existing training programmes")
                if programmes:
                    status_display = {
                        "Draft": "Upcoming", "Published": "Upcoming", "In Progress": "Upcoming",
                        "Completed": "Completed", "Cancelled": "Cancelled"
                    }
                    st.dataframe(
                        [{
                            "Training": row["training_title"],
                            "Trainer": row["trainer_name"] or "—",
                            "Date": row["start_date"],
                            "Mode": "Online" if row["delivery_mode"] in ("Virtual", "Self-paced") else "Offline",
                            "Status": status_display.get(row["programme_status"], row["programme_status"]),
                        } for row in programmes],
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("No training programmes have been created yet.")

            # 2. Nominations and employee requests
            with tab_nominations:
                st.markdown("#### Nominate an employee")
                programmes = get_rows(
                    """SELECT training_id, training_title, training_code FROM training_programs
                       WHERE programme_status IN ('Published','In Progress')
                       ORDER BY start_date DESC"""
                )
                employees = get_rows(
                    """SELECT employee_id, employee_code, first_name, last_name
                       FROM employees WHERE employment_status='Active'
                       ORDER BY first_name, last_name"""
                )
                if programmes and employees:
                    programme_options = {
                        f"{row['training_title']} ({row['training_code']})": row["training_id"]
                        for row in programmes
                    }
                    employee_options = {
                        f"{row['employee_code']} · {row['first_name']} {row['last_name']}": row["employee_id"]
                        for row in employees
                    }
                    with st.form("simple_training_nomination", clear_on_submit=True):
                        programme_label = st.selectbox("Training programme", list(programme_options))
                        employee_label = st.selectbox("Employee", list(employee_options))
                        nomination_reason = st.text_area("Remarks (optional)")
                        submit_nomination = st.form_submit_button("Nominate employee", use_container_width=True)
                    if submit_nomination:
                        conn = get_connection()
                        cur = conn.cursor()
                        try:
                            cur.execute(
                                """INSERT INTO training_enrolments
                                   (training_id, employee_id, nomination_type, enrolment_status,
                                    request_reason, nominated_by, approved_by, approved_at)
                                   VALUES (%s,%s,'HR Nomination','Approved',%s,%s,%s,NOW())""",
                                (programme_options[programme_label], employee_options[employee_label],
                                 nomination_reason.strip() or None, user["user_id"], user["user_id"]),
                            )
                            conn.commit()
                            st.success("Employee nominated successfully.")
                            st.rerun()
                        except mysql.connector.IntegrityError:
                            conn.rollback()
                            st.error("This employee is already nominated or enrolled in this programme.")
                        except Exception as error:
                            conn.rollback()
                            st.error(f"Could not nominate employee: {error}")
                        finally:
                            cur.close()
                            conn.close()
                else:
                    st.info("Create an upcoming training programme and ensure active employee records exist.")

                st.markdown("#### Employee training requests")
                requests = get_rows(
                    """SELECT te.enrolment_id, te.enrolment_status, te.request_reason,
                              p.training_title, e.employee_code,
                              CONCAT(e.first_name,' ',e.last_name) AS employee
                       FROM training_enrolments te
                       JOIN training_programs p ON p.training_id=te.training_id
                       JOIN employees e ON e.employee_id=te.employee_id
                       WHERE te.nomination_type='Employee Request'
                       ORDER BY te.created_at DESC"""
                )
                if requests:
                    st.dataframe(
                        [{
                            "Employee": r["employee"],
                            "Training": r["training_title"],
                            "Status": r["enrolment_status"],
                            "Reason": r["request_reason"] or "—",
                        } for r in requests],
                        use_container_width=True,
                        hide_index=True,
                    )
                    pending = [r for r in requests if r["enrolment_status"] == "Pending Approval"]
                    if pending:
                        request_map = {
                            f"{r['employee']} · {r['training_title']} · #{r['enrolment_id']}": r
                            for r in pending
                        }
                        selected_label = st.selectbox("Select request to review", list(request_map))
                        selected_request = request_map[selected_label]
                        with st.form(f"simple_training_decision_{selected_request['enrolment_id']}"):
                            decision = st.radio("Decision", ["Approved", "Rejected"], horizontal=True)
                            remarks = st.text_input("Approval remarks (optional)")
                            save_decision = st.form_submit_button("Save decision")
                        if save_decision:
                            conn = get_connection()
                            cur = conn.cursor()
                            try:
                                cur.execute(
                                    """UPDATE training_enrolments
                                       SET enrolment_status=%s, approval_remarks=%s,
                                           approved_by=%s, approved_at=NOW()
                                       WHERE enrolment_id=%s""",
                                    (decision, remarks.strip() or None, user["user_id"],
                                     selected_request["enrolment_id"]),
                                )
                                conn.commit()
                                st.success(f"Request {decision.lower()}.")
                                st.rerun()
                            finally:
                                cur.close()
                                conn.close()
                else:
                    st.info("No employee training requests have been submitted.")

            # 3. Attendance and completion
            with tab_completion:
                st.markdown("#### Update training attendance and completion")
                participants = get_rows(
                    """SELECT te.enrolment_id, te.attendance_status, te.completion_status,
                              te.certificate_reference, p.training_title,
                              e.employee_code, CONCAT(e.first_name,' ',e.last_name) AS employee
                       FROM training_enrolments te
                       JOIN training_programs p ON p.training_id=te.training_id
                       JOIN employees e ON e.employee_id=te.employee_id
                       WHERE te.enrolment_status IN ('Approved','In Progress','Completed')
                       ORDER BY p.start_date DESC, e.first_name"""
                )
                if participants:
                    participant_map = {
                        f"{r['employee']} · {r['training_title']} · #{r['enrolment_id']}": r
                        for r in participants
                    }
                    participant_label = st.selectbox("Employee / programme", list(participant_map))
                    participant = participant_map[participant_label]
                    with st.form(f"simple_training_completion_{participant['enrolment_id']}"):
                        attendance = st.selectbox(
                            "Attendance", ["Not Marked", "Present", "Absent", "Partial"],
                            index=["Not Marked", "Present", "Absent", "Partial"].index(participant["attendance_status"]),
                        )
                        completion = st.selectbox(
                            "Training status", ["Not Started", "In Progress", "Completed", "Not Completed"],
                            index=["Not Started", "In Progress", "Completed", "Not Completed"].index(participant["completion_status"]),
                        )
                        certificate = st.text_input(
                            "Certificate reference (optional)",
                            value=participant["certificate_reference"] or "",
                        )
                        save_completion = st.form_submit_button("Save attendance & completion", use_container_width=True)
                    if save_completion:
                        enrolment_status = "Completed" if completion == "Completed" else (
                            "In Progress" if completion == "In Progress" else "Approved"
                        )
                        conn = get_connection()
                        cur = conn.cursor()
                        try:
                            cur.execute(
                                """UPDATE training_enrolments
                                   SET attendance_status=%s, completion_status=%s,
                                       certificate_reference=%s, enrolment_status=%s
                                   WHERE enrolment_id=%s""",
                                (attendance, completion, certificate.strip() or None,
                                 enrolment_status, participant["enrolment_id"]),
                            )
                            conn.commit()
                            st.success("Training record updated.")
                            st.rerun()
                        finally:
                            cur.close()
                            conn.close()
                else:
                    st.info("No approved training participants are available.")

            # 4. Simple reports
            with tab_reports:
                totals = get_rows(
                    """SELECT COUNT(*) AS total,
                              SUM(CASE WHEN programme_status IN ('Published','In Progress') THEN 1 ELSE 0 END) AS upcoming,
                              SUM(CASE WHEN programme_status='Completed' THEN 1 ELSE 0 END) AS completed
                       FROM training_programs"""
                )
                enrolment_totals = get_rows(
                    """SELECT COUNT(*) AS participants,
                              COUNT(DISTINCT employee_id) AS employees_trained
                       FROM training_enrolments
                       WHERE enrolment_status IN ('Approved','In Progress','Completed')"""
                )
                t = totals[0] if totals else {}
                e = enrolment_totals[0] if enrolment_totals else {}
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Training programmes", int(t.get("total") or 0))
                c2.metric("Upcoming", int(t.get("upcoming") or 0))
                c3.metric("Completed programmes", int(t.get("completed") or 0))
                c4.metric("Employees enrolled", int(e.get("employees_trained") or 0))

                history = get_rows(
                    """SELECT p.training_title AS Training,
                              CONCAT(e.first_name,' ',e.last_name) AS Employee,
                              e.employee_code AS Employee_ID,
                              te.enrolment_status AS Enrolment_Status,
                              te.attendance_status AS Attendance,
                              te.completion_status AS Completion,
                              te.certificate_reference AS Certificate
                       FROM training_enrolments te
                       JOIN training_programs p ON p.training_id=te.training_id
                       JOIN employees e ON e.employee_id=te.employee_id
                       ORDER BY te.updated_at DESC"""
                )
                st.markdown("#### Employee training history")
                if history:
                    st.dataframe(history, use_container_width=True, hide_index=True)
                else:
                    st.info("No employee training history is available yet.")

        else:
            if not employee_id:
                st.error("Your login is not linked to an employee record. Please contact HR.")
                return

            tab_available, tab_requests, tab_history = st.tabs(
                ["Available Training", "My Training Requests", "My Training History"]
            )

            with tab_available:
                st.markdown("#### Upcoming training programmes")
                available = get_rows(
                    """SELECT training_id, training_code, training_title, training_description,
                              trainer_name, delivery_mode, training_location, start_date
                       FROM training_programs
                       WHERE programme_status IN ('Published','In Progress')
                       ORDER BY start_date"""
                )
                if available:
                    for programme in available:
                        with st.container(border=True):
                            st.markdown(f"**{programme['training_title']}**")
                            st.caption(
                                f"{programme['start_date']} · "
                                f"{'Online' if programme['delivery_mode'] in ('Virtual','Self-paced') else 'Offline'}"
                            )
                            st.write(programme["training_description"] or "Training details will be shared by HR.")
                            if programme["trainer_name"]:
                                st.caption(f"Trainer: {programme['trainer_name']}")
                            with st.form(f"simple_training_request_{programme['training_id']}"):
                                reason = st.text_input(
                                    "Why would you like to attend? (optional)",
                                    key=f"simple_training_reason_{programme['training_id']}",
                                )
                                request_training = st.form_submit_button("Request training", use_container_width=True)
                            if request_training:
                                conn = get_connection()
                                cur = conn.cursor()
                                try:
                                    cur.execute(
                                        """INSERT INTO training_enrolments
                                           (training_id, employee_id, nomination_type,
                                            enrolment_status, request_reason)
                                           VALUES (%s,%s,'Employee Request','Pending Approval',%s)""",
                                        (programme["training_id"], employee_id, reason.strip() or None),
                                    )
                                    conn.commit()
                                    st.success("Your training request has been sent to HR.")
                                    st.rerun()
                                except mysql.connector.IntegrityError:
                                    conn.rollback()
                                    st.warning("You already have a request or enrolment for this programme.")
                                except Exception as error:
                                    conn.rollback()
                                    st.error(f"Could not submit request: {error}")
                                finally:
                                    cur.close()
                                    conn.close()
                else:
                    st.info("There are no upcoming training programmes at the moment.")

            with tab_requests:
                my_requests = get_rows(
                    """SELECT p.training_title AS Training, p.start_date AS Date,
                              te.enrolment_status AS Status, te.request_reason AS Remarks,
                              te.approval_remarks AS HR_Remarks
                       FROM training_enrolments te
                       JOIN training_programs p ON p.training_id=te.training_id
                       WHERE te.employee_id=%s
                       ORDER BY te.created_at DESC""",
                    (employee_id,),
                )
                if my_requests:
                    st.dataframe(my_requests, use_container_width=True, hide_index=True)
                else:
                    st.info("You have not requested any training yet.")

            with tab_history:
                my_history = get_rows(
                    """SELECT p.training_title AS Training, p.start_date AS Date,
                              te.attendance_status AS Attendance,
                              te.completion_status AS Completion,
                              te.certificate_reference AS Certificate
                       FROM training_enrolments te
                       JOIN training_programs p ON p.training_id=te.training_id
                       WHERE te.employee_id=%s
                       ORDER BY p.start_date DESC""",
                    (employee_id,),
                )
                if my_history:
                    st.dataframe(my_history, use_container_width=True, hide_index=True)
                else:
                    st.info("You do not have any training history yet.")

    except mysql.connector.Error as error:
        st.error(f"Training & Development database error: {error}")
    except Exception as error:
        st.error(f"Training & Development error: {error}")


# ---------------------------------------------------------------------------
# Recruitment & Exit Management
# ---------------------------------------------------------------------------

ONBOARDING_ITEMS = [
    "Welcome & Company Introduction",
    "Facility & Workplace Walkthrough",
    "HR Policies & Employee Guidelines",
    "Personal Information & Documentation",
    "Financial & Payroll Prerequisites",
    "IT & System Access",
    "Role & Department Orientation",
]

EXIT_ITEMS = [
    "Resignation received and acknowledged",
    "Notice period and last working day confirmed",
    "Knowledge transfer completed",
    "Company assets returned",
    "IT and system access clearance",
    "Department and HR clearance",
    "Final settlement reviewed",
]


def ensure_recruitment_exit_schema():
    """Create additive Recruitment/Exit tables. Existing HR tables are not altered."""
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        statements = [
            """CREATE TABLE IF NOT EXISTS job_vacancies (
                vacancy_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                job_title VARCHAR(150) NOT NULL,
                department_id INT NOT NULL,
                location_id INT NOT NULL,
                employment_type VARCHAR(50) NOT NULL,
                openings INT NOT NULL DEFAULT 1,
                job_description TEXT,
                required_qualifications TEXT,
                vacancy_status ENUM('Open','On Hold','Closed') NOT NULL DEFAULT 'Open',
                created_by INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_rjx_vacancy_department FOREIGN KEY (department_id) REFERENCES departments(department_id),
                CONSTRAINT fk_rjx_vacancy_location FOREIGN KEY (location_id) REFERENCES locations(location_id),
                CONSTRAINT fk_rjx_vacancy_user FOREIGN KEY (created_by) REFERENCES users(user_id)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS recruitment_candidates (
                candidate_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                first_name VARCHAR(100) NOT NULL,
                last_name VARCHAR(100) NOT NULL,
                email VARCHAR(255) NOT NULL,
                phone VARCHAR(30),
                current_location VARCHAR(150),
                resume_reference VARCHAR(500),
                source VARCHAR(100),
                candidate_status ENUM('New','Screening','Shortlisted','Interview','Selected','Rejected','Withdrawn','Hired') NOT NULL DEFAULT 'New',
                employee_id INT NULL,
                created_by INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_rjx_candidate_email (email),
                UNIQUE KEY uq_rjx_candidate_employee (employee_id),
                CONSTRAINT fk_rjx_candidate_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
                CONSTRAINT fk_rjx_candidate_user FOREIGN KEY (created_by) REFERENCES users(user_id)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS job_applications (
                application_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                vacancy_id BIGINT NOT NULL,
                candidate_id BIGINT NOT NULL,
                application_status ENUM('Applied','Screening','Shortlisted','Interview','Selected','Rejected','Withdrawn','Hired') NOT NULL DEFAULT 'Applied',
                interview_date DATE NULL,
                interview_feedback TEXT,
                selection_remarks TEXT,
                applied_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_rjx_application (vacancy_id,candidate_id),
                CONSTRAINT fk_rjx_application_vacancy FOREIGN KEY (vacancy_id) REFERENCES job_vacancies(vacancy_id),
                CONSTRAINT fk_rjx_application_candidate FOREIGN KEY (candidate_id) REFERENCES recruitment_candidates(candidate_id)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS candidate_onboarding (
                onboarding_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                candidate_id BIGINT NOT NULL,
                date_of_joining DATE NULL,
                department_id INT NULL,
                location_id INT NULL,
                job_title VARCHAR(150),
                date_of_birth DATE NULL,
                gender VARCHAR(40),
                address TEXT,
                emergency_contact_name VARCHAR(150),
                emergency_contact_phone VARCHAR(30),
                onboarding_status ENUM('In Progress','Completed','Employee Created') NOT NULL DEFAULT 'In Progress',
                employee_id INT NULL,
                created_by INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_rjx_onboarding_candidate (candidate_id),
                UNIQUE KEY uq_rjx_onboarding_employee (employee_id),
                CONSTRAINT fk_rjx_onboarding_candidate FOREIGN KEY (candidate_id) REFERENCES recruitment_candidates(candidate_id),
                CONSTRAINT fk_rjx_onboarding_department FOREIGN KEY (department_id) REFERENCES departments(department_id),
                CONSTRAINT fk_rjx_onboarding_location FOREIGN KEY (location_id) REFERENCES locations(location_id),
                CONSTRAINT fk_rjx_onboarding_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
                CONSTRAINT fk_rjx_onboarding_user FOREIGN KEY (created_by) REFERENCES users(user_id)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS onboarding_checklist_items (
                checklist_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                onboarding_id BIGINT NOT NULL,
                item_name VARCHAR(180) NOT NULL,
                is_completed BOOLEAN NOT NULL DEFAULT FALSE,
                completed_at DATETIME NULL,
                remarks VARCHAR(1000),
                completed_by INT NULL,
                UNIQUE KEY uq_rjx_onboarding_item (onboarding_id,item_name),
                CONSTRAINT fk_rjx_onboarding_item_parent FOREIGN KEY (onboarding_id) REFERENCES candidate_onboarding(onboarding_id) ON DELETE CASCADE,
                CONSTRAINT fk_rjx_onboarding_item_user FOREIGN KEY (completed_by) REFERENCES users(user_id)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS employee_exits (
                exit_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                employee_id INT NOT NULL,
                resignation_date DATE NOT NULL,
                proposed_last_working_day DATE NOT NULL,
                confirmed_last_working_day DATE NULL,
                exit_reason TEXT,
                notice_status ENUM('Not Started','In Progress','Completed','Waived') NOT NULL DEFAULT 'In Progress',
                exit_status ENUM('In Progress','Clearance Pending','Ready for Separation','Separated','Cancelled') NOT NULL DEFAULT 'In Progress',
                final_settlement_status ENUM('Not Started','In Review','Approved','Paid') NOT NULL DEFAULT 'Not Started',
                created_by INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_rjx_exit_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
                CONSTRAINT fk_rjx_exit_user FOREIGN KEY (created_by) REFERENCES users(user_id)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS employee_exit_checklist_items (
                checklist_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                exit_id BIGINT NOT NULL,
                item_name VARCHAR(180) NOT NULL,
                is_completed BOOLEAN NOT NULL DEFAULT FALSE,
                completed_at DATETIME NULL,
                remarks VARCHAR(1000),
                completed_by INT NULL,
                UNIQUE KEY uq_rjx_exit_item (exit_id,item_name),
                CONSTRAINT fk_rjx_exit_item_parent FOREIGN KEY (exit_id) REFERENCES employee_exits(exit_id) ON DELETE CASCADE,
                CONSTRAINT fk_rjx_exit_item_user FOREIGN KEY (completed_by) REFERENCES users(user_id)
            ) ENGINE=InnoDB""",
        ]
        for statement in statements:
            cursor.execute(statement)

        # Existing tables are not changed by CREATE TABLE IF NOT EXISTS.
        # Align the candidate status enum with the application pipeline values.
        cursor.execute(
            """ALTER TABLE recruitment_candidates
               MODIFY COLUMN candidate_status
               ENUM('New','Applied','Screening','Shortlisted','Interview',
                    'Selected','Rejected','Withdrawn','Hired')
               NOT NULL DEFAULT 'New'"""
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


def _recruitment_options():
    vacancies = get_rows(
        """SELECT v.vacancy_id, v.job_title, v.vacancy_status,
                  d.department_name, l.location_name
           FROM job_vacancies v
           JOIN departments d ON d.department_id=v.department_id
           JOIN locations l ON l.location_id=v.location_id
           ORDER BY v.created_at DESC"""
    )
    candidates = get_rows(
        """SELECT candidate_id, first_name, last_name, email, candidate_status, employee_id
           FROM recruitment_candidates ORDER BY created_at DESC"""
    )
    return vacancies, candidates


def recruitment_exit_page(user):
    if user.get("role") not in ("Administrator", "HR Manager"):
        st.error("You are not authorised to access Recruitment & Exit Management.")
        return

    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · TALENT & PEOPLE OPERATIONS</div>'
        '<h1>Recruitment & Exit Management</h1>'
        '<p>Manage vacancies, candidates, onboarding and employee exits in one workspace.</p></div>',
        unsafe_allow_html=True,
    )
    try:
        ensure_recruitment_exit_schema()
        ensure_applicant_portal_schema()
        tabs = st.tabs([
            "Add Job Vacancy", "Add Candidate", "Application & Selection Status",
            "Pre-Joining & Onboarding", "Employee Exit Management"
        ])

        # 1. Job vacancies
        with tabs[0]:
            st.markdown("#### Create a job vacancy")
            departments = get_rows(
                "SELECT department_id, department_name FROM departments WHERE is_active=TRUE ORDER BY department_name"
            )
            locations = get_rows(
                "SELECT location_id, location_name FROM locations WHERE is_active=TRUE ORDER BY location_name"
            )
            if not departments or not locations:
                st.warning("Configure at least one active department and location before creating a vacancy.")
            else:
                dept_map = {r["department_name"]: r["department_id"] for r in departments}
                loc_map = {r["location_name"]: r["location_id"] for r in locations}
                with st.form("rjx_add_vacancy", clear_on_submit=True):
                    c1, c2 = st.columns(2)
                    job_title = c1.text_input("Job title *")
                    employment_type = c2.selectbox("Employment type", ["Full-time", "Part-time", "Contract", "Internship", "Temporary"])
                    c3, c4 = st.columns(2)
                    department = c3.selectbox("Department *", list(dept_map))
                    location = c4.selectbox("Location *", list(loc_map))
                    openings = st.number_input("Number of openings *", min_value=1, max_value=1000, value=1)
                    description = st.text_area("Job description")
                    qualifications = st.text_area("Required qualifications / skills")
                    status = st.selectbox("Vacancy status", ["Open", "On Hold", "Closed"])
                    save_vacancy = st.form_submit_button("Save Job Vacancy", use_container_width=True)
                if save_vacancy:
                    if not job_title.strip():
                        st.error("Job title is required.")
                    else:
                        conn = get_connection()
                        cur = conn.cursor()
                        try:
                            cur.execute(
                                """INSERT INTO job_vacancies
                                   (job_title,department_id,location_id,employment_type,openings,
                                    job_description,required_qualifications,vacancy_status,created_by)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                                (job_title.strip(), dept_map[department], loc_map[location],
                                 employment_type, int(openings), description.strip() or None,
                                 qualifications.strip() or None, status, user["user_id"]),
                            )
                            conn.commit()
                            st.success("Job vacancy created.")
                            st.rerun()
                        except Exception:
                            conn.rollback()
                            raise
                        finally:
                            cur.close()
                            conn.close()
            vacancy_rows = get_rows(
                """SELECT v.vacancy_id, v.job_title, d.department_name, l.location_name,
                          v.employment_type, v.openings, v.vacancy_status, v.created_at
                   FROM job_vacancies v JOIN departments d ON d.department_id=v.department_id
                   JOIN locations l ON l.location_id=v.location_id ORDER BY v.created_at DESC"""
            )
            st.markdown("#### Existing vacancies")
            if vacancy_rows:
                st.dataframe(vacancy_rows, use_container_width=True, hide_index=True)
            else:
                st.info("No vacancies created yet.")

        # 2. Candidate creation and vacancy association
        with tabs[1]:
            st.markdown("#### Register a candidate")
            vacancies = get_rows(
                """SELECT vacancy_id, job_title FROM job_vacancies
                   WHERE vacancy_status='Open' ORDER BY job_title"""
            )
            if not vacancies:
                st.info("Create an Open job vacancy before registering candidates.")
            else:
                vacancy_map = {f"{r['job_title']} · Vacancy #{r['vacancy_id']}": r["vacancy_id"] for r in vacancies}
                with st.form("rjx_add_candidate", clear_on_submit=True):
                    c1, c2 = st.columns(2)
                    first = c1.text_input("First name *")
                    last = c2.text_input("Last name *")
                    c3, c4 = st.columns(2)
                    email = c3.text_input("Email *")
                    phone = c4.text_input("Phone")
                    current_location = st.text_input("Current location")
                    source = st.selectbox("Candidate source", ["Career site", "Referral", "Job portal", "Agency", "Walk-in", "Other"])
                    resume_upload = st.file_uploader("Upload resume (PDF, DOC or DOCX)", type=["pdf","doc","docx"], key="rjx_internal_resume_upload")
                    vacancy_label = st.selectbox("Apply for vacancy *", list(vacancy_map))
                    add_candidate = st.form_submit_button("Add Candidate & Application", use_container_width=True)
                if add_candidate:
                    valid_resume, resume_data = _valid_applicant_resume(resume_upload)
                    if not first.strip() or not last.strip() or not email.strip():
                        st.error("First name, last name and email are mandatory.")
                    elif "@" not in email or "." not in email.rsplit("@", 1)[-1]:
                        st.error("Enter a valid email address.")
                    elif not valid_resume:
                        st.error(resume_data)
                    else:
                        conn = get_connection()
                        cur = conn.cursor()
                        try:
                            cur.execute(
                                """INSERT INTO recruitment_candidates
                                   (first_name,last_name,email,phone,current_location,resume_reference,
                                    resume_filename,resume_mime_type,resume_file,source,created_by)
                                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                                (first.strip(), last.strip(), email.strip().lower(), phone.strip() or None,
                                 current_location.strip() or None,
                                 resume_upload.name if resume_upload else None,
                                 resume_upload.name if resume_upload else None,
                                 (resume_upload.type or "application/octet-stream") if resume_upload else None,
                                 resume_data, source, user["user_id"]),
                            )
                            candidate_id = cur.lastrowid
                            cur.execute(
                                """INSERT INTO job_applications (vacancy_id,candidate_id)
                                   VALUES (%s,%s)""",
                                (vacancy_map[vacancy_label], candidate_id),
                            )
                            conn.commit()
                            st.success("Candidate and job application saved.")
                            st.rerun()
                        except mysql.connector.IntegrityError as error:
                            conn.rollback()
                            if getattr(error, "errno", None) == 1062:
                                st.error("A candidate with this email already exists. Use the existing candidate record in Application & Selection Status.")
                            else:
                                st.error(f"Could not save candidate: {error}")
                        finally:
                            cur.close()
                            conn.close()

        # 3. Application and selection status
        with tabs[2]:
            st.markdown("#### Application pipeline")
            application_rows = get_rows(
                """SELECT a.application_id, v.job_title,
                          CONCAT(c.first_name,' ',c.last_name) AS candidate,
                          c.email, a.application_status, a.interview_date,
                          a.interview_feedback, a.selection_remarks
                   FROM job_applications a
                   JOIN job_vacancies v ON v.vacancy_id=a.vacancy_id
                   JOIN recruitment_candidates c ON c.candidate_id=a.candidate_id
                   ORDER BY a.updated_at DESC"""
            )
            if not application_rows:
                st.info("No applications are available yet.")
            else:
                app_labels = {
                    f"#{r['application_id']} · {r['candidate']} · {r['job_title']}": r
                    for r in application_rows
                }
                selected_app_label = st.selectbox("Select application", list(app_labels), key="rjx_application_select")
                selected_app = app_labels[selected_app_label]
                with st.form(f"rjx_update_application_{selected_app['application_id']}"):
                    new_status = st.selectbox(
                        "Application status",
                        ["Applied", "Screening", "Shortlisted", "Interview", "Selected", "Rejected", "Withdrawn", "Hired"],
                        index=["Applied", "Screening", "Shortlisted", "Interview", "Selected", "Rejected", "Withdrawn", "Hired"].index(selected_app["application_status"]),
                    )
                    interview_date = st.date_input("Interview date", value=selected_app["interview_date"])
                    feedback = st.text_area("Interview feedback", value=selected_app["interview_feedback"] or "")
                    remarks = st.text_area("Selection remarks", value=selected_app["selection_remarks"] or "")
                    update_application = st.form_submit_button("Update application")
                if update_application:
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        cur.execute(
                            """UPDATE job_applications SET application_status=%s,
                               interview_date=%s, interview_feedback=%s, selection_remarks=%s
                               WHERE application_id=%s""",
                            (new_status, interview_date, feedback.strip() or None,
                             remarks.strip() or None, selected_app["application_id"]),
                        )
                        cur.execute(
                            "UPDATE recruitment_candidates SET candidate_status=%s WHERE candidate_id=(SELECT candidate_id FROM job_applications WHERE application_id=%s)",
                            (new_status, selected_app["application_id"]),
                        )
                        conn.commit()
                        st.success("Application status updated.")
                        st.rerun()
                    except Exception:
                        conn.rollback()
                        raise
                    finally:
                        cur.close()
                        conn.close()
                st.markdown("#### All applications")
                st.dataframe(application_rows, use_container_width=True, hide_index=True)

                st.markdown("#### Email applicant")
                st.caption("Prepare a consistent recruitment email. The button opens your configured desktop/web mail app with the recipient, subject and message filled in.")
                email_templates = {
                    "Interview invitation": (
                        "Interview invitation – {job_title}",
                        "Dear {candidate},\n\nThank you for your interest in the {job_title} position at HR Nexus. We would like to invite you for an interview scheduled on {interview_date}.\n\nPlease reply to confirm your availability. If you have questions, contact us at {contact_no}.\n\nRegards,\nTalent Acquisition Team\nHR Nexus"
                    ),
                    "Congratulations – cleared the round": (
                        "Congratulations – you have cleared the round",
                        "Dear {candidate},\n\nCongratulations! You have successfully cleared the current interview round for the {job_title} position.\n\nYour next interaction is scheduled on {interview_date}. Please contact us on {contact_no} so that we can proceed with the next steps.\n\nWe look forward to speaking with you.\n\nRegards,\nTalent Acquisition Team\nHR Nexus"
                    ),
                    "Application received": (
                        "We have received your application – {job_title}",
                        "Dear {candidate},\n\nThank you for applying for the {job_title} position at HR Nexus. We have received your application and resume. Our recruitment team will review your details and contact you regarding the next steps.\n\nRegards,\nTalent Acquisition Team\nHR Nexus"
                    ),
                    "Not selected": (
                        "Update on your application – {job_title}",
                        "Dear {candidate},\n\nThank you for taking the time to participate in our recruitment process for the {job_title} position. After careful consideration, we will not be progressing your application further at this time.\n\nWe appreciate your interest in HR Nexus and wish you success in your career.\n\nRegards,\nTalent Acquisition Team\nHR Nexus"
                    ),
                    "Selected – next steps": (
                        "Congratulations on your selection – {job_title}",
                        "Dear {candidate},\n\nCongratulations! We are pleased to inform you that you have been selected for the {job_title} position at HR Nexus.\n\nPlease contact us on {contact_no} so that we can discuss the next steps and documentation.\n\nRegards,\nTalent Acquisition Team\nHR Nexus"
                    ),
                }
                selected_template = st.selectbox("Email template", list(email_templates), key=f"rjx_email_template_{selected_app['application_id']}")
                default_subject, default_body = email_templates[selected_template]
                candidate_name = selected_app["candidate"]
                email_subject = default_subject.format(
                    candidate=candidate_name, job_title=selected_app["job_title"],
                    interview_date=selected_app.get("interview_date") or "to be confirmed",
                    contact_no="+91 40 4000 2100",
                )
                email_body = default_body.format(
                    candidate=candidate_name, job_title=selected_app["job_title"],
                    interview_date=selected_app.get("interview_date") or "to be confirmed",
                    contact_no="+91 40 4000 2100",
                )
                with st.form(f"rjx_email_compose_{selected_app['application_id']}"):
                    to_email = st.text_input("To", value=selected_app["email"])
                    subject_value = st.text_input("Subject", value=email_subject)
                    body_value = st.text_area("Email message", value=email_body, height=230)
                    contact_number = st.text_input("Contact number", value="+91 40 4000 2100")
                    prepare_email = st.form_submit_button("Prepare email", use_container_width=True)
                if prepare_email:
                    final_body = body_value.replace("+91 40 4000 2100", contact_number.strip() or "+91 40 4000 2100")
                    mailto_url = (
                        "mailto:" + quote(to_email.strip(), safe="@")
                        + "?subject=" + quote(subject_value)
                        + "&body=" + quote(final_body)
                    )
                    st.success("Email prepared. Review it in your mail app before sending.")
                    st.link_button("Open email in mail app", mailto_url, use_container_width=True)
                    st.caption("This opens your email client; HR Nexus does not send email directly. Configure SMTP integration later if you want in-app sending and delivery tracking.")

        st.markdown("#### Candidate resumes")
        resume_rows = get_rows(
            """SELECT candidate_id, CONCAT(first_name,' ',last_name) AS candidate,
                      email,resume_filename,resume_mime_type,resume_file
               FROM recruitment_candidates
               WHERE resume_file IS NOT NULL ORDER BY updated_at DESC"""
        )
        if resume_rows:
            for resume_row in resume_rows:
                with st.container(border=True):
                    c1, c2 = st.columns([2, 1])
                    c1.write(f"**{resume_row['candidate']}** · {resume_row['email']}")
                    c1.caption(resume_row["resume_filename"] or "Uploaded resume")
                    c2.download_button(
                        "Download resume",
                        data=bytes(resume_row["resume_file"]),
                        file_name=resume_row["resume_filename"] or "candidate_resume",
                        mime=resume_row["resume_mime_type"] or "application/octet-stream",
                        key=f"download_candidate_resume_{resume_row['candidate_id']}",
                        use_container_width=True,
                    )
        else:
            st.caption("No resumes have been uploaded yet.")

        # 4. Pre-joining and onboarding
        with tabs[3]:
            st.markdown("#### Pre-joining & onboarding")
            selected_candidates = get_rows(
                """SELECT c.candidate_id,c.first_name,c.last_name,c.email,c.employee_id,
                          a.application_id,a.application_status
                   FROM recruitment_candidates c
                   JOIN job_applications a ON a.candidate_id=c.candidate_id
                   WHERE a.application_status IN ('Selected','Hired')
                   ORDER BY c.first_name,c.last_name"""
            )
            if not selected_candidates:
                st.info("Candidates must reach Selected or Hired status before onboarding.")
            else:
                candidate_map = {
                    f"{r['first_name']} {r['last_name']} · {r['email']}": r
                    for r in selected_candidates
                }
                candidate_label = st.selectbox("Selected candidate", list(candidate_map), key="rjx_onboarding_candidate")
                candidate = candidate_map[candidate_label]
                conn = get_connection()
                cur = conn.cursor(dictionary=True)
                try:
                    cur.execute(
                        """INSERT INTO candidate_onboarding (candidate_id,created_by)
                           VALUES (%s,%s) ON DUPLICATE KEY UPDATE candidate_id=VALUES(candidate_id)""",
                        (candidate["candidate_id"], user["user_id"]),
                    )
                    conn.commit()
                    cur.execute("SELECT * FROM candidate_onboarding WHERE candidate_id=%s", (candidate["candidate_id"],))
                    onboarding = cur.fetchone()
                    for item in ONBOARDING_ITEMS:
                        cur.execute(
                            """INSERT IGNORE INTO onboarding_checklist_items
                               (onboarding_id,item_name) VALUES (%s,%s)""",
                            (onboarding["onboarding_id"], item),
                        )
                    conn.commit()
                finally:
                    cur.close()
                    conn.close()

                departments = get_rows("SELECT department_id,department_name FROM departments WHERE is_active=TRUE ORDER BY department_name")
                locations = get_rows("SELECT location_id,location_name FROM locations WHERE is_active=TRUE ORDER BY location_name")
                dept_map = {r["department_name"]: r["department_id"] for r in departments}
                loc_map = {r["location_name"]: r["location_id"] for r in locations}
                with st.form(f"rjx_onboarding_details_{onboarding['onboarding_id']}"):
                    st.markdown("**Employee information required for automatic creation**")
                    c1, c2 = st.columns(2)
                    joining = c1.date_input("Date of joining *", value=onboarding["date_of_joining"] or date.today())
                    job_title = c2.text_input("Job title *", value=onboarding["job_title"] or "")
                    c3, c4 = st.columns(2)
                    dept_names = list(dept_map)
                    loc_names = list(loc_map)
                    dept_index = dept_names.index(next((n for n, i in dept_map.items() if i == onboarding["department_id"]), dept_names[0])) if dept_names else 0
                    loc_index = loc_names.index(next((n for n, i in loc_map.items() if i == onboarding["location_id"]), loc_names[0])) if loc_names else 0
                    dept_name = c3.selectbox("Department *", dept_names, index=dept_index) if dept_names else None
                    loc_name = c4.selectbox("Location *", loc_names, index=loc_index) if loc_names else None
                    c5, c6 = st.columns(2)
                    saved_dob = onboarding["date_of_birth"]
                    dob_text = c5.text_input(
                        "Date of birth (YYYY-MM-DD)",
                        value=saved_dob.strftime("%Y-%m-%d") if saved_dob else "",
                        placeholder="e.g. 1995-04-18",
                        key=f"rjx_onboarding_dob_text_{onboarding['onboarding_id']}",
                    )
                    gender_options = ["Prefer not to say", "Female", "Male", "Other"]
                    current_gender = onboarding["gender"] or "Prefer not to say"
                    gender = c6.selectbox("Gender", gender_options, index=gender_options.index(current_gender) if current_gender in gender_options else 0)
                    address = st.text_area("Address", value=onboarding["address"] or "")
                    c7, c8 = st.columns(2)
                    emergency_name = c7.text_input("Emergency contact name", value=onboarding["emergency_contact_name"] or "")
                    emergency_phone = c8.text_input("Emergency contact phone", value=onboarding["emergency_contact_phone"] or "")
                    save_details = st.form_submit_button("Save pre-joining details")
                if save_details:
                    dob = None
                    if dob_text.strip():
                        try:
                            dob = datetime.strptime(dob_text.strip(), "%Y-%m-%d").date()
                            if dob > date.today() or dob < date(1900, 1, 1):
                                raise ValueError
                        except ValueError:
                            st.error("Enter a valid date of birth between 1900-01-01 and today, using YYYY-MM-DD.")
                            st.stop()
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        cur.execute(
                            """UPDATE candidate_onboarding SET date_of_joining=%s,department_id=%s,
                               location_id=%s,job_title=%s,date_of_birth=%s,gender=%s,address=%s,
                               emergency_contact_name=%s,emergency_contact_phone=%s
                               WHERE onboarding_id=%s""",
                            (joining, dept_map[dept_name] if dept_name else None,
                             loc_map[loc_name] if loc_name else None, job_title.strip() or None,
                             dob, gender, address.strip() or None, emergency_name.strip() or None,
                             emergency_phone.strip() or None, onboarding["onboarding_id"]),
                        )
                        conn.commit()
                        st.success("Pre-joining details saved.")
                        st.rerun()
                    except Exception:
                        conn.rollback()
                        raise
                    finally:
                        cur.close()
                        conn.close()

                checklist = get_rows(
                    """SELECT checklist_id,item_name,is_completed,completed_at,remarks
                       FROM onboarding_checklist_items WHERE onboarding_id=%s ORDER BY checklist_id""",
                    (onboarding["onboarding_id"],),
                )
                st.markdown("**Onboarding checklist**")
                completed_count = sum(bool(r["is_completed"]) for r in checklist)
                st.progress(completed_count / len(ONBOARDING_ITEMS))
                st.caption(f"{completed_count} of {len(ONBOARDING_ITEMS)} checklist items completed")
                for item in checklist:
                    with st.container(border=True):
                        with st.form(f"rjx_checklist_{item['checklist_id']}"):
                            done = st.checkbox(item["item_name"], value=bool(item["is_completed"]))
                            note = st.text_input("Remarks", value=item["remarks"] or "")
                            save_item = st.form_submit_button("Save checklist item")
                        if save_item:
                            conn = get_connection()
                            cur = conn.cursor()
                            try:
                                cur.execute(
                                    """UPDATE onboarding_checklist_items SET is_completed=%s,
                                       completed_at=%s,remarks=%s,completed_by=%s WHERE checklist_id=%s""",
                                    (done, datetime.now() if done else None, note.strip() or None,
                                     user["user_id"], item["checklist_id"]),
                                )
                                conn.commit()
                                st.rerun()
                            finally:
                                cur.close()
                                conn.close()

                refreshed_checklist = get_rows(
                    "SELECT is_completed FROM onboarding_checklist_items WHERE onboarding_id=%s",
                    (onboarding["onboarding_id"],),
                )
                all_done = len(refreshed_checklist) == len(ONBOARDING_ITEMS) and all(r["is_completed"] for r in refreshed_checklist)

                # Once every onboarding checklist item is saved as complete,
                # automatically reflect the successful outcome in the
                # application pipeline and candidate record.
                if all_done and candidate.get("candidate_status") != "Hired":
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        cur.execute(
                            "UPDATE job_applications SET application_status='Hired' WHERE candidate_id=%s",
                            (candidate["candidate_id"],),
                        )
                        cur.execute(
                            "UPDATE recruitment_candidates SET candidate_status='Hired' WHERE candidate_id=%s",
                            (candidate["candidate_id"],),
                        )
                        conn.commit()
                        candidate["candidate_status"] = "Hired"
                    except Exception:
                        conn.rollback()
                        raise
                    finally:
                        cur.close()
                        conn.close()

                mandatory_ok = all([
                    candidate["first_name"].strip(), candidate["last_name"].strip(),
                    candidate["email"].strip(), onboarding["date_of_joining"] or (joining if save_details else None),
                    onboarding["department_id"] or (dept_map.get(dept_name) if save_details and dept_name else None),
                    onboarding["location_id"] or (loc_map.get(loc_name) if save_details and loc_name else None),
                    onboarding["job_title"] or (job_title.strip() if save_details else ""),
                ])
                st.markdown("---")
                if candidate["employee_id"] or onboarding["employee_id"]:
                    st.success("Employee record has already been created for this candidate.")
                elif not all_done:
                    st.info("Complete all seven checklist items to enable automatic employee creation.")
                elif not mandatory_ok:
                    st.warning("Complete the mandatory employee fields above before employee creation.")
                else:
                    if True:  # Automatically create once all saved prerequisites are satisfied.
                        # Re-read persisted fields and checklist to avoid relying on stale form state.
                        latest = get_rows("SELECT * FROM candidate_onboarding WHERE onboarding_id=%s", (onboarding["onboarding_id"],))
                        saved = latest[0]
                        latest_items = get_rows("SELECT is_completed FROM onboarding_checklist_items WHERE onboarding_id=%s", (onboarding["onboarding_id"],))
                        required = [candidate["first_name"], candidate["last_name"], candidate["email"], saved["date_of_joining"], saved["department_id"], saved["location_id"], saved["job_title"]]
                        if not all(required) or len(latest_items) != 7 or not all(x["is_completed"] for x in latest_items):
                            st.error("Employee creation blocked: mandatory fields and all seven checklist items must be complete and saved.")
                        else:
                            employee_data = {
                                "first_name": candidate["first_name"], "last_name": candidate["last_name"],
                                "email": candidate["email"], "phone": candidate.get("phone") or "",
                                "date_of_birth": saved["date_of_birth"], "gender": saved["gender"] or "Prefer not to say",
                                "address": saved["address"] or "", "department_id": saved["department_id"],
                                "location_id": saved["location_id"], "job_title": saved["job_title"],
                                "date_of_joining": saved["date_of_joining"],
                                "emergency_contact_name": saved["emergency_contact_name"] or "",
                                "emergency_contact_phone": saved["emergency_contact_phone"] or "",
                            }
                            try:
                                generated_code = create_employee_record(employee_data)
                                employee_row = get_rows("SELECT employee_id FROM employees WHERE email=%s", (candidate["email"],))
                                employee_id = employee_row[0]["employee_id"]
                                conn = get_connection()
                                cur = conn.cursor()
                                try:
                                    cur.execute("UPDATE recruitment_candidates SET employee_id=%s,candidate_status='Hired' WHERE candidate_id=%s", (employee_id, candidate["candidate_id"]))
                                    cur.execute("UPDATE candidate_onboarding SET employee_id=%s,onboarding_status='Employee Created' WHERE onboarding_id=%s", (employee_id, onboarding["onboarding_id"]))
                                    cur.execute("UPDATE job_applications SET application_status='Hired' WHERE candidate_id=%s", (candidate["candidate_id"],))
                                    conn.commit()
                                finally:
                                    cur.close()
                                    conn.close()
                                st.success(f"Onboarding completed. Employee created with code {generated_code}.")
                                st.rerun()
                            except mysql.connector.IntegrityError as error:
                                st.error(f"Employee record could not be created because a unique field conflicts: {error}")
                            except Exception as error:
                                st.error(f"Employee creation failed: {error}")

        # 5. Exit management
        with tabs[4]:
            st.markdown("#### Record employee resignation")
            active_employees = get_rows(
                """SELECT employee_id,employee_code,first_name,last_name,email,employment_status
                   FROM employees WHERE employment_status='Active' ORDER BY first_name,last_name"""
            )
            if not active_employees:
                st.info("No active employees are available.")
            else:
                employee_map = {
                    f"{r['employee_code']} · {r['first_name']} {r['last_name']}": r
                    for r in active_employees
                }
                with st.form("rjx_record_exit", clear_on_submit=True):
                    employee_label = st.selectbox("Employee *", list(employee_map))
                    resignation_date = st.date_input("Resignation received date", value=date.today())
                    proposed_last = st.date_input("Proposed last working day", value=date.today() + timedelta(days=30))
                    reason = st.text_area("Resignation reason")
                    create_exit = st.form_submit_button("Record resignation")
                if create_exit:
                    employee = employee_map[employee_label]
                    if proposed_last < resignation_date:
                        st.error("Proposed last working day cannot be earlier than resignation date.")
                    else:
                        conn = get_connection()
                        cur = conn.cursor()
                        try:
                            cur.execute(
                                """INSERT INTO employee_exits
                                   (employee_id,resignation_date,proposed_last_working_day,exit_reason,created_by)
                                   VALUES (%s,%s,%s,%s,%s)""",
                                (employee["employee_id"], resignation_date, proposed_last,
                                 reason.strip() or None, user["user_id"]),
                            )
                            exit_id = cur.lastrowid
                            for item in EXIT_ITEMS:
                                cur.execute(
                                    "INSERT INTO employee_exit_checklist_items (exit_id,item_name) VALUES (%s,%s)",
                                    (exit_id, item),
                                )
                            conn.commit()
                            st.success("Resignation recorded. Employee remains Active until separation is completed.")
                            st.rerun()
                        except Exception:
                            conn.rollback()
                            raise
                        finally:
                            cur.close()
                            conn.close()

            exit_rows = get_rows(
                """SELECT x.exit_id,x.employee_id,e.employee_code,CONCAT(e.first_name,' ',e.last_name) AS employee,
                          x.resignation_date,x.proposed_last_working_day,x.confirmed_last_working_day,
                          x.notice_status,x.exit_status,x.final_settlement_status
                   FROM employee_exits x JOIN employees e ON e.employee_id=x.employee_id
                   ORDER BY x.created_at DESC"""
            )
            st.markdown("#### Exit cases")
            if not exit_rows:
                st.info("No employee exit cases have been recorded.")
            else:
                exit_map = {f"Exit #{r['exit_id']} · {r['employee']} · {r['employee_code']}": r for r in exit_rows}
                exit_label = st.selectbox("Select exit case", list(exit_map), key="rjx_exit_case")
                exit_case = exit_map[exit_label]

                # Reconcile the exit workflow from persisted checklist state on
                # every page render. This also repairs cases where all items
                # were completed before the automatic status update was applied.
                persisted_exit_items = get_rows(
                    "SELECT is_completed FROM employee_exit_checklist_items WHERE exit_id=%s",
                    (exit_case["exit_id"],),
                )
                persisted_all_done = (
                    len(persisted_exit_items) == len(EXIT_ITEMS)
                    and all(row["is_completed"] for row in persisted_exit_items)
                )
                if persisted_all_done and exit_case["final_settlement_status"] != "Paid":
                    conn = get_connection()
                    cur = conn.cursor()
                    try:
                        cur.execute(
                            """UPDATE employee_exits
                               SET final_settlement_status='Approved',
                                   exit_status='Clearance Pending'
                               WHERE exit_id=%s AND final_settlement_status<>'Paid'""",
                            (exit_case["exit_id"],),
                        )
                        conn.commit()
                    except Exception:
                        conn.rollback()
                        raise
                    finally:
                        cur.close()
                        conn.close()
                    refreshed_exit = get_rows(
                        """SELECT x.exit_id,x.employee_id,e.employee_code,
                                  CONCAT(e.first_name,' ',e.last_name) AS employee,
                                  x.resignation_date,x.proposed_last_working_day,
                                  x.confirmed_last_working_day,x.notice_status,
                                  x.exit_status,x.final_settlement_status
                           FROM employee_exits x
                           JOIN employees e ON e.employee_id=x.employee_id
                           WHERE x.exit_id=%s""",
                        (exit_case["exit_id"],),
                    )
                    if refreshed_exit:
                        exit_case = refreshed_exit[0]

                with st.form(f"rjx_exit_update_{exit_case['exit_id']}"):
                    confirmed_last = st.date_input(
                        "Confirmed last working day",
                        value=exit_case["confirmed_last_working_day"] or exit_case["proposed_last_working_day"],
                    )
                    notice_status = st.selectbox("Notice period status", ["Not Started","In Progress","Completed","Waived"],
                        index=["Not Started","In Progress","Completed","Waived"].index(exit_case["notice_status"]))
                    settlement_status = st.selectbox("Final settlement status", ["Not Started","In Review","Approved","Paid"],
                        index=["Not Started","In Review","Approved","Paid"].index(exit_case["final_settlement_status"]))
                    st.caption(f"Exit status is updated automatically: **{exit_case['exit_status']}**")
                    update_exit = st.form_submit_button("Save exit details")
                if update_exit:
                    if confirmed_last < exit_case["resignation_date"]:
                        st.error("Confirmed last working day cannot be earlier than resignation date.")
                    else:
                        checklist_state = get_rows(
                            "SELECT is_completed FROM employee_exit_checklist_items WHERE exit_id=%s",
                            (exit_case["exit_id"],),
                        )
                        checklist_complete = (
                            len(checklist_state) == len(EXIT_ITEMS)
                            and all(row["is_completed"] for row in checklist_state)
                        )
                        if settlement_status == "Paid" and not checklist_complete:
                            st.error("Complete all exit clearance checklist items before marking the final settlement as Paid.")
                        else:
                            if settlement_status == "Paid":
                                derived_exit_status = "Separated"
                            elif checklist_complete:
                                derived_exit_status = "Clearance Pending"
                                settlement_status = "Approved"
                            else:
                                derived_exit_status = "In Progress"
                            conn = get_connection()
                            cur = conn.cursor()
                            try:
                                cur.execute(
                                    """UPDATE employee_exits SET confirmed_last_working_day=%s,
                                       notice_status=%s,final_settlement_status=%s,exit_status=%s WHERE exit_id=%s""",
                                    (confirmed_last, notice_status, settlement_status,
                                     derived_exit_status, exit_case["exit_id"]),
                                )
                                if derived_exit_status == "Separated":
                                    cur.execute(
                                        "UPDATE employees SET employment_status='Inactive' WHERE employee_id=%s",
                                        (exit_case["employee_id"],),
                                    )
                                conn.commit()
                                st.success(f"Exit details updated. Exit status: {derived_exit_status}.")
                                st.rerun()
                            except Exception:
                                conn.rollback()
                                raise
                            finally:
                                cur.close()
                                conn.close()

                exit_items = get_rows(
                    """SELECT checklist_id,item_name,is_completed,remarks FROM employee_exit_checklist_items
                       WHERE exit_id=%s ORDER BY checklist_id""", (exit_case["exit_id"],)
                )
                st.markdown("**Exit clearance checklist**")
                for item in exit_items:
                    with st.form(f"rjx_exit_item_{item['checklist_id']}"):
                        done = st.checkbox(item["item_name"], value=bool(item["is_completed"]))
                        note = st.text_input("Remarks", value=item["remarks"] or "")
                        save = st.form_submit_button("Save clearance item")
                    if save:
                        conn = get_connection()
                        cur = conn.cursor()
                        try:
                            cur.execute(
                                """UPDATE employee_exit_checklist_items SET is_completed=%s,
                                   completed_at=%s,remarks=%s,completed_by=%s WHERE checklist_id=%s""",
                                (done, datetime.now() if done else None, note.strip() or None,
                                 user["user_id"], item["checklist_id"]),
                            )
                            conn.commit()
                            # Completing every clearance item approves the
                            # final settlement and moves the exit to clearance pending.
                            refreshed = get_rows(
                                "SELECT is_completed FROM employee_exit_checklist_items WHERE exit_id=%s",
                                (exit_case["exit_id"],),
                            )
                            if len(refreshed) == len(EXIT_ITEMS) and all(row["is_completed"] for row in refreshed):
                                conn2 = get_connection()
                                cur2 = conn2.cursor()
                                try:
                                    cur2.execute(
                                        """UPDATE employee_exits
                                           SET final_settlement_status='Approved',
                                               exit_status='Clearance Pending'
                                           WHERE exit_id=%s AND final_settlement_status<>'Paid'""",
                                        (exit_case["exit_id"],),
                                    )
                                    conn2.commit()
                                finally:
                                    cur2.close()
                                    conn2.close()
                            st.rerun()
                        finally:
                            cur.close()
                            conn.close()

                current_items = get_rows(
                    "SELECT is_completed FROM employee_exit_checklist_items WHERE exit_id=%s",
                    (exit_case["exit_id"],),
                )
                all_exit_done = len(current_items) == len(EXIT_ITEMS) and all(x["is_completed"] for x in current_items)
                if exit_case["exit_status"] == "Separated":
                    st.success("Employee has been separated and marked Inactive. Historical records have been retained.")
                elif all_exit_done:
                    st.info("All exit clearances are complete. Final settlement is Approved and exit status is Clearance Pending. Mark the final settlement as Paid to complete separation.")
                else:
                    st.info("Complete all exit clearance checklist items. Exit status remains In Progress until all clearances are complete.")

    except mysql.connector.Error as error:
        st.error(f"Recruitment & Exit Management database error: {error}")


# ---------------------------------------------------------------------------
# PERFORMANCE MANAGEMENT
# ---------------------------------------------------------------------------

PERFORMANCE_COMPETENCIES = [
    "Job Knowledge & Quality", "Productivity & Delivery", "Communication",
    "Collaboration & Teamwork", "Ownership & Initiative", "Problem Solving",
]


def ensure_performance_schema():
    """Create additive tables for review cycles, goals, self-assessments and ratings."""
    conn = get_connection()
    cur = None
    try:
        cur = conn.cursor()
        statements = [
            """CREATE TABLE IF NOT EXISTS performance_review_cycles (
                cycle_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                cycle_name VARCHAR(150) NOT NULL,
                review_period_start DATE NOT NULL,
                review_period_end DATE NOT NULL,
                self_assessment_deadline DATE NULL,
                manager_review_deadline DATE NULL,
                cycle_status ENUM('Draft','Open','Closed') NOT NULL DEFAULT 'Draft',
                instructions TEXT NULL, created_by INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_perf_cycle_user FOREIGN KEY (created_by) REFERENCES users(user_id),
                CHECK (review_period_end >= review_period_start)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS performance_goals (
                goal_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                cycle_id BIGINT NOT NULL, employee_id INT NOT NULL,
                goal_title VARCHAR(180) NOT NULL, goal_description TEXT NULL,
                success_measure VARCHAR(500) NULL, weight DECIMAL(5,2) NOT NULL DEFAULT 0,
                target_date DATE NULL,
                goal_status ENUM('Not Started','In Progress','Completed','Deferred','Cancelled') NOT NULL DEFAULT 'Not Started',
                employee_update TEXT NULL, created_by INT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                CONSTRAINT fk_perf_goal_cycle FOREIGN KEY (cycle_id) REFERENCES performance_review_cycles(cycle_id),
                CONSTRAINT fk_perf_goal_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
                CONSTRAINT fk_perf_goal_user FOREIGN KEY (created_by) REFERENCES users(user_id),
                CHECK (weight >= 0 AND weight <= 100)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS performance_reviews (
                review_id BIGINT AUTO_INCREMENT PRIMARY KEY,
                cycle_id BIGINT NOT NULL, employee_id INT NOT NULL,
                self_summary TEXT NULL, self_strengths TEXT NULL, self_development TEXT NULL,
                self_submitted_at DATETIME NULL, reviewer_id INT NULL,
                reviewer_summary TEXT NULL, reviewer_strengths TEXT NULL,
                reviewer_development TEXT NULL, reviewer_rating DECIMAL(3,2) NULL,
                reviewer_submitted_at DATETIME NULL,
                review_status ENUM('Not Started','Self Assessment Submitted','Under Review','Completed') NOT NULL DEFAULT 'Not Started',
                reviewer_remarks TEXT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_perf_review_cycle_employee (cycle_id,employee_id),
                CONSTRAINT fk_perf_review_cycle FOREIGN KEY (cycle_id) REFERENCES performance_review_cycles(cycle_id),
                CONSTRAINT fk_perf_review_employee FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
                CONSTRAINT fk_perf_review_reviewer FOREIGN KEY (reviewer_id) REFERENCES users(user_id),
                CHECK (reviewer_rating IS NULL OR (reviewer_rating >= 1 AND reviewer_rating <= 5))
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS performance_review_ratings (
                rating_id BIGINT AUTO_INCREMENT PRIMARY KEY, review_id BIGINT NOT NULL,
                competency_name VARCHAR(120) NOT NULL, rating DECIMAL(3,2) NOT NULL,
                comments TEXT NULL, UNIQUE KEY uq_perf_review_competency (review_id,competency_name),
                CONSTRAINT fk_perf_rating_review FOREIGN KEY (review_id) REFERENCES performance_reviews(review_id) ON DELETE CASCADE,
                CHECK (rating >= 1 AND rating <= 5)
            ) ENGINE=InnoDB""",
        ]
        for sql in statements:
            cur.execute(sql)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        if cur is not None:
            cur.close()
        conn.close()


def performance_management_page(user):
    """Performance appraisal workflows for HR roles and employee self-service.

    Manager accounts use the employee self-service workflow until direct-report
    relationships are configured; they do not gain organisation-wide HR access.
    """
    is_hr = user.get("role") in ("Administrator", "HR Manager")
    st.markdown(
        '<div class="hero"><div class="hero-kicker">HR NEXUS · PEOPLE DEVELOPMENT</div>'
        '<h1>Performance Management</h1><p>Set goals, complete appraisals and track employee development.</p></div>',
        unsafe_allow_html=True,
    )
    try:
        ensure_performance_schema()
        employees = get_rows(
            """SELECT employee_id,employee_code,first_name,last_name FROM employees
               WHERE employment_status='Active' ORDER BY first_name,last_name"""
        )
        cycles = get_rows(
            """SELECT * FROM performance_review_cycles
               ORDER BY review_period_start DESC,cycle_id DESC"""
        )
        emp_labels = {f"{e['employee_code']} · {e['first_name']} {e['last_name']}":e["employee_id"] for e in employees}
        cycle_labels = {f"{c['cycle_name']} · {c['cycle_status']} · #{c['cycle_id']}":c["cycle_id"] for c in cycles}
        cycle_by_id = {c["cycle_id"]:c for c in cycles}

        if is_hr:
            t_cycle,t_goals,t_self,t_review,t_history = st.tabs(
                ["Review Cycles","Goals & KPIs","Self Assessment","Manager / HR Review","Performance History"]
            )
            with t_cycle:
                st.markdown("#### Create appraisal cycle")
                with st.form("perf_cycle_create",clear_on_submit=True):
                    name=st.text_input("Cycle name *",placeholder="FY 2026 Annual Performance Review")
                    a,b=st.columns(2)
                    start=a.date_input("Review period start",value=date(date.today().year,1,1))
                    end=b.date_input("Review period end",value=date.today())
                    a,b=st.columns(2)
                    self_due=a.date_input("Self-assessment deadline",value=date.today())
                    review_due=b.date_input("Reviewer deadline",value=date.today()+timedelta(days=14))
                    status=st.selectbox("Cycle status",["Draft","Open","Closed"])
                    instructions=st.text_area("Instructions")
                    save_cycle=st.form_submit_button("Create cycle")
                if save_cycle:
                    if not name.strip(): st.error("Cycle name is required.")
                    elif end<start: st.error("Review period end cannot precede start.")
                    elif review_due<self_due: st.error("Reviewer deadline cannot precede self-assessment deadline.")
                    else:
                        conn=get_connection(); cur=conn.cursor()
                        try:
                            cur.execute("""INSERT INTO performance_review_cycles
                                (cycle_name,review_period_start,review_period_end,self_assessment_deadline,
                                 manager_review_deadline,cycle_status,instructions,created_by)
                                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                                (name.strip(),start,end,self_due,review_due,status,instructions.strip() or None,user["user_id"]))
                            conn.commit(); st.success("Appraisal cycle created."); st.rerun()
                        except Exception: conn.rollback(); raise
                        finally: cur.close(); conn.close()
                st.markdown("#### Existing cycles")
                if cycles:
                    st.dataframe([{"Cycle":c["cycle_name"],"Period":f"{c['review_period_start']} – {c['review_period_end']}",
                                   "Self deadline":c["self_assessment_deadline"],"Reviewer deadline":c["manager_review_deadline"],
                                   "Status":c["cycle_status"]} for c in cycles],use_container_width=True,hide_index=True)
                    label=st.selectbox("Select cycle to update",list(cycle_labels),key="perf_cycle_update_select")
                    c=cycle_by_id[cycle_labels[label]]
                    new_status=st.selectbox("New cycle status",["Draft","Open","Closed"],
                        index=["Draft","Open","Closed"].index(c["cycle_status"]),key="perf_cycle_update_status")
                    if st.button("Update cycle",key="perf_cycle_update_btn"):
                        conn=get_connection(); cur=conn.cursor()
                        try:
                            cur.execute("UPDATE performance_review_cycles SET cycle_status=%s WHERE cycle_id=%s",(new_status,c["cycle_id"]))
                            conn.commit(); st.success("Cycle updated."); st.rerun()
                        finally: cur.close(); conn.close()
                else: st.info("No appraisal cycles created yet.")

            with t_goals:
                st.markdown("#### Assign employee goals and KPIs")
                available=[c for c in cycles if c["cycle_status"]!="Closed"]
                if not available or not employees:
                    st.info("Create a draft/open cycle and ensure active employees exist before assigning goals.")
                else:
                    labels={f"{c['cycle_name']} · #{c['cycle_id']}":c["cycle_id"] for c in available}
                    with st.form("perf_goal_assign",clear_on_submit=True):
                        cl=st.selectbox("Cycle",list(labels))
                        el=st.selectbox("Employee",list(emp_labels))
                        title=st.text_input("Goal / KPI title *")
                        desc=st.text_area("Goal description")
                        measure=st.text_input("Success measure / target")
                        a,b=st.columns(2)
                        weight=a.number_input("Goal weight (%)",0.0,100.0,0.0,5.0)
                        target=b.date_input("Target date",value=date.today()+timedelta(days=60))
                        add=st.form_submit_button("Assign goal")
                    if add:
                        if not title.strip(): st.error("Goal title is required.")
                        else:
                            conn=get_connection(); cur=conn.cursor()
                            try:
                                cur.execute("""INSERT INTO performance_goals
                                    (cycle_id,employee_id,goal_title,goal_description,success_measure,weight,target_date,created_by)
                                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                                    (labels[cl],emp_labels[el],title.strip(),desc.strip() or None,measure.strip() or None,
                                     Decimal(str(weight)),target,user["user_id"]))
                                conn.commit(); st.success("Goal assigned."); st.rerun()
                            except Exception: conn.rollback(); raise
                            finally: cur.close(); conn.close()
                goals=get_rows("""SELECT c.cycle_name,e.employee_code,CONCAT(e.first_name,' ',e.last_name) employee,
                    g.goal_title,g.success_measure,g.weight,g.target_date,g.goal_status,g.employee_update
                    FROM performance_goals g JOIN performance_review_cycles c ON c.cycle_id=g.cycle_id
                    JOIN employees e ON e.employee_id=g.employee_id ORDER BY c.review_period_start DESC,e.first_name""")
                if goals:
                    st.dataframe([{"Cycle":g["cycle_name"],"Employee":g["employee_code"]+" · "+g["employee"],
                        "Goal":g["goal_title"],"Measure":g["success_measure"] or "","Weight %":float(g["weight"]),
                        "Target":g["target_date"],"Status":g["goal_status"],"Employee update":g["employee_update"] or ""}
                        for g in goals],use_container_width=True,hide_index=True)
                else: st.info("No goals assigned.")

            with t_self:
                st.markdown("#### Employee self-assessment")
                open_cycles=[c for c in cycles if c["cycle_status"]=="Open"]
                if not open_cycles or not employees: st.info("Open a review cycle and ensure active employees exist.")
                else:
                    labels={f"{c['cycle_name']} · #{c['cycle_id']}":c for c in open_cycles}
                    cl=st.selectbox("Cycle",list(labels),key="perf_hr_self_cycle")
                    el=st.selectbox("Employee",list(emp_labels),key="perf_hr_self_emp")
                    _performance_self_form(labels[cl],emp_labels[el])

            with t_review:
                st.markdown("#### Manager / HR appraisal")
                rows=get_rows("""SELECT r.review_id,r.cycle_id,r.employee_id,r.review_status,r.self_summary,
                    c.cycle_name,e.employee_code,CONCAT(e.first_name,' ',e.last_name) employee
                    FROM performance_reviews r JOIN performance_review_cycles c ON c.cycle_id=r.cycle_id
                    JOIN employees e ON e.employee_id=r.employee_id
                    WHERE r.self_submitted_at IS NOT NULL ORDER BY c.review_period_start DESC,e.first_name""")
                if not rows: st.info("Submitted employee self-assessments will appear here.")
                else:
                    options={f"{r['cycle_name']} · {r['employee_code']} · {r['employee']} · {r['review_status']}":r for r in rows}
                    chosen=st.selectbox("Employee review",list(options),key="perf_review_pick")
                    r=options[chosen]
                    full=get_rows("SELECT * FROM performance_reviews WHERE review_id=%s",(r["review_id"],))[0]
                    goals=get_rows("""SELECT goal_title,success_measure,weight,target_date,goal_status,employee_update
                        FROM performance_goals WHERE cycle_id=%s AND employee_id=%s ORDER BY goal_id""",(r["cycle_id"],r["employee_id"]))
                    if goals:
                        st.markdown("**Goal outcomes**")
                        st.dataframe([{"Goal":g["goal_title"],"Measure":g["success_measure"] or "",
                            "Weight %":float(g["weight"]),"Target":g["target_date"],"Progress":g["goal_status"],
                            "Employee update":g["employee_update"] or ""} for g in goals],use_container_width=True,hide_index=True)
                    st.markdown("**Employee self-assessment**")
                    st.write(full["self_summary"] or "—")
                    st.caption("Strengths: "+(full["self_strengths"] or "—"))
                    st.caption("Development: "+(full["self_development"] or "—"))
                    with st.form(f"perf_review_form_{r['review_id']}"):
                        summary=st.text_area("Overall reviewer feedback",value=full["reviewer_summary"] or "")
                        strengths=st.text_area("Recognised strengths",value=full["reviewer_strengths"] or "")
                        development=st.text_area("Development areas / action plan",value=full["reviewer_development"] or "")
                        rating=st.slider("Overall performance rating (1–5)",1.0,5.0,float(full["reviewer_rating"] or 3.0),0.5)
                        st.markdown("**Competency ratings**")
                        ratings={comp:st.slider(comp,1.0,5.0,3.0,0.5,key=f"perf_{r['review_id']}_{comp}") for comp in PERFORMANCE_COMPETENCIES}
                        remarks=st.text_area("Reviewer remarks")
                        complete=st.form_submit_button("Complete performance review")
                    if complete:
                        if not summary.strip(): st.error("Overall reviewer feedback is required.")
                        else:
                            conn=get_connection(); cur=conn.cursor()
                            try:
                                cur.execute("""UPDATE performance_reviews SET reviewer_id=%s,reviewer_summary=%s,
                                    reviewer_strengths=%s,reviewer_development=%s,reviewer_rating=%s,
                                    reviewer_submitted_at=%s,review_status='Completed',reviewer_remarks=%s
                                    WHERE review_id=%s""",
                                    (user["user_id"],summary.strip(),strengths.strip() or None,development.strip() or None,
                                     Decimal(str(rating)),datetime.now(),remarks.strip() or None,r["review_id"]))
                                for comp,value in ratings.items():
                                    cur.execute("""INSERT INTO performance_review_ratings(review_id,competency_name,rating)
                                        VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE rating=VALUES(rating)""",
                                        (r["review_id"],comp,Decimal(str(value))))
                                conn.commit(); st.success("Performance appraisal completed."); st.rerun()
                            except Exception: conn.rollback(); raise
                            finally: cur.close(); conn.close()

            with t_history:
                st.markdown("#### Organisation performance history")
                history=get_rows("""SELECT c.cycle_name,e.employee_code,CONCAT(e.first_name,' ',e.last_name) employee,
                    r.review_status,r.reviewer_rating,r.reviewer_summary,r.reviewer_submitted_at
                    FROM performance_reviews r JOIN performance_review_cycles c ON c.cycle_id=r.cycle_id
                    JOIN employees e ON e.employee_id=r.employee_id ORDER BY r.updated_at DESC""")
                if history:
                    st.dataframe([{"Cycle":r["cycle_name"],"Employee":r["employee_code"]+" · "+r["employee"],
                        "Status":r["review_status"],"Rating":float(r["reviewer_rating"]) if r["reviewer_rating"] is not None else None,
                        "Feedback":r["reviewer_summary"] or "","Completed":r["reviewer_submitted_at"]}
                        for r in history],use_container_width=True,hide_index=True)
                    ratings=[float(r["reviewer_rating"]) for r in history if r["reviewer_rating"] is not None]
                    a,b,c=st.columns(3); a.metric("Reviews",len(history))
                    b.metric("Completed",sum(r["review_status"]=="Completed" for r in history))
                    c.metric("Average rating",f"{sum(ratings)/len(ratings):.2f}/5" if ratings else "—")
                else: st.info("No performance reviews yet.")
        else:
            employee_id=user.get("employee_id")
            if not employee_id:
                st.warning("Your login is not linked to an employee record. Contact HR."); return
            t_goals,t_self,t_history=st.tabs(["My Goals","My Self Assessment","My Performance History"])
            with t_goals:
                rows=get_rows("""SELECT g.goal_id,c.cycle_name,c.cycle_status,g.goal_title,g.goal_description,
                    g.success_measure,g.weight,g.target_date,g.goal_status,g.employee_update
                    FROM performance_goals g JOIN performance_review_cycles c ON c.cycle_id=g.cycle_id
                    WHERE g.employee_id=%s ORDER BY c.review_period_start DESC,g.goal_id""",(employee_id,))
                if not rows: st.info("HR has not assigned any goals to you yet.")
                for g in rows:
                    with st.container(border=True):
                        st.markdown(f"**{g['goal_title']}** · {g['cycle_name']}")
                        st.caption(f"Measure: {g['success_measure'] or '—'} · Weight: {float(g['weight']):.1f}% · Target: {g['target_date']}")
                        st.write(g["goal_description"] or "")
                        if g["cycle_status"]=="Closed":
                            st.caption("This review cycle is closed; goal updates are read-only.")
                        else:
                            with st.form(f"perf_goal_progress_{g['goal_id']}"):
                                choices=["Not Started","In Progress","Completed","Deferred"]
                                ix=choices.index(g["goal_status"]) if g["goal_status"] in choices else 0
                                status=st.selectbox("Progress",choices,index=ix)
                                update=st.text_area("Progress update",value=g["employee_update"] or "")
                                save=st.form_submit_button("Save goal update")
                            if save:
                                conn=get_connection(); cur=conn.cursor()
                                try:
                                    cur.execute("UPDATE performance_goals SET goal_status=%s,employee_update=%s WHERE goal_id=%s AND employee_id=%s",
                                        (status,update.strip() or None,g["goal_id"],employee_id))
                                    conn.commit(); st.success("Goal progress saved."); st.rerun()
                                finally: cur.close(); conn.close()
            with t_self:
                open_cycles=[c for c in cycles if c["cycle_status"]=="Open"]
                if not open_cycles: st.info("There are no open review cycles.")
                else:
                    labels={f"{c['cycle_name']} · #{c['cycle_id']}":c for c in open_cycles}
                    cl=st.selectbox("Review cycle",list(labels),key="perf_employee_self_cycle")
                    _performance_self_form(labels[cl],employee_id)
            with t_history:
                history=get_rows("""SELECT c.cycle_name,r.review_status,r.self_summary,r.self_strengths,
                    r.self_development,r.reviewer_summary,r.reviewer_strengths,r.reviewer_development,
                    r.reviewer_rating,r.reviewer_remarks,r.reviewer_submitted_at
                    FROM performance_reviews r JOIN performance_review_cycles c ON c.cycle_id=r.cycle_id
                    WHERE r.employee_id=%s ORDER BY c.review_period_start DESC""",(employee_id,))
                if not history: st.info("No performance history available.")
                else:
                    st.dataframe([{"Cycle":r["cycle_name"],"Status":r["review_status"],
                        "Final rating":float(r["reviewer_rating"]) if r["reviewer_rating"] is not None else None,
                        "Completed":r["reviewer_submitted_at"]} for r in history],use_container_width=True,hide_index=True)
                    for r in history:
                        with st.expander(f"{r['cycle_name']} · {r['review_status']}"):
                            st.markdown("**Your self-assessment**"); st.write(r["self_summary"] or "—")
                            st.markdown("**Reviewer feedback**"); st.write(r["reviewer_summary"] or "Pending")
                            st.markdown("**Strengths**"); st.write(r["reviewer_strengths"] or "—")
                            st.markdown("**Development plan**"); st.write(r["reviewer_development"] or "—")
                            st.markdown("**Reviewer remarks**"); st.write(r["reviewer_remarks"] or "—")
    except mysql.connector.Error as error:
        st.error(f"Performance Management database error: {error}")


def _performance_self_form(cycle, employee_id):
    """Capture employee reflection for an open appraisal cycle."""
    if cycle["self_assessment_deadline"] and date.today()>cycle["self_assessment_deadline"]:
        st.warning("The self-assessment deadline has passed. Contact HR for an extension."); return
    existing=get_rows("SELECT * FROM performance_reviews WHERE cycle_id=%s AND employee_id=%s",
                      (cycle["cycle_id"],employee_id))
    r=existing[0] if existing else {}
    with st.form(f"perf_self_form_{cycle['cycle_id']}_{employee_id}"):
        st.caption(cycle.get("instructions") or "Reflect on your outcomes, strengths and development priorities.")
        summary=st.text_area("Performance summary *",value=r.get("self_summary") or "")
        strengths=st.text_area("Key achievements and strengths",value=r.get("self_strengths") or "")
        development=st.text_area("Development areas and support needed",value=r.get("self_development") or "")
        submit=st.form_submit_button("Submit self-assessment")
    if submit:
        if not summary.strip(): st.error("Performance summary is required.")
        else:
            conn=get_connection(); cur=conn.cursor()
            try:
                cur.execute("""INSERT INTO performance_reviews
                    (cycle_id,employee_id,self_summary,self_strengths,self_development,self_submitted_at,review_status)
                    VALUES(%s,%s,%s,%s,%s,%s,'Self Assessment Submitted')
                    ON DUPLICATE KEY UPDATE self_summary=VALUES(self_summary),
                    self_strengths=VALUES(self_strengths),self_development=VALUES(self_development),
                    self_submitted_at=VALUES(self_submitted_at),
                    review_status=IF(review_status='Completed','Completed','Self Assessment Submitted')""",
                    (cycle["cycle_id"],employee_id,summary.strip(),strengths.strip() or None,
                     development.strip() or None,datetime.now()))
                conn.commit(); st.success("Self-assessment submitted."); st.rerun()
            except Exception: conn.rollback(); raise
            finally: cur.close(); conn.close()


def reports_page(user):
    """Tabbed reporting workspace; existing payroll report is retained."""
    payroll_tab, leave_tab, attendance_tab = st.tabs(
        ["Payroll Reports", "Leave Reports & Analytics", "Attendance Reports & Analytics"]
    )
    with payroll_tab:
        payroll_reports_page(user)
    with leave_tab:
        leave_reports_page(user)
    with attendance_tab:
        attendance_reports_page(user)


def module_page(page):
    titles = {
        "Employees":("Employee Management","Manage employee records, profiles, departments and employment details."),
        "Attendance":("Attendance Management","Review daily attendance, working hours, late arrivals and absences."),
        "Leave":("Leave Management","Review leave balances, requests, approval workflows and leave policies."),
        "Payroll":("Payroll Management","Manage salary structures, payroll runs, deductions and payslips."),
        "Reports":("Reports & Analytics","Explore workforce, attendance, leave and payroll reporting."),
        "My Profile":("My Profile","Review your personal and employment information."),
        "My Attendance":("My Attendance","Review your attendance history and working hours."),
        "My Leave":("My Leave","Submit leave requests and track approval status."),
        "My Payslips":("My Payslips","Access your monthly payslips and salary history."),
        "Documents":("My Documents","Access employment documents shared with you."),
    }
    title, desc = titles[page]
    st.markdown(f'<div class="hero"><div class="hero-kicker">HR NEXUS · WORKSPACE</div><h1>{title}</h1><p>{desc}</p></div>', unsafe_allow_html=True)
    st.info("This screen is part of the UI showcase. The next development phase will connect this module to MySQL and implement its workflows.")
    st.markdown("#### Planned capabilities")
    st.write(desc)
    st.caption("All figures and sample records in this prototype are illustrative.")



def synchronize_all_employee_codes():
    """Synchronize every stored employee code with current configured prefixes.

    The trailing numeric employee number is preserved exactly. employee_id remains
    the permanent relational key. A two-phase update avoids transient unique-key
    conflicts when two employees' prefixes are changed in the same transaction.
    """
    connection = get_connection()
    cursor = None
    try:
        connection.start_transaction()
        cursor = connection.cursor()
        cursor.execute(
            """SELECT e.employee_id, e.employee_code, d.department_code, l.location_code
               FROM employees e
               JOIN departments d ON d.department_id=e.department_id
               JOIN locations l ON l.location_id=e.location_id
               ORDER BY e.employee_id FOR UPDATE"""
        )
        rows = cursor.fetchall()
        updates = []
        for employee_id, current_code, department_code, location_code in rows:
            if not department_code or not location_code:
                continue
            match = re.search(r"-(\d+)$", str(current_code or ""))
            if not match:
                raise ValueError(
                    f"Employee ID {employee_id} has no numeric employee-number suffix. "
                    "No employee codes were changed."
                )
            new_code = f"{department_code.strip().upper()}-{location_code.strip().upper()}-{match.group(1)}"
            if new_code != current_code:
                updates.append((employee_id, current_code, new_code))

        target_codes = [item[2] for item in updates]
        if len(target_codes) != len(set(target_codes)):
            raise ValueError("The configured prefixes would create duplicate employee codes. No codes were changed.")
        if target_codes:
            placeholders = ",".join(["%s"] * len(target_codes))
            cursor.execute(
                f"SELECT employee_code FROM employees WHERE employee_code IN ({placeholders})",
                tuple(target_codes),
            )
            existing = {row[0] for row in cursor.fetchall()}
            old_codes_being_replaced = {item[1] for item in updates}
            conflicts = existing - old_codes_being_replaced
            if conflicts:
                raise ValueError(
                    "The configured prefixes would conflict with existing employee codes: "
                    + ", ".join(sorted(conflicts)) + ". No codes were changed."
                )
            # Employee numbers come from one organisation-wide sequence, so each
            # numeric suffix is unique. Updating the final codes directly avoids
            # oversized temporary placeholders that may exceed employee_code's
            # VARCHAR length. The transaction and duplicate checks above keep
            # the update atomic and safe.
            for employee_id, _old_code, new_code in updates:
                cursor.execute(
                    "UPDATE employees SET employee_code=%s WHERE employee_id=%s",
                    (new_code, employee_id),
                )
        connection.commit()
        return len(updates)
    except Exception:
        connection.rollback()
        raise
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()

def main():
    # Ensure the additional role exists while preserving all existing role records.
    try:
        ensure_manager_role()
    except Exception as role_error:
        st.error(f"Manager role initialisation failed: {role_error}")
        st.stop()
    styles()
    if not st.session_state.authenticated:
        login_screen()
        return
    user = st.session_state.user
    if not user:
        st.session_state.authenticated = False
        st.rerun()
        return
    if user.get("must_change_password", False):
        forced_password_change_page(user)
        return
    try:
        synchronize_all_employee_codes()
        # Refresh the signed-in user's displayed employee code as well.
        if user.get("employee_id"):
            refreshed = get_rows(
                "SELECT employee_code FROM employees WHERE employee_id=%s",
                (user["employee_id"],),
            )
            if refreshed:
                user["employee_code"] = refreshed[0]["employee_code"]
                st.session_state.user = user
    except Exception as sync_error:
        st.error(f"Employee-code synchronization was not completed: {sync_error}")
        st.stop()
    if user.get("role") == "Applicant":
        applicant_portal_page(user)
        return
    page = sidebar(user)
    if page == "Dashboard":
        if user["role"] == "Administrator":
            admin_dashboard(user)
        else:
            hero(user["name"], user["role"])
            st.caption("ILLUSTRATIVE DEMO DATA · Not connected to MySQL")
            c1,c2,c3 = st.columns(3)
            with c1: card("EMPLOYEE ID",user.get("employee_code", ""),"Your employee reference","♙")
            with c2: card("LEAVE BALANCE","18 days","Available balance · sample","✈")
            with c3: card("ATTENDANCE","Present","Today's sample status","▣")
            st.subheader("My HR services")
            st.write("Use the navigation menu to view your profile, attendance, leave, payslips and documents.")
    elif page == "Departments & Locations":
        configuration_page()
    elif page == "Employees":
        employee_management_page()
    elif page == "Attendance":
        attendance_management_page(user)
    elif page == "My Attendance":
        employee_attendance_page(user)
    elif page == "Leave":
        leave_management_page(user)
    elif page == "Payroll":
        payroll_management_page(user)
    elif page == "My Leave":
        employee_leave_page(user)
    elif page == "Change Password":
        change_password_page(user)
    elif page == "My Payslips":
        employee_payslips_page(user)
    elif page == "Reports":
        reports_page(user)
    elif page == "Recruitment & Exit Management":
        recruitment_exit_page(user)
    elif page == "Performance Management":
        performance_management_page(user)
    elif page == "Training & Development":
        training_development_page(user)
    elif page == "Manager Access":
        manager_access_page(user)
    else:
        module_page(page)


if __name__ == "__main__":
    main()
