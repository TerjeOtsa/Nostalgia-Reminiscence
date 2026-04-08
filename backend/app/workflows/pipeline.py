"""
Main processing pipeline using LangGraph.

Defines the full workflow:
Upload → Analysis → Restoration → Enhancement → Story → Video → QA → Album → Delivery

Features:
- State tracking at each step
- Retry logic with fallbacks
- Conditional branching (skip video if generation fails)
- Graceful degradation
"""

from typing import TypedDict, Any, Dict, List, Optional, Callable
from langgraph.graph import StateGraph, END

from app.agents.state import PipelineState, PipelineStep, ImageState
from app.agents.intake_agent import IntakeAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.restoration_agent import RestorationAgent
from app.agents.enhancement_agent import EnhancementAgent
from app.agents.story_agent import StoryAgent
from app.agents.video_agent import VideoAgent
from app.agents.qa_agent import QAAgent
from app.agents.album_agent import AlbumAgent
from app.agents.delivery_agent import DeliveryAgent
from app.logging_config import get_logger

logger = get_logger(__name__)


# LangGraph requires TypedDict for state
class GraphState(TypedDict):
    """LangGraph state wrapper."""
    pipeline_state: PipelineState


# Instantiate agents
intake_agent = IntakeAgent()
analysis_agent = AnalysisAgent()
restoration_agent = RestorationAgent()
enhancement_agent = EnhancementAgent()
story_agent = StoryAgent()
video_agent = VideoAgent()
qa_agent = QAAgent()
album_agent = AlbumAgent()
delivery_agent = DeliveryAgent()


# ---------------------------------------------------------------------------
# Node functions (LangGraph nodes wrap agent execution)
# ---------------------------------------------------------------------------

async def intake_node(state: GraphState) -> GraphState:
    """Run intake agent."""
    state["pipeline_state"] = await intake_agent.run(state["pipeline_state"])
    return state


async def analysis_node(state: GraphState) -> GraphState:
    """Run analysis agent."""
    state["pipeline_state"] = await analysis_agent.run(state["pipeline_state"])
    return state


async def restoration_node(state: GraphState) -> GraphState:
    """Run restoration agent."""
    state["pipeline_state"] = await restoration_agent.run(state["pipeline_state"])
    return state


async def enhancement_node(state: GraphState) -> GraphState:
    """Run enhancement agent."""
    state["pipeline_state"] = await enhancement_agent.run(state["pipeline_state"])
    return state


async def story_node(state: GraphState) -> GraphState:
    """Run story agent."""
    state["pipeline_state"] = await story_agent.run(state["pipeline_state"])
    return state


async def video_node(state: GraphState) -> GraphState:
    """Run video agent."""
    state["pipeline_state"] = await video_agent.run(state["pipeline_state"])
    return state


async def qa_node(state: GraphState) -> GraphState:
    """Run QA agent."""
    state["pipeline_state"] = await qa_agent.run(state["pipeline_state"])
    return state


async def album_node(state: GraphState) -> GraphState:
    """Run album agent."""
    state["pipeline_state"] = await album_agent.run(state["pipeline_state"])
    return state


async def delivery_node(state: GraphState) -> GraphState:
    """Run delivery agent."""
    state["pipeline_state"] = await delivery_agent.run(state["pipeline_state"])
    return state


# ---------------------------------------------------------------------------
# Conditional edge functions
# ---------------------------------------------------------------------------

def should_continue_after_intake(state: GraphState) -> str:
    """Check if intake produced valid images."""
    ps = state["pipeline_state"]
    if ps.total_images == 0:
        logger.error("No valid images after intake", job_id=ps.job_id)
        return "fail"
    return "continue"


def should_generate_video(state: GraphState) -> str:
    """Decide whether to generate video based on processed images."""
    ps = state["pipeline_state"]
    processed = sum(1 for img in ps.images if img.enhanced_path or img.restored_path)
    if processed >= 1:
        return "generate_video"
    return "skip_video"


