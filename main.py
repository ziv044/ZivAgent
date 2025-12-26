"""
ZivAgent - Personal Assistant Agent
Main FastAPI application entry point.
"""

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings, TEMPLATES_DIR, STATIC_DIR

# Import routers
from app.api.routes import chat, reminders, goals, finance, admin

settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Smart Personal Assistant Agent with RAG, Reminders, Goals, and Finance tracking",
    version="1.0.0",
    debug=settings.debug
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Templates
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Include API routers
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(reminders.router, prefix="/api/reminders", tags=["Reminders"])
app.include_router(goals.router, prefix="/api/goals", tags=["Goals"])
app.include_router(finance.router, prefix="/api/finance", tags=["Finance"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])


# Frontend routes
@app.get("/")
async def home(request: Request):
    """Main chat interface."""
    return templates.TemplateResponse("chat.html", {"request": request})


@app.get("/admin")
async def admin_dashboard(request: Request):
    """Admin dashboard."""
    return templates.TemplateResponse("admin/dashboard.html", {"request": request})


@app.get("/admin/reminders")
async def admin_reminders(request: Request):
    """Reminders management page."""
    return templates.TemplateResponse("admin/reminders.html", {"request": request})


@app.get("/admin/goals")
async def admin_goals(request: Request):
    """Goals management page."""
    return templates.TemplateResponse("admin/goals.html", {"request": request})


@app.get("/admin/finance")
async def admin_finance(request: Request):
    """Finance management page."""
    return templates.TemplateResponse("admin/finance.html", {"request": request})


@app.get("/admin/rag")
async def admin_rag(request: Request):
    """RAG document browser page."""
    return templates.TemplateResponse("admin/rag.html", {"request": request})


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "app": settings.app_name}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
