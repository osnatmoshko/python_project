# api/gemini_api.py
import os
import requests
import urllib3
from dotenv import load_dotenv
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from db.connection import SessionLocal
from db.models import Recipe

# ביטול אזהרות SSL עבור סינון רימון
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

router = APIRouter()

# ===========================
# פונקציות עזר
# ===========================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# טעינת משתני סביבה
load_dotenv()
API_KEY = os.getenv("API_KEY")

# מילון לשמירת היסטוריית שיחות לפי משתמש
chat_history = {}

# ===========================
# נקודת קצה לשיחה עם Gemini
# ===========================
@router.get("/chat")
def chat(user_question: str, db: Session = Depends(get_db), user_id: str = "default_user"):
    try:
        # שמירה של היסטוריה
        if user_id not in chat_history:
            chat_history[user_id] = []

        # הוספת השאלה של המשתמש להיסטוריה
        chat_history[user_id].append({"role": "user", "content": user_question})

        # בניית ההיסטוריה לטקסט
        history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history[user_id]])

        # חיפוש מתכון דומה במסד
        recipe_query = db.query(Recipe).filter(Recipe.Title.ilike(f"%{user_question}%")).first()
        recipe_link = f"http://127.0.0.1:8000/recipes/{recipe_query.Id}" if recipe_query else None

        # שליפת כל המתכונים הקיימים להקשר
        recipes = db.query(Recipe).all()
        context = "\n".join([f"מתכון: {r.Title}" for r in recipes])

        # בניית payload ל-Gemini
        payload = {
            "contents": [{
                "parts": [{
                    "text": (
                        f"ענה בעברית כעוזר אפייה מקצועי.\n"
                        f"היסטוריית השיחות:\n{history_text}\n"
                        f"השאלה הנוכחית היא: {user_question}\n"
                        f"המתכונים הקיימים במאגר שלך הם: {context}\n"
                        f"{'מצא מתכון דומה כאן: ' + recipe_link if recipe_link else ''}"
                    )
                }]
            }]
        }

        # כתובת ה-API של Gemini
        target_url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.5-flash:generateContent?key=" + API_KEY
        )
        print(f"DEBUG: Sending request to: {target_url}")

        # שליחת הבקשה עם ביטול אימות SSL
        response = requests.post(target_url, json=payload, verify=False, timeout=30)

        if response.status_code != 200:
            return {"error": f"שגיאה {response.status_code}", "details": response.json()}

        data = response.json()

        # חילוץ התשובה מ-Gemini
        if "candidates" in data and len(data["candidates"]) > 0:
            answer = data["candidates"][0]["content"]["parts"][0]["text"]
            # שמירה של תשובת הסוכן בהיסטוריה
            chat_history[user_id].append({"role": "assistant", "content": answer})
            return {"answer": answer, "recipe_link": recipe_link}
        else:
            return {"error": "No response from AI", "details": data}

    except Exception as e:
        return {"error": "Connection error", "details": str(e)}
