from typing import List, Optional, Dict
from datetime import datetime
from pydantic import BaseModel


class StoryOptionsSchema(BaseModel):
    """Options available at a story node"""
    title: str
    node_id: Optional[int] = None


class StoryNodeBase(BaseModel):
    """Base schema for story nodes"""
    content: str
    is_ending: bool = False
    is_winning_ending: bool = False


class CompleteStoryNodeResponse(StoryNodeBase):
    """Full story node response with ID and options"""
    id: int
    options: List[StoryOptionsSchema] = []

    class Config:
        from_attributes = True


class StoryBase(BaseModel):
    """Base schema for stories"""
    title: Optional[str] = None  # ✅ FIXED: Made optional
    session_id: Optional[int] = None

    class Config:
        from_attributes = True


class CreateStoryRequest(BaseModel):
    """Request schema for creating a new story - only requires theme"""
    theme: str
    
    class Config:
        from_attributes = True


class CompleteStoryNodeRequest(BaseModel):
    """Request schema for getting a complete story node"""
    node_id: int
    story_id: int


class CompleteStoryResponse(StoryBase):
    """Full story response with all nodes"""
    id: int
    created_at: datetime
    root_nodes: CompleteStoryNodeResponse
    all_nodes: Dict[int, CompleteStoryNodeResponse]

    class Config:
        from_attributes = True