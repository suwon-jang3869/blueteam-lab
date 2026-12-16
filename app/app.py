import json
import os
import sqlite3
import time

from flask import Flask, g, redirect, render_template_string, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

DB_PATH = os.environ.get("DB_PATH", "app.db")
LOG_PATH = os.environ.get("LOG_PATH", "app.log")
VULN_MODE = os.environ.get("VULN_MODE", "off") == "on"  # B단계부터 사용

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "lab-only-secret")


# ---------- 로그: 한 줄에 JSON 하나 ----------
def log_event(event, **fields):
    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "event": event,
        "ip": request.headers.get("X-Real-IP", request.remote_addr),
        **fields,
    }
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


@app.after_request
def log_request(resp):
    # 모든 요청을 기록 (누가, 무엇을, 결과는 어땠는지)
    log_event("request", method=request.method, path=request.path, status=resp.status_code)
    return resp


# ---------- DB ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY,
            author TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            created TEXT NOT NULL
        );
        """
    )
    db.commit()
    db.close()


init_db()

# ---------- 화면 (HTML 조각) ----------
BASE = """
<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>Lab Board</title></head>
<body style="font-family:sans-serif;max-width:720px;margin:24px auto;padding:0 16px">
<nav>
  <a href="/">게시판</a> |
  {% if session.get('user') %}
    <a href="/post/new">글쓰기</a> | <a href="/logout">로그아웃 ({{ session['user'] }})</a>
  {% else %}
    <a href="/login">로그인</a> | <a href="/register">회원가입</a>
  {% endif %}
</nav><hr>
{{ body|safe }}
</body></html>
"""

INDEX = """
<h2>게시판</h2>
{% for p in posts %}
  <p><a href="/post/{{ p['id'] }}">{{ p['title'] }}</a> - {{ p['author'] }} ({{ p['created'] }})</p>
{% else %}
  <p>아직 글이 없습니다.</p>
{% endfor %}
"""

FORM_USER = """
<h2>{{ title }}</h2>
{% if error %}<p style="color:crimson">{{ error }}</p>{% endif %}
<form method="post">
  <p>아이디 <input name="username"></p>
  <p>비밀번호 <input name="password" type="password"></p>
  <button>{{ title }}</button>
</form>
"""

NEWPOST = """
<h2>글쓰기</h2>
<form method="post">
  <p>제목 <input name="title" size="40"></p>
  <p><textarea name="body" rows="8" cols="50"></textarea></p>
  <button>등록</button>
</form>
"""

VIEWPOST = """
<h2>{{ post['title'] }}</h2>
<p>{{ post['author'] }} · {{ post['created'] }}</p>
<div>{{ post['body'] }}</div>
"""


def page(inner, **ctx):
    # inner를 먼저 렌더링한 뒤 BASE 틀에 끼워 넣는다
    body = render_template_string(inner, **ctx)
    return render_template_string(BASE, body=body)


# ---------- 라우트 ----------
@app.route("/")
def index():
    posts = get_db().execute(
        "SELECT id, author, title, created FROM posts ORDER BY id DESC"
    ).fetchall()
    return page(INDEX, posts=posts)


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            error = "아이디와 비밀번호를 입력하세요."
        else:
            try:
                db = get_db()
                db.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password)),
                )
                db.commit()
                log_event("register", username=username)
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                error = "이미 있는 아이디입니다."
    return page(FORM_USER, title="회원가입", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user"] = user["username"]
            log_event("login_success", username=username)
            return redirect(url_for("index"))
        log_event("login_failed", username=username)
        error = "아이디 또는 비밀번호가 틀렸습니다."
    return page(FORM_USER, title="로그인", error=error)


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("index"))


@app.route("/post/new", methods=["GET", "POST"])
def post_new():
    if "user" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "")
        if title:
            db = get_db()
            db.execute(
                "INSERT INTO posts (author, title, body, created) VALUES (?, ?, ?, ?)",
                (session["user"], title, body, time.strftime("%Y-%m-%d %H:%M")),
            )
            db.commit()
            log_event("post_created", username=session["user"], title=title)
        return redirect(url_for("index"))
    return page(NEWPOST)


@app.route("/post/<int:post_id>")
def post_view(post_id):
    post = get_db().execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    if post is None:
        return page("<p>글이 없습니다.</p>"), 404
    return page(VIEWPOST, post=post)