def should_continue_after_qa(state: GraphState) -> str:
    """Check QA results to decide if we can proceed."""
    ps = state["pipeline_state"]
    # Check for critical errors
    critical_errors = [e for e in ps.errors if not e.get("recoverable", True)]
    if critical_errors:
        logger.warning("QA found critical errors, proceeding with degraded output")
    return "continue"


# ---------------------------------------------------------------------------
# Build the LangGraph pipeline
# ---------------------------------------------------------------------------

def build_pipeline() -> StateGraph:
    """
    Build and return the LangGraph processing pipeline.

    Pipeline flow:
    intake → analysis → restoration → enhancement → story
      → (video if enough images) → qa → album → delivery
    """
    workflow = StateGraph(GraphState)

    # Add nodes
    workflow.add_node("intake", intake_node)
    workflow.add_node("analysis", analysis_node)
    workflow.add_node("restoration", restoration_node)
    workflow.add_node("enhancement", enhancement_node)
    workflow.add_node("story", story_node)
    workflow.add_node("video", video_node)
    workflow.add_node("qa", qa_node)
    workflow.add_node("album", album_node)
    workflow.add_node("delivery", delivery_node)

    # Set entry point
    workflow.set_entry_point("intake")

    # Add edges with conditions
    workflow.add_conditional_edges(
        "intake",
        should_continue_after_intake,
        {
            "continue": "analysis",
            "fail": END,
        },
    )

    workflow.add_edge("analysis", "restoration")
    workflow.add_edge("restoration", "enhancement")
    workflow.add_edge("enhancement", "story")

    # Conditional: generate video if we have enough images
    workflow.add_conditional_edges(
        "story",
        should_generate_video,
        {
            "generate_video": "video",
            "skip_video": "qa",
        },
    )

    workflow.add_edge("video", "qa")

    workflow.add_conditional_edges(
        "qa",
        should_continue_after_qa,
        {
            "continue": "album",
        },
    )

    workflow.add_edge("album", "delivery")
    workflow.add_edge("delivery", END)

    return workflow


def get_compiled_pipeline():
    """Get the compiled LangGraph pipeline ready for execution."""
    workflow = build_pipeline()
    return workflow.compile()


async def run_pipeline(
    job_id: str,
    user_id: str,
    user_email: str,
    images: List[Dict[str, Any]],
    on_state_update: Optional[Callable[[PipelineState], None]] = None,
) -> PipelineState:
    """
    Execute the full processing pipeline for a job.

    Args:
        job_id: Database job ID.
        user_id: User ID.
        user_email: User email for delivery.
        images: List of image dicts with 'id', 'filename', 'original_path'.

    Returns:
        Final PipelineState with all results.
    """
    logger.info("Starting pipeline", job_id=job_id, image_count=len(images))

    # Initialize state
    image_states = [
        ImageState(
            id=img["id"],
            filename=img["filename"],
            original_path=img["original_path"],
        )
        for img in images
    ]

    initial_state = PipelineState(
        job_id=job_id,
        user_id=user_id,
        user_email=user_email,
        images=image_states,
        total_images=len(image_states),
    )

    graph_state: GraphState = {"pipeline_state": initial_state}

    # Run the pipeline
    pipeline = get_compiled_pipeline()

    try:
        final_state = initial_state

        async for result in pipeline.astream(graph_state, stream_mode="values"):
            final_state = result["pipeline_state"]
            if on_state_update is not None:
                on_state_update(final_state)

        logger.info(
            "Pipeline completed",
            job_id=job_id,
            status=final_state.current_step.value,
            errors=len(final_state.errors),
        )

        return final_state

    except Exception as e:
        logger.error("Pipeline execution failed", job_id=job_id, error=str(e))
        initial_state.current_step = PipelineStep.FAILED
        initial_state.add_error("pipeline", str(e), recoverable=False)
        initial_state.output = {
            "images": [],
            "videos": [],
            "album": {},
            "status": "failed",
        }
        return initial_state
