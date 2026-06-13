import uuid
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Cookie, Response, BackgroundTasks
from sqlalchemy.orm import Session

from db.database import get_db, SessionLocal
from models.story import Story, StoryNode
from models.job import StoryJob
from schemas.story import (
    CompleteStoryResponse,
    CompleteStoryNodeResponse,
    CreateStoryRequest,
)
from schemas.job import StoryJobResponse
from core.story_generator import StoryGenerator


# ✅ FIXED: Router prefix changed from "/story" to "/stories" to match frontend calls
router = APIRouter(prefix="/stories", tags=["stories"])


# ──────────────────────────────────────────────
# Helper: session cookie
# ──────────────────────────────────────────────

def get_session_id(session_id: Optional[str] = Cookie(default=None)) -> str:
    """Get or create a session ID from cookies"""
    if session_id is None:
        session_id = str(uuid.uuid4())
    return session_id


# ──────────────────────────────────────────────
# POST /stories/create
# ──────────────────────────────────────────────

@router.post("/create", response_model=StoryJobResponse)
def create_story(
    request: CreateStoryRequest,
    background_tasks: BackgroundTasks,
    response: Response,
    session_id: str = Depends(get_session_id),
    db: Session = Depends(get_db),
):
    """
    Create a new story generation job.
    
    - **theme**: The theme for the story (e.g., "pirates", "space", "medieval")
    
    Returns a job with status "pending" and starts background story generation.
    """
    response.set_cookie(key="session_id", value=session_id, httponly=True)

    job_id = str(uuid.uuid4())

    job = StoryJob(
        job_id=job_id,
        session_id=session_id,
        status="pending",
        theme=request.theme,
    )
    db.add(job)
    db.commit()

    # Start background task to generate story
    background_tasks.add_task(generate_story_task, job_id, request.theme, session_id)

    return job


# ──────────────────────────────────────────────
# Background task: generate story
# ──────────────────────────────────────────────

def generate_story_task(job_id: str, theme: str, session_id: str) -> None:
    """Background task to generate a story asynchronously"""
    db = SessionLocal()
    try:
        job = db.query(StoryJob).filter(StoryJob.job_id == job_id).first()
        if not job:
            return

        # Mark as in-progress
        job.status = "processing"
        db.commit()

        # Generate and save story
        story = StoryGenerator.generate_story(db, session_id, theme)

        # Mark as completed
        job.story_id = story.id
        job.status = "completed"
        job.completed_at = datetime.now()
        db.commit()

    except Exception as e:
        # Mark as failed
        db.rollback()
        job = db.query(StoryJob).filter(StoryJob.job_id == job_id).first()
        if job:
            job.status = "failed"
            job.story_id = None
            job.completed_at = datetime.now()
            job.error = str(e)
            db.commit()

    finally:
        db.close()


# ──────────────────────────────────────────────
# GET /stories/status/{job_id}
# ──────────────────────────────────────────────

@router.get("/status/{job_id}", response_model=StoryJobResponse)
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Get the status of a story generation job.
    
    Returns the job details including status ("pending", "processing", "completed", "failed")
    """
    job = db.query(StoryJob).filter(StoryJob.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


# ──────────────────────────────────────────────
# GET /stories/{story_id}/complete
# ──────────────────────────────────────────────

@router.get("/{story_id}/complete", response_model=CompleteStoryResponse)
def get_complete_story(story_id: int, db: Session = Depends(get_db)):
    """
    Get the complete story tree with all nodes and options.
    
    Returns the full story structure starting from the root node.
    """
    story = db.query(Story).filter(Story.id == story_id).first()
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    return build_complete_story_tree(db, story)


# ──────────────────────────────────────────────
# Helper: build full story tree
# ──────────────────────────────────────────────

def build_complete_story_tree(db: Session, story: Story) -> CompleteStoryResponse:
    """
    Build the complete story tree with all nodes and their relationships.
    """
    # ✅ FIXED: Was `.all` (missing parentheses) — now `.all()`
    nodes = db.query(StoryNode).filter(StoryNode.story_id == story.id).all()

    if not nodes:
        raise HTTPException(status_code=404, detail="Story nodes not found")

    # Build node dict
    node_dict: dict[int, CompleteStoryNodeResponse] = {}
    for node in nodes:
        node_dict[node.id] = CompleteStoryNodeResponse(
            id=node.id,
            content=node.content,
            is_ending=node.is_ending,
            is_winning_ending=node.is_winning,  # ✅ FIXED: correct schema field name
            options=node.options or [],
        )

    # Find root node
    root_node = next(
        (node for node in nodes if node.is_root),
        None,
    )
    if not root_node:
        raise HTTPException(status_code=404, detail="Root node not found")

    return CompleteStoryResponse(
        id=story.id,
        title=story.title,
        session_id=story.session_id,
        created_at=story.created_at,
        root_nodes=node_dict[root_node.id],  # ✅ FIXED: correct schema field name
        all_nodes=node_dict,  # ✅ FIXED: correct schema field name
    )