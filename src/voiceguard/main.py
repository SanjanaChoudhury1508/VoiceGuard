from fastapi import FastAPI
from voiceguard.api.routes import router
app = FastAPI(
    title="VoiceGuard",
    description=(
        "AI Voice Agent Safety and "
        "Invariant Verification Framework"
    ),
    version="0.1.0",
)

app.include_router(router)

@app.get("/")
def root():
    return {
        "project": "VoiceGuard",
        "status": "running",
        "version": "0.1.0",
        "description": (
            "AI Voice Agent Safety Monitoring Framework"
        ),
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "voiceguard",
    }