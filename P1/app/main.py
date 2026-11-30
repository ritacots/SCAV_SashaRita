"""P1 - JPEG as a Service: FastAPI entry point."""
from fastapi import FastAPI

# FastAPI generates the interactive docs at /docs automatically
app = FastAPI(title="practice1 - JPEG as a Service")


@app.get("/health")
def health():
    """Liveness check: returns ok if the API is up."""
    return {"status": "ok"}