
import sqlite3
import hashlib
import os
import hmac
import json
import uuid
from pathlib import Path


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DATABASE_NAME = Path(__file__).resolve().parent / "farmvista.db"


def get_connection():
    conn = sqlite3.connect(str(DATABASE_NAME))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==========================================
# PASSWORD SECURITY
# ==========================================

def hash_password(password):
    salt = os.urandom(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100000
    )

    return f"{salt.hex()}:{hashed.hex()}"


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables():
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS farmers (
                farmer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS farm_details (
                farm_id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id INTEGER NOT NULL,
                land_area REAL,
                soil_type TEXT,
                location TEXT,
                FOREIGN KEY (farmer_id)
                    REFERENCES farmers(farmer_id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS recommendation_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id INTEGER NOT NULL,
                soil_type TEXT,
                season TEXT,
                rainfall TEXT,
                water_availability TEXT,
                recommended_crops TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (farmer_id)
                    REFERENCES farmers(farmer_id)
                    ON DELETE CASCADE
            )
        """)

        conn.commit()

    finally:
        conn.close()


# ==========================================
# FARMER REGISTRATION
# ==========================================

def register_farmer(name, password):

    name = name.strip()

    if not name or not password:
        return None, "Enter farmer name and password."

    conn = get_connection()

    try:
        cursor = conn.cursor()

        columns = {
            row["name"]: row
            for row in cursor.execute(
                "PRAGMA table_info(farmers)"
            ).fetchall()
        }

        existing = cursor.execute(
            """
            SELECT farmer_id
            FROM farmers
            WHERE name = ? COLLATE NOCASE
            """,
            (name,)
        ).fetchone()

        if existing:
            return None, "Farmer name already exists. Please log in."

        password_hash = hash_password(password)

        # Support an older database containing a required email column
        if "email" in columns:

            internal_email = (
                f"{uuid.uuid4().hex}@farmvista.local"
            )

            cursor.execute(
                """
                INSERT INTO farmers
                (name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (name, internal_email, password_hash)
            )

        else:

            cursor.execute(
                """
                INSERT INTO farmers
                (name, password_hash)
                VALUES (?, ?)
                """,
                (name, password_hash)
            )

        farmer_id = cursor.lastrowid
        conn.commit()

        return farmer_id, "Registration successful!"

    except sqlite3.Error as error:
        conn.rollback()
        return None, f"Registration error: {error}"

    finally:
        conn.close()


# ==========================================
# FARMER LOGIN
# ==========================================

def login_farmer(name, password):

    name = name.strip()

    if not name or not password:
        return None

    conn = get_connection()

    try:
        farmer = conn.execute(
            """
            SELECT farmer_id, password_hash
            FROM farmers
            WHERE name = ? COLLATE NOCASE
            """,
            (name,)
        ).fetchone()

    finally:
        conn.close()

    if farmer is None:
        return None

    try:
        salt, stored_hash = farmer["password_hash"].split(":", 1)

        entered_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            100000
        ).hex()

        if hmac.compare_digest(entered_hash, stored_hash):
            return farmer["farmer_id"]

    except (ValueError, TypeError):
        return None

    return None


# ==========================================
# SAVE FARM DETAILS
# ==========================================

def save_farm_details(
    farmer_id,
    land_area=None,
    soil_type=None,
    location=None
):

    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO farm_details
            (farmer_id, land_area, soil_type, location)
            VALUES (?, ?, ?, ?)
            """,
            (farmer_id, land_area, soil_type, location)
        )

        conn.commit()
        return True

    except sqlite3.Error as error:
        conn.rollback()
        print("Farm details error:", error)
        return False

    finally:
        conn.close()


# ==========================================
# SAVE CROP RECOMMENDATIONS
# ==========================================

def save_recommendation(
    farmer_id,
    soil,
    season,
    rainfall,
    water,
    results
):

    conn = get_connection()

    try:
        conn.execute(
            """
            INSERT INTO recommendation_history
            (
                farmer_id,
                soil_type,
                season,
                rainfall,
                water_availability,
                recommended_crops
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                farmer_id,
                soil,
                season,
                rainfall,
                water,
                json.dumps(results, default=str)
            )
        )

        conn.commit()
        return True

    except sqlite3.Error as error:
        conn.rollback()
        print("Recommendation saving error:", error)
        return False

    finally:
        conn.close()


# ==========================================
# GET FARMER RECOMMENDATION HISTORY
# ==========================================

def get_recommendation_history(farmer_id):

    conn = get_connection()

    try:
        history = conn.execute(
            """
            SELECT *
            FROM recommendation_history
            WHERE farmer_id = ?
            ORDER BY created_at DESC
            """,
            (farmer_id,)
        ).fetchall()

        return [dict(row) for row in history]

    finally:
        conn.close()


# ==========================================
# INITIALIZE DATABASE
# ==========================================

if __name__ == "__main__":
    create_tables()
    print("FarmVista database is ready!")
    print("Database location:", DATABASE_NAME)