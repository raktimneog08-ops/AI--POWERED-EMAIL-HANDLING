import sys
import os
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Add core directory to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), "core"))

from core import gmail_engine
from core import draft_machine

load_dotenv()

app = FastAPI(title="AuraMail AI Backend")

# Allow CORS for local Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Pydantic Models ---

class EmailSendRequest(BaseModel):
    thread_id: str
    to_addr: str
    subject: str
    draft_text: str

class DraftGenerateRequest(BaseModel):
    # Expects a thread structure as used by draft_machine
    thread: Dict[str, Any]
    prompt: Optional[str] = None # Custom prompt if user typed something in UI

class DraftRefineRequest(BaseModel):
    draft: str
    action: str
    tone_description: Optional[str] = None

# --- Endpoints ---

@app.get("/api/emails")
def get_emails(max_results: int = 15, query: str = "in:inbox"):
    try:
        threads = gmail_engine.fetch_threads(max_results=max_results, query=query)
        
        # Map real Gmail labels to UI categories
        for t in threads:
            labels = t.get("labelIds", [])
            if "STARRED" in labels:
                t["category"] = "Urgent"
            elif "IMPORTANT" in labels:
                t["category"] = "High Priority"
            elif "UNREAD" in labels:
                t["category"] = "Normal"
            else:
                t["category"] = "Low Priority"
                
        return threads
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/draft/generate")
def generate_draft(request: DraftGenerateRequest):
    try:
        # If user provided a prompt, we should somehow inject it. 
        # But for now draft_machine expects a thread.
        # We can append the user's prompt as a pseudo-message in the thread context if needed.
        thread_data = request.thread
        if request.prompt:
            thread_data["messages"].append({
                "from": "User (Instruction)",
                "date": "Now",
                "body": f"Please generate a draft following this specific instruction: {request.prompt}"
            })
            
        result = draft_machine.draft_reply_with_metadata(thread_data)
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/draft/refine")
def refine_draft(request: DraftRefineRequest):
    try:
        refined = draft_machine.refine_draft(
            draft=request.draft,
            action=request.action,
            tone_description=request.tone_description
        )
        return {"draft": refined}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/emails/send")
def send_email(request: EmailSendRequest):
    try:
        result = gmail_engine.send_reply(
            thread_id=request.thread_id,
            draft_text=request.draft_text,
            to_addr=request.to_addr,
            subject=request.subject
        )
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/categories")
def get_categories():
    return [
        {"id": "urgent", "label": "Urgent", "color": "#f87171"},
        {"id": "high", "label": "High Priority", "color": "#fbbf24"},
        {"id": "normal", "label": "Normal", "color": "#9ca3af"},
        {"id": "low", "label": "Low Priority", "color": "#60a5fa"}
    ]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
