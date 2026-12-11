"""Local API and single-page investigation UI."""
from __future__ import annotations
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from pathlib import Path
import json
import tempfile
from .analysis import analyze
from .model import load_trace
from .telemetry import instrument_app

PACKAGE_ROOT=Path(__file__).resolve().parent
app=FastAPI(title="Cascade Forensics",version="0.1.0")
class ServiceInfo(BaseModel):
    service: str
    version: str
    health: str
    docs: str

class HealthResponse(BaseModel):
    status: str
    engine: str
    version: str

@app.get("/")
def service_info() -> ServiceInfo: return ServiceInfo(service="Cascade analysis API",version="0.1.0",health="/health",docs="/docs")
@app.get("/api/demo")
def demo():
    events,errors=load_trace(str(PACKAGE_ROOT/"data"/"research-handoff.jsonl"))
    return analyze(events,errors)
@app.post("/api/analyze")
async def upload(files:list[UploadFile]=File(...)):
    if len(files)>20: raise HTTPException(413,"Maximum 20 files per import")
    results=[]
    for file in files:
        raw=await file.read(25*1024*1024+1)
        if len(raw)>25*1024*1024: raise HTTPException(413,f"{file.filename}: file exceeds 25 MiB")
        temp=None
        try:
            with tempfile.NamedTemporaryFile(prefix="cascade-import-",suffix=Path(file.filename or "trace.json").suffix or ".json",delete=False) as handle:
                handle.write(raw)
                temp=Path(handle.name)
            events,errors=load_trace(str(temp))
            for event in events:
                event.provenance.setdefault("importFileName",file.filename or "uploaded-trace")
                if event.provenance.get("sourceFile")==temp.name:
                    event.provenance["sourceFile"]=file.filename or "uploaded-trace"
            results.append({"filename":file.filename,"report":analyze(events,errors)})
        except Exception as e: results.append({"filename":file.filename,"error":str(e)})
        finally:
            if temp: temp.unlink(missing_ok=True)
    return {"results":results}
@app.get("/health")
def health() -> HealthResponse: return HealthResponse(status="ok",engine="deterministic",version="0.1.0")

instrument_app(app)
