from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import ALLOWED_ORIGINS
from app.errors import add_error_handlers
from app.models import Health
from app.routes import checks, plans

app = FastAPI(title="ZeroScript", version="1.0.0")
add_error_handlers(app)
app.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS,
                   allow_methods=["GET", "POST", "PATCH"],
                   allow_headers=["Authorization", "Content-Type"])


@app.get("/health", response_model=Health, operation_id="health")
def health():
    return Health(ok=True)


app.include_router(plans.router)
app.include_router(checks.router)
