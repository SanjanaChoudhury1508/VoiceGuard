from fastapi import FastAPI

app = FastAPI(
    title="VoiceGuard",
    description=(
        "AI Voice Agent Safety and "
        "Invariant Verification Framework"
    ),
    version="0.1.0",
)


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