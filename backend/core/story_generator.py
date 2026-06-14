from sqlalchemy.orm import Session
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from models.story import Story, StoryNode
from core.prompts import STORY_PROMPT
from core.models import StoryLLMResponse, StoryNodeLLM

load_dotenv()


class StoryGenerator:

    # ──────────────────────────────────────────
    # LLM instance
    # ──────────────────────────────────────────

    @classmethod
    def _get_llm(cls) -> ChatOpenAI:
        return ChatOpenAI(model="gpt-3.5-turbo")

    # ──────────────────────────────────────────
    # Public: generate and persist a full story
    # ──────────────────────────────────────────

    @classmethod
    def generate_story(cls, db: Session, session_id: str, theme: str = "fantasy") -> Story:
        llm = cls._get_llm()
        story_parser = PydanticOutputParser(pydantic_object=StoryLLMResponse)

        prompt = ChatPromptTemplate.from_messages([
            ("system", STORY_PROMPT),
            ("human", f"Generate a story with the theme: {theme}"),
        ]).partial(format_instructions=story_parser.get_format_instructions())

        # Call the LLM
        raw_response = llm.invoke(prompt.invoke({}))

        # FIX: extract text outside of nested if-blocks so it always runs
        response_text = raw_response.content if hasattr(raw_response, "content") else str(raw_response)

        # Parse structured response
        story_structure: StoryLLMResponse = story_parser.parse(response_text)

        # Persist story record
        story_db = Story(title=story_structure.title, session_id=session_id)
        db.add(story_db)
        db.flush()  # get story_db.id without committing yet

        # Normalise root node — can arrive as dict or StoryNodeLLM
        root_node_data = story_structure.rootNode
        if isinstance(root_node_data, dict):
            root_node_data = StoryNodeLLM.model_validate(root_node_data)

        # FIX: process nodes OUTSIDE the isinstance check — always runs now
        cls._process_story_node(db, story_db.id, root_node_data, is_root=True)

        db.commit()
        db.refresh(story_db)
        return story_db

    # ──────────────────────────────────────────
    # Private: recursively persist story nodes
    # ──────────────────────────────────────────

    @classmethod
    def _process_story_node(
        cls,
        db: Session,
        story_id: int,
        node_data: StoryNodeLLM,
        is_root: bool = False,
    ) -> StoryNode:

        # Safely read fields whether node_data is a model or dict
        def get(field: str):
            return getattr(node_data, field) if hasattr(node_data, field) else node_data[field]

        node = StoryNode(
            story_id=story_id,
            content=get("content"),
            is_root=is_root,
            is_ending=get("isEnding"),
            is_winning=get("isWinning"),
            options=[],
        )
        db.add(node)
        db.flush()  # get node.id for children

        # Recursively process child nodes (only if not an ending)
        if not node.is_ending:
            options_data = get("options") if (hasattr(node_data, "options") or "options" in node_data) else []
            options_list = []

            for option_data in options_data:
                next_node = option_data.nextNode if hasattr(option_data, "nextNode") else option_data["nextNode"]

                # Normalise child node
                if isinstance(next_node, dict):
                    next_node = StoryNodeLLM.model_validate(next_node)

                child_node = cls._process_story_node(db, story_id, next_node, is_root=False)

                option_text = option_data.text if hasattr(option_data, "text") else option_data["text"]
                options_list.append({
                    "text": option_text,
                    "node_id": child_node.id,
                })

            node.options = options_list
            db.flush()

        return node
