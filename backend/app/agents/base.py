"""
Base agent class.

All pipeline agents inherit from this base, which provides
common functionality: logging, error handling, state updates.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any

from app.agents.state import PipelineState, PipelineStep
from app.logging_config import get_logger

logger = get_logger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all pipeline agents.

    Each agent:
    - Has a single clear responsibility
    - Reads from and writes to PipelineState
    - Calls tools (doesn't do raw generation)
    - Handles its own errors gracefully
    """

    name: str = "base_agent"
    step: PipelineStep = PipelineStep.INTAKE

    async def run(self, state: PipelineState) -> PipelineState:
        """
        Execute the agent with error handling and state tracking.

        Args:
            state: Current pipeline state.

        Returns:
            Updated pipeline state.
        """
        logger.info(f"Agent starting", agent=self.name, job_id=state.job_id)
        state.current_step = self.step

        try:
            state = await self.process(state)
            state.steps_completed.append(self.name)
            logger.info(f"Agent completed", agent=self.name, job_id=state.job_id)

        except Exception as e:
            error_msg = f"{self.name} failed: {str(e)}"
            logger.error(error_msg, agent=self.name, job_id=state.job_id, exc_info=True)
            state.add_error(self.name, error_msg, recoverable=True)

            # Check if we should retry
            if state.retry_count < state.max_retries:
                state.retry_count += 1
                logger.info(
                    f"Retrying agent",
                    agent=self.name,
                    retry=state.retry_count,
                    max_retries=state.max_retries,
                )
                try:
                    state = await self.process(state)
                    state.steps_completed.append(self.name)
                except Exception as retry_error:
                    state.add_error(self.name, f"Retry failed: {str(retry_error)}", recoverable=False)
                    state = await self.fallback(state)
            else:
                state = await self.fallback(state)

        return state

    @abstractmethod
    async def process(self, state: PipelineState) -> PipelineState:
        """
        Main processing logic. Override in subclasses.

        Args:
            state: Current pipeline state.

        Returns:
            Updated pipeline state.
        """
        raise NotImplementedError

    async def fallback(self, state: PipelineState) -> PipelineState:
        """
        Fallback logic when processing fails after retries.

        Default: log and continue. Override for custom fallback behavior.
        """
        logger.warning(f"Agent using fallback", agent=self.name, job_id=state.job_id)
        return state
