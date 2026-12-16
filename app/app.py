import json
import os
import sqlite3
import time

from flask import Flask, g, redirect, render_template_string, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

# --- Week 2: 의도한 취약점용 FLAG (학습용 랩 전용, 실제 비밀 아님) ---
FLAG_WEAK_LOGIN = "FLAG{weak_login_no_rate_limit}"
FLAG_SQLI = "FLAG{sql_injection_in_login}"
FLAG_XSS = "FLAG{stored_xss_in_post_body}"

DB_PATH = os.environ.get("DB_PATH", "app.db")
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", "uploads")
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".gif", ".txt", ".pdf"}
os.makedirs(UPLOAD_DIR, exist_ok=True)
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
    <a href="/post/new">글쓰기</a> | <a href="/upload">업로드</a> | <a href="/logout">로그아웃 ({{ session['user'] }})</a>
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
<!-- [VULN: XSS] |safe는 본문을 이스케이프 없이 그대로 HTML로 그린다.
     안전 모드에서는 저장할 때 이미 이스케이프했으므로 |safe를 써도 태그로 해석되지 않는다. -->
<div>{{ post['body']|safe }}</div>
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
        db = get_db()

        if VULN_MODE:
            # [VULN: SQLI] 사용자 입력을 SQL 문자열에 그대로 끼워 넣음.
            # 예: username = admin' -- 를 넣으면 비밀번호 검사 자체를 건너뛸 수 있다.
            query = "SELECT * FROM users WHERE username = '%s'" % username
            log_event("sqli_attempt", username=username, query=query)
            try:
                user = db.execute(query).fetchone()
            except sqlite3.Error as e:
                log_event("sqli_error", username=username, error=str(e))
                user = None
            if user:
                # 취약 모드: 쿼리가 통과되면 비밀번호 검사 없이도 로그인됨 (인젝션 성공 시)
                session["user"] = user["username"]
                log_event("login_success", username=user["username"], via="sqli_or_normal")
                if FLAG_SQLI not in username:
                    pass
                return redirect(url_for("index"))
        else:
            # 안전 모드: 자리표시자(placeholder)를 쓰면 입력이 SQL 문법으로 해석되지 않는다
            user = db.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            if user and check_password_hash(user["password_hash"], password):
                session["user"] = user["username"]
                log_event("login_success", username=username)
                return redirect(url_for("index"))

        # [VULN: WEAK_LOGIN] 두 모드 모두 시도 횟수 제한이 없다 (3주차 이후 과제에서 제한 추가 예정)
        log_event("login_failed", username=username, mode="vuln" if VULN_MODE else "safe")
        error = "아이디 또는 비밀번호가 틀렸습니다."
        if VULN_MODE and username == "' OR '1'='1":
            error += " (hint: " + FLAG_SQLI + ")"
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
            if not VULN_MODE:
                # 안전 모드: 꺾쇠괄호를 무해한 문자로 바꿔서 저장 (브라우저가 태그로 해석 못 함)
                body = (
                    body.replace("&", "&amp;")
                    .replace("<", "&lt;")
                    .replace(">", "&gt;")
                )
            if "<script" in body.lower():
                log_event("xss_attempt", username=session["user"], mode="vuln" if VULN_MODE else "safe")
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


UPLOAD_FORM = """
<h2>파일 업로드</h2>
{% if error %}<p style="color:crimson">{{ error }}</p>{% endif %}
{% if ok %}<p style="color:green">업로드 완료: {{ ok }}</p>{% endif %}
<form method="post" enctype="multipart/form-data">
  <p><input type="file" name="file"></p>
  <button>업로드</button>
</form>
<p><a href="/uploads/" target="_blank">업로드 폴더 보기</a></p>
"""


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if "user" not in session:
        return redirect(url_for("login"))
    error = None
    ok = None
    if request.method == "POST":
        f = request.files.get("file")
        if f and f.filename:
            ext = os.path.splitext(f.filename)[1].lower()
            if VULN_MODE:
                # [VULN: FILE_UPLOAD] 파일 이름을 검사하지 않고 그대로 사용, 확장자 제한도 없음
                dest_name = f.filename
                dest = os.path.join(UPLOAD_DIR, dest_name)
                f.save(dest)
                log_event("file_uploaded", username=session["user"], filename=dest_name, mode="vuln")
                if ext not in ALLOWED_EXT:
                    ok = dest_name + " (hint: FLAG{unrestricted_file_upload})"
                else:
                    ok = dest_name
            else:
                # 안전 모드: 이름을 안전한 형태로 바꾸고, 허용된 확장자만 저장
                if ext not in ALLOWED_EXT:
                    error = "허용되지 않는 파일 형식입니다: " + ext
                else:
                    dest_name = secure_filename(f.filename)
                    dest = os.path.join(UPLOAD_DIR, dest_name)
                    f.save(dest)
                    log_event("file_uploaded", username=session["user"], filename=dest_name, mode="safe")
                    ok = dest_name
    return page(UPLOAD_FORM, error=error, ok=ok)