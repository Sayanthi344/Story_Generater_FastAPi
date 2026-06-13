from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field

class StoryOptionaLLM(BaseModel):
      text:str = Field(description="the text of thr option show to the user")
      nextNode:Dict[str,Any] = Field(description="the next node content and its option")

class StoryNodeLLM(BaseModel):
      content:str = Field(description="the content of the story node")
      isEnding:bool = Field(description="whether this node is an ending or not")
      isWinningEnding:bool = Field(description="whether this node is a winning ending or not")
      options:Optional[List[StoryOptionaLLM]] = Field(default=None, description="the options available at this node")

class StoryLLMResponse(BaseModel):
      title:str = Field(description="the title of the story")
      rootNode:StoryNodeLLM = Field(description="the root node of the story")