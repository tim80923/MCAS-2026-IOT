import os
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from google import genai


# =========================
# Environment Variables
# =========================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SECRET_KEY = os.getenv("SECRET_KEY")
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.8-flash",
)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

if not GEMINI_API_KEY:
    raise RuntimeError(
        "找不到 GEMINI_API_KEY，請先建立 .env 並填入 API Key。"
    )

if not SECRET_KEY or SECRET_KEY == "CHANGE_ME":
    raise RuntimeError(
        "請在 .env 設定安全的 SECRET_KEY。"
    )


# =========================
# Flask
# =========================

app = Flask(__name__)
app.secret_key = SECRET_KEY


# Lab 用簡化帳號
# 正式系統不應以明文保存密碼
USERS = {
    "admin": "1234",
}


# =========================
# Gemini
# =========================

gemini_client = genai.Client(
    api_key=GEMINI_API_KEY
)


def ask_gemini(
    message,
    previous_interaction_id=None,
):
    params = {
        "model": GEMINI_MODEL,
        "input": message,
    }

    if previous_interaction_id:
        params["previous_interaction_id"] = (
            previous_interaction_id
        )

    interaction = (
        gemini_client.interactions.create(
            **params
        )
    )

    reply = (
        interaction.output_text or ""
    ).strip()

    if not reply:
        reply = "Gemini 沒有回傳文字內容。"

    return reply, interaction.id


def ask_groq(message, history):
    from groq import Groq

    if not GROQ_API_KEY:
        raise RuntimeError("找不到 GROQ_API_KEY，請在 .env 中設定。")

    client = Groq(api_key=GROQ_API_KEY)

    # 組裝多輪對話歷史
    messages = [
        {"role": "system", "content": "請使用繁體中文回答所有問題。"}
    ]
    # 保留最近的歷史對話（防止 cookie 過大）
    for h in history[-6:]:
        messages.append(h)
    messages.append({"role": "user", "content": message})

    chat_completion = client.chat.completions.create(
        messages=messages,
        model=GROQ_MODEL,
    )

    reply = chat_completion.choices[0].message.content or ""
    return reply.strip()

# =========================
# Login Required
# =========================

def login_required(view):

    @wraps(view)
    def wrapped(*args, **kwargs):

        if "user" not in session:

            # API 不做 redirect
            if request.path.startswith("/api/"):
                return jsonify({
                    "error": "請先登入"
                }), 401

            return redirect(
                url_for("login")
            )

        return view(*args, **kwargs)

    return wrapped


# =========================
# Login
# =========================

@app.route(
    "/",
    methods=["GET", "POST"],
)
def login():

    if request.method == "POST":

        username = (
            request.form
            .get("username", "")
            .strip()
        )

        password = request.form.get(
            "password",
            "",
        )

        if (
            username in USERS
            and USERS[username] == password
        ):

            session.clear()

            session["user"] = username

            return redirect(
                url_for("chat_room")
            )

        return render_template(
            "login.html",
            msg="帳號或密碼錯誤",
        )

    if "user" in session:
        return redirect(
            url_for("chat_room")
        )

    return render_template(
        "login.html"
    )


# =========================
# Chat Page
# =========================

@app.get("/chat")
@login_required
def chat_room():
    provider_name = "Qwen" if LLM_PROVIDER == "groq" else "Gemini"
    return render_template(
        "chat.html",
        username=session["user"],
        provider=provider_name,
    )


# =========================
# Gemini API
# =========================

@app.post("/api/chat")
@login_required
def api_chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()

    if not message:
        return jsonify({"error": "訊息不可為空"}), 400

    if len(message) > 2000:
        return jsonify({"error": "訊息過長"}), 400

    try:
        if LLM_PROVIDER == "groq":
            history = session.get("chat_history", [])
            reply = ask_groq(message, history)
            # 儲存對話歷史
            history.append({"role": "user", "content": message})
            history.append({"role": "assistant", "content": reply})
            session["chat_history"] = history
            return jsonify({
                "reply": reply,
                "model_name": f"Groq ({GROQ_MODEL})"
            })
        else:
            previous_id = session.get("gemini_interaction_id")
            reply, interaction_id = ask_gemini(message, previous_id)
            session["gemini_interaction_id"] = interaction_id
            return jsonify({
                "reply": reply,
                "model_name": "Gemini"
            })

    except Exception as error:
        print("[API Error]", error)
        return jsonify({
            "error": f"API 呼叫失敗：{error}"
        }), 502


# =========================
# Reset Conversation
# =========================

@app.post("/api/reset")
@login_required
def reset_chat():
    session.pop("gemini_interaction_id", None)
    session.pop("chat_history", None)
    provider_name = "Qwen" if LLM_PROVIDER == "groq" else "Gemini"
    return jsonify({
        "ok": True,
        "provider": provider_name
    })


# =========================
# Logout
# =========================

@app.post("/logout")
@login_required
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )


# =========================
# Run Server
# =========================

if __name__ == "__main__":

    print(
        "=== Lab6 Flask Server ==="
    )

    print(
        "Listening on "
        "http://0.0.0.0:3000"
    )

    print(
        "Debug mode is OFF"
    )

    app.run(
        host="0.0.0.0",
        port=3000,
        debug=False,
    )
