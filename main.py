from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, status
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.openapi.docs import get_swagger_ui_html
import secrets
import os
import shutil
from database import init_db, get_db_connection

# Создаем приложение с отключенным публичным docs
app = FastAPI(title="Питомник СвиноВайб API", docs_url=None, redoc_url=None)

security = HTTPBasic()

# ЛОГИН И ПАРОЛЬ ДЛЯ АДМИНКИ (можешь поменять на свои)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "123"

def authenticate_admin(credentials: HTTPBasicCredentials = Depends(security)):
    is_username_correct = secrets.compare_digest(credentials.username, ADMIN_USERNAME)
    is_password_correct = secrets.compare_digest(credentials.password, ADMIN_PASSWORD)
    if not (is_username_correct and is_password_correct):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

# Защищенный вход в панель Swagger
@app.get("/docs", include_in_schema=False)
def get_documentation(username: str = Depends(authenticate_admin)):
    return get_swagger_ui_html(openapi_url="/openapi.json", title="Админка Питомника")

@app.get("/openapi.json", include_in_schema=False)
def get_open_api_endpoint(username: str = Depends(authenticate_admin)):
    from fastapi.openapi.utils import get_openapi
    return get_openapi(title="Питомник API", version="1.0.0", routes=app.routes)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("static", exist_ok=True)

# Раздача статики и загруженных фото
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/")
def root():
    from fastapi.responses import FileResponse
    return FileResponse("static/index.html")

# [API]: Получить список всех свинок
@app.get("/api/pigs")
def get_pigs():
    conn = get_db_connection()
    pigs = conn.execute("SELECT * FROM pigs ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(p) for p in pigs]

# [API]: Добавить новую свинку с фото
@app.post("/api/pigs")
async def create_pig(
    name: str = Form(...),
    breed: str = Form(...),
    gender: str = Form(...),
    age: str = Form(...),
    price: int = Form(...),
    status: str = Form("В наличии"),
    description: str = Form(""),
    photo: UploadFile = File(None)
):
    image_url = "https://images.unsplash.com/photo-1548767797-d8c844163c4c?w=600"
    if photo:
        file_location = f"uploads/{photo.filename}"
        with open(file_location, "wb+") as file_object:
            shutil.copyfileobj(photo.file, file_object)
        image_url = f"/uploads/{photo.filename}"

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO pigs (name, breed, gender, age, price, status, image_url, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (name, breed, gender, age, price, status, image_url, description))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return {"message": "Свинка успешно добавлена!", "id": new_id}

# [API]: Удалить свинку (когда продали)
@app.delete("/api/pigs/{pig_id}")
def delete_pig(pig_id: int):
    conn = get_db_connection()
    conn.execute("DELETE FROM pigs WHERE id = ?", (pig_id,))
    conn.commit()
    conn.close()
    return {"message": "Свинка удалена"}

# [API]: Быстро сменить статус свинки (В наличии / Забронирован)
@app.patch("/api/pigs/{pig_id}/status")
def update_pig_status(pig_id: int, status: str):
    conn = get_db_connection()
    conn.execute("UPDATE pigs SET status = ? WHERE id = ?", (status, pig_id))
    conn.commit()
    conn.close()
    return {"message": f"Статус свинки #{pig_id} изменен на: {status}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)