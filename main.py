
"""
ГАЛЕРЕЯ КАРТИН - API + ЭЛЕГАНТНЫЙ САЙТ
Запуск: python main.py
"""

import sqlite3
import os
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import shutil

app = FastAPI(title="GALLERY")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

IMAGES_DIR = "images"
os.makedirs(IMAGES_DIR, exist_ok=True)
app.mount("/images", StaticFiles(directory=IMAGES_DIR), name="images")

class Painting(BaseModel):
    title: str
    author: str
    year: int
    image_url: str

class PaintingUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    year: Optional[int] = None
    image_url: Optional[str] = None

class PaintingResponse(Painting):
    id: int

def get_db():
    conn = sqlite3.connect('base.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS paintings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            year INTEGER NOT NULL,
            image_url TEXT NOT NULL
        )
    ''')
    cursor.execute('SELECT COUNT(*) FROM paintings')
    if cursor.fetchone()[0] == 0:
        sample = [
            ("Звёздная ночь", "Винсент Ван Гог", 1889, "/images/Stary_night.jpg"),
            ("Мона Лиза", "Леонардо да Винчи", 1503, "/images/mona_liza.jpg"),
            ("Девушка с жемчужной серёжкой", "Ян Вермеер", 1665, "/images/purl_girl.jpg"),
            ("Постоянство памяти", "Сальвадор Дали", 1931, "/images/memory.jpg"),
            ("Крик", "Эдвард Мунк", 1893, "/images/scream.jpg"),
            ("Подсолнухи", "Винсент Ван Гог", 1888, "/images/flowers.jpg"),
            ("Тайная вечеря", "Леонардо да Винчи", 1498, "/images/vechera.jpg"),
            ("Герника", "Пабло Пикассо", 1937, "/images/gernika.jpg"),
            ("Ночной дозор", "Рембрандт", 1642, "/images/night.jpg"),
            ("Авиньонские девицы", "Пабло Пикассо", 1907, "/images/avin.jpg")
        ]
        cursor.executemany('INSERT INTO paintings (title, author, year, image_url) VALUES (?, ?, ?, ?)', sample)
    conn.commit()
    conn.close()

init_db()

@app.get("/", response_class=HTMLResponse)
def root():
    with open("gallery.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/paintings", response_model=List[PaintingResponse])
def get_paintings(author: Optional[str] = None):
    conn = get_db()
    cursor = conn.cursor()
    if author:
        cursor.execute('SELECT * FROM paintings WHERE author = ?', (author,))
    else:
        cursor.execute('SELECT * FROM paintings')
    result = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return result

@app.get("/api/paintings/{painting_id}", response_model=PaintingResponse)
def get_painting(painting_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM paintings WHERE id = ?', (painting_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Not found")
    return dict(row)

@app.get("/api/authors")
def get_authors():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT author FROM paintings ORDER BY author')
    authors = [row['author'] for row in cursor.fetchall()]
    conn.close()
    return authors

@app.post("/api/paintings", response_model=PaintingResponse)
def create_painting(painting: Painting):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO paintings (title, author, year, image_url) VALUES (?, ?, ?, ?)',
        (painting.title, painting.author, painting.year, painting.image_url)
    )
    pid = cursor.lastrowid
    conn.commit()
    cursor.execute('SELECT * FROM paintings WHERE id = ?', (pid,))
    result = dict(cursor.fetchone())
    conn.close()
    return result

@app.post("/api/upload")
async def upload_image(file: UploadFile = File(...)):
    filename = file.filename
    file_path = os.path.join(IMAGES_DIR, filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"url": f"/images/{filename}"}

@app.put("/api/paintings/{painting_id}", response_model=PaintingResponse)
def update_painting(painting_id: int, painting: PaintingUpdate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM paintings WHERE id = ?', (painting_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(404, "Not found")
    updates, values = [], []
    for field in ['title', 'author', 'year', 'image_url']:
        val = getattr(painting, field)
        if val is not None:
            updates.append(f'{field} = ?')
            values.append(val)
    if updates:
        values.append(painting_id)
        cursor.execute(f'UPDATE paintings SET {", ".join(updates)} WHERE id = ?', values)
        conn.commit()
    cursor.execute('SELECT * FROM paintings WHERE id = ?', (painting_id,))
    result = dict(cursor.fetchone())
    conn.close()
    return result

@app.delete("/api/paintings/{painting_id}")
def delete_painting(painting_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM paintings WHERE id = ?', (painting_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(404, "Not found")
    cursor.execute('DELETE FROM paintings WHERE id = ?', (painting_id,))
    conn.commit()
    conn.close()
    return {"message": "Deleted"}

@app.get("/api/download-db")
def download_db():
    return FileResponse("base.db", filename="gallery.db")

if __name__ == "__main__":
    print("\n" + "="*50)
    print("GALLERY")
    print("="*50)
    print("http://localhost:8000")
    print("="*50)
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)