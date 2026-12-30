"""Institute accounts and private student data. Every student query is scoped by institute_id."""
import hashlib, hmac, os, secrets, sqlite3, time
from contextlib import closing
from pathlib import Path

import pandas as pd

DB = Path(__file__).resolve().parent / "data" / "coaching.db"
NUMS = {"attendance": 100, "study_hours": 24, "previous_score": 100, "current_score": 100}
COLS = ["roll_no", "name", "batch", *NUMS]


def _run(sql, args=(), many=False):
    with closing(sqlite3.connect(DB, timeout=10)) as con, con:
        cur = con.executemany(sql, args) if many else con.execute(sql, args)
        return cur.fetchall()


def init_db():
    DB.parent.mkdir(exist_ok=True)
    _run("""CREATE TABLE IF NOT EXISTS institutes(id INTEGER PRIMARY KEY, name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, salt BLOB, pw BLOB, fails INTEGER DEFAULT 0, locked_until REAL DEFAULT 0)""")
    _run("""CREATE TABLE IF NOT EXISTS phone_otps(phone TEXT PRIMARY KEY, code_hash TEXT, expires REAL,
            tries INTEGER DEFAULT 0, sent_at REAL)""")
    _run("""CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, institute_id INTEGER NOT NULL
            REFERENCES institutes(id), roll_no TEXT NOT NULL, name TEXT NOT NULL, batch TEXT,
            attendance REAL, study_hours REAL, previous_score REAL, current_score REAL,
            UNIQUE(institute_id, roll_no))""")


def _otp_hash(phone, code):
    return hashlib.sha256(f"{phone}:{code}".encode()).hexdigest()


def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def register(name, email, password):
    name, email = name.strip(), email.strip().lower()
    if not name or "@" not in email or len(password) < 8:
        raise ValueError("Naam, sahi email aur kam se kam 8 character ka password daalein.")
    if email.endswith("@phone.local"):
        raise ValueError("Ye email use nahi ho sakta.")
    salt = os.urandom(16)
    try:
        _run("INSERT INTO institutes(name,email,salt,pw) VALUES(?,?,?,?)", (name, email, salt, _hash(password, salt)))
    except sqlite3.IntegrityError:
        raise ValueError("Is email se account pehle se bana hai.")


def login(email, password):
    """Return (id, name), or None. 5 wrong passwords lock the account for 5 minutes."""
    rows = _run("SELECT id,name,salt,pw,fails,locked_until FROM institutes WHERE email=?", (email.strip().lower(),))
    if not rows:
        _hash(password, b"0" * 16)
        return None
    iid, name, salt, pw, fails, locked = rows[0]
    if pw is None or locked > time.time():  # pw None: Google wala account
        return None
    if hmac.compare_digest(pw, _hash(password, salt)):
        _run("UPDATE institutes SET fails=0 WHERE id=?", (iid,))
        return iid, name
    fails += 1
    _run("UPDATE institutes SET fails=?, locked_until=? WHERE id=?",
         (fails % 5, time.time() + 300 if fails >= 5 else 0, iid))
    return None


def google_login(email, name):
    """Open or create a Google account. Never opens a password account, whose email was not verified."""
    email = email.strip().lower()
    _run("INSERT OR IGNORE INTO institutes(name,email) VALUES(?,?)", (name or email, email))
    rows = _run("SELECT id,name FROM institutes WHERE email=? AND pw IS NULL", (email,))
    return rows[0] if rows else None


def start_otp(phone):
    row = _run("SELECT sent_at FROM phone_otps WHERE phone=?", (phone,))
    if row and time.time() - row[0][0] < 30:
        return None  # OTP abhi bheja ja chuka hai
    code = f"{secrets.randbelow(10**6):06d}"
    _run("INSERT OR REPLACE INTO phone_otps VALUES(?,?,?,0,?)",
         (phone, _otp_hash(phone, code), time.time() + 600, time.time()))
    return code


def cancel_otp(phone):
    _run("DELETE FROM phone_otps WHERE phone=?", (phone,))


def check_otp(phone, code):
    """True once for a correct, unexpired code. 5 wrong tries burn the code."""
    row = _run("SELECT code_hash,expires,tries FROM phone_otps WHERE phone=?", (phone,))
    if not row or row[0][1] < time.time() or row[0][2] >= 5:
        return False
    if hmac.compare_digest(row[0][0], _otp_hash(phone, code.strip())):
        _run("DELETE FROM phone_otps WHERE phone=?", (phone,))
        return True
    _run("UPDATE phone_otps SET tries=tries+1 WHERE phone=?", (phone,))
    return False


def phone_login(phone):
    """(id, name, is_new) for a phone-verified account; None if the email key belongs to a password account."""
    email = phone.lstrip("+") + "@phone.local"
    new = not _run("SELECT 1 FROM institutes WHERE email=?", (email,))
    _run("INSERT OR IGNORE INTO institutes(name,email) VALUES(?,?)", ("Mera institute", email))
    rows = _run("SELECT id,name FROM institutes WHERE email=? AND pw IS NULL", (email,))
    return (*rows[0], new) if rows else None


def rename(institute_id, name):
    _run("UPDATE institutes SET name=? WHERE id=?", (name, institute_id))


def save_students(institute_id, df):
    """Insert or update (by roll number) rows for one institute. All rows are validated first."""
    missing = set(COLS) - set(df.columns)
    if missing:
        raise ValueError(f"Ye columns missing hain: {', '.join(sorted(missing))}")
    rows = []
    for n, r in enumerate(df[COLS].to_dict("records"), start=1):
        text = ["" if pd.isna(r[c]) else str(r[c]).strip() for c in COLS[:3]]
        if not text[0] or not text[1]:
            raise ValueError(f"Row {n}: roll_no aur name zaroori hain.")
        nums = []
        for col, top in NUMS.items():
            v = pd.to_numeric(r[col], errors="coerce")
            if pd.isna(v) or not 0 <= v <= top:
                raise ValueError(f"Row {n}: {col} 0 se {top} ke beech hona chahiye.")
            nums.append(float(v))
        rows.append((institute_id, *text, *nums))
    updates = ",".join(f"{c}=excluded.{c}" for c in COLS[1:])
    _run(f"INSERT INTO students(institute_id,{','.join(COLS)}) VALUES(?,?,?,?,?,?,?,?) "
         f"ON CONFLICT(institute_id,roll_no) DO UPDATE SET {updates}", rows, many=True)


def get_students(institute_id):
    rows = _run(f"SELECT id,{','.join(COLS)} FROM students WHERE institute_id=?", (institute_id,))
    df = pd.DataFrame(rows, columns=["id", *COLS])
    high = (df.current_score < 50) | (df.attendance < 60)
    medium = (df.current_score < 65) | (df.attendance < 75)
    df["risk"] = ["High" if h else "Medium" if m else "Low" for h, m in zip(high, medium)]
    df["change"] = df.current_score - df.previous_score
    return df


def delete_student(institute_id, student_id):
    _run("DELETE FROM students WHERE id=? AND institute_id=?", (int(student_id), institute_id))
