from typing import Annotated
from pydantic import BaseModel
from fastapi import Depends, FastAPI, HTTPException, Query, Path, Request
from sqlmodel import Field, Session, SQLModel, create_engine, select
from models import Track, User ,TrackUpdate
from auth import token_create
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

sqlite_file_name = "audioserver.db"
sqlite_url = f"sqlite:///{sqlite_file_name}"

connect_args = {"check_same_thread": False}
engine = create_engine(sqlite_url, connect_args=connect_args)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]

app = FastAPI()
templates = templates = Jinja2Templates(directory="templates")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()


@app.post("/token")
async def get_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], session:SessionDep):
    user = session.exec(select(User).where(User.login == form_data.username)).first()
    if not user or user.password != form_data.password:
        raise HTTPException(status_code=404, detail="password or login is incorrect")
    
    token = token_create(data={"sub": user.login})
    return {"access_token": token, "token_type": "bearer"}

@app.get("/",response_class = HTMLResponse)
async def track_list_page(request: Request, sessssion: SessionDep):
    tracks = session.exec(select(Track)).all

tracks = {
    1: {
        "id": 1,
        "title": "Midnight Drive",
        "artist": "Neon City",
        "album": "Neon Lights",
        "genre": "Synthwave",
        "year": 2019
    },
    2: {
        "id": 2,
        "title": "Golden Horizon",
        "artist": "The Wanderers",
        "album": "Sunset Stories",
        "genre": "Indie Rock",
        "year": 2021
    },
    3: {
        "id": 3,
        "title": "Quantum Beat",
        "artist": "DJ Nova",
        "album": "Digital Dreams",
        "genre": "EDM",
        "year": 2020
    },
    4: {
        "id": 4,
        "title": "Old Town Blues",
        "artist": "Samuel King",
        "album": "Dusty Roads",
        "genre": "Blues",
        "year": 2015
    },
    5: {
        "id": 5,
        "title": "Sky Above",
        "artist": "Luna Waves",
        "album": "Open Skies",
        "genre": "Pop",
        "year": 2022
    },
    6: {
        "id": 6,
        "title": "Code Runner",
        "artist": "Pixel Masters",
        "album": "8-bit Adventure",
        "genre": "Chiptune",
        "year": 2018
    },
    7: {
        "id": 7,
        "title": "Rainy Café",
        "artist": "Blue Note Trio",
        "album": "Late Night Jazz",
        "genre": "Jazz",
        "year": 2017
    },
    8: {
        "id": 8,
        "title": "Fire Within",
        "artist": "Iron Pulse",
        "album": "Burning Hearts",
        "genre": "Rock",
        "year": 2016
    },
    9: {
        "id": 9,
        "title": "Ocean Echo",
        "artist": "Deep Sound",
        "album": "Blue Planet",
        "genre": "Ambient",
        "year": 2023
    },
    10: {
        "id": 10,
        "title": "Street Rhythm",
        "artist": "MC Flow",
        "album": "Urban Flow",
        "genre": "Hip-Hop",
        "year": 2020
    }
}


@app.get("/tracks/all")
async def get_tracks(session: SessionDep):
    tracks = session.exec(select(Track)).all()

    return {"tracks": tracks}

@app.get("/tracks/search")
async def search_tracks(q: str = Query(..., min_length=1, max_length=100, description="Search query for track title, artist, album, or genre")):
    results = {track['id']: track for track in tracks.values() if q.lower() in track['title'].lower() or q.lower() in track['artist'].lower() or q.lower() in track['album'].lower() or q.lower() in track['genre'].lower()}
    return {"results": results}

@app.get("/tracks/{track_id}")
async def get_track(track_id: int, session: SessionDep):
    track = session.get(Track, track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Hero not found")
    
    return {"track": tracks}
    

    


@app.post("/tracks/create")
async def create_track(body: Track, session: SessionDep, token: Annotated[str, Depends(oauth2_scheme)]):
    session.add(body)
    session.commit()
    session.refresh(body)
    return {"track":body}

@app.delete("/tracks/{track_id}")
async def delete_track(track_id: int, session: SessionDep, token: Annotated[str, Depends(oauth2_scheme)]):
    track = session.get(Track, track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    session.delete(track)
    session.commit()
    return {"message": 'Track was deleted'}

@app.patch("/tracks/{track_id}")
async def update_track(track_id: int, body: TrackUpdate, session: SessionDep, token: Annotated[str, Depends(oauth2_scheme)]):
    track = session.get(Track, track_id)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    track_data = body.model_dump(exclude_unset= True)
    track.sqlmodel_update(track_data)
    session.add(track)
    session.commit()
    session.refresh(track)
    return track