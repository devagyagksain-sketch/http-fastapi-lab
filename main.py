from fastapi import FastAPI, HTTPException, Header, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["PUT"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(GZipMiddleware, minimum_size=500)

# In-memory "database"
notes: dict[int, str] = {}
next_id = 1
version = 1

class NoteIn(BaseModel):
    text: str

@app.get("/notes")
def list_notes(
    response: Response,
    if_none_match: str | None = Header(default=None),
):
    etag = f'"v{version}"'
    headers = {"ETag": etag, "Cache-Control": "max-age=10"}

    if if_none_match == etag:
        return Response(status_code=304, headers=headers)

    response.headers["ETag"] = etag
    response.headers["Cache-Control"] = "max-age=10"
    return notes

@app.post("/notes", status_code=201)
def create_note(note: NoteIn):
    global next_id, version
    notes[next_id] = note.text
    created = {"id": next_id, "text": note.text}
    next_id += 1
    version += 1
    return created

@app.delete("/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    global version
    if note_id not in notes:
        raise HTTPException(status_code=404, detail="Note not found")
    del notes[note_id]
    version += 1

@app.put("/notes/{note_id}")
def replace_note(note_id: int, note: NoteIn):
    global version
    notes[note_id] = note.text
    version += 1
    return {"id": note_id, "text": note.text}

@app.get("/greet")
def greet(
    response: Response,
    accept_language: str = Header(default="en"),
):
    response.headers["Vary"] = "Accept-Language"

    if accept_language.startswith("es"):
        response.headers["Content-Language"] = "es"
        return {"message": "Hola!"}
    if accept_language.startswith("en"):
        response.headers["Content-Language"] = "en"
        return {"message": "Hello!"}

    raise HTTPException(status_code=406, detail="Only 'en' and 'es' are supported")

@app.get("/big")
def big_payload():
    return {"items": [{"id": i, "text": "backend engineering is fun"} for i in range(2000)]}
