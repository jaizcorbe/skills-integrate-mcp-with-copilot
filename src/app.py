"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pathlib import Path
import os
import sqlite3

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# SQLite database path
DB_PATH = current_dir / "activities.db"

# Initial seed data (for first run)
INITIAL_ACTIVITIES = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activities (
            name TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            schedule TEXT NOT NULL,
            max_participants INTEGER NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS participants (
            activity_name TEXT NOT NULL,
            email TEXT NOT NULL,
            UNIQUE(activity_name, email),
            FOREIGN KEY (activity_name) REFERENCES activities(name) ON DELETE CASCADE
        )
    """)

    cursor.execute("SELECT COUNT(1) as count FROM activities")
    existing = cursor.fetchone()[0]
    if existing == 0:
        for name, activity in INITIAL_ACTIVITIES.items():
            cursor.execute(
                "INSERT OR IGNORE INTO activities (name, description, schedule, max_participants) VALUES (?, ?, ?, ?)",
                (name, activity["description"], activity["schedule"], activity["max_participants"])
            )
            for email in activity["participants"]:
                cursor.execute(
                    "INSERT OR IGNORE INTO participants (activity_name, email) VALUES (?, ?)",
                    (name, email)
                )

    conn.commit()
    conn.close()


def get_activities_from_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM activities")
    activities_rows = cursor.fetchall()

    result = {}
    for row in activities_rows:
        cursor.execute("SELECT email FROM participants WHERE activity_name = ?", (row["name"],))
        participants = [r["email"] for r in cursor.fetchall()]
        result[row["name"]] = {
            "description": row["description"],
            "schedule": row["schedule"],
            "max_participants": row["max_participants"],
            "participants": participants
        }
    conn.close()
    return result


# Initialize DB on startup
init_db()


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return get_activities_from_db()


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM activities WHERE name = ?", (activity_name,))
    activity = cursor.fetchone()
    if activity is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    cursor.execute("SELECT email FROM participants WHERE activity_name = ? AND email = ?", (activity_name, email))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Student is already signed up")

    cursor.execute("SELECT COUNT(*) FROM participants WHERE activity_name = ?", (activity_name,))
    current_count = cursor.fetchone()[0]

    if current_count >= activity["max_participants"]:
        conn.close()
        raise HTTPException(status_code=400, detail="Activity is already full")

    cursor.execute("INSERT INTO participants (activity_name, email) VALUES (?, ?)", (activity_name, email))
    conn.commit()
    conn.close()
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM activities WHERE name = ?", (activity_name,))
    activity = cursor.fetchone()
    if activity is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    cursor.execute("SELECT email FROM participants WHERE activity_name = ? AND email = ?", (activity_name, email))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Student is not signed up for this activity")

    cursor.execute("DELETE FROM participants WHERE activity_name = ? AND email = ?", (activity_name, email))
    conn.commit()
    conn.close()
    return {"message": f"Unregistered {email} from {activity_name}"}
