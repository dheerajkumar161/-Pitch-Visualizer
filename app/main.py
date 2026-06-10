import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.routes.storyboard import router as storyboard_router

app = FastAPI(
    title="The Pitch Visualizer",
    description="Convert business narratives into visual storyboards with AI-driven prompts and exports.",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")
app.include_router(storyboard_router)
