
import logging
import httpx
from typing import TypedDict

from langgraph.graph import StateGraph, END, START
from langsmith import traceable

from app.config import Config
from app.retry import with_retry

logger = logging.getLogger(__name__)


# 1. SHARED RESEARCH STATE

class ResearchState(TypedDict):
    topic: str
    session_id: str
    session_history: list[dict]
    ltm_context: str

    search_results: list[str]
    report: str

    verified: bool
    critic_feedback: str

    error: str
    iterations: int


# 2. TENSORZERO LLM CLIENT

async def _tz_call(
    config: Config,
    function_name: str,
    message: str,
) -> str:

    return await with_retry(
        lambda: _tz_call_once(config, function_name, message),
        max_retries=config.llm_max_retries,
        delay=config.llm_retry_delay,
    )


async def _tz_call_once(
    config: Config,
    function_name: str,
    message: str,
) -> str:

    async with httpx.AsyncClient(timeout=120) as client:

        response = await client.post(
            f"{config.tensorzero_url}/inference",
            json={
                "function_name": function_name,
                "input": {
                    "messages": [
                        {
                            "role": "user",
                            "content": message,
                        }
                    ]
                },
            },
        )

        response.raise_for_status()

        return response.json()["content"][0]["text"]


# 3. RESEARCH AGENT

class ResearchAgent:
    """
    Researches the topic and gathers relevant findings.

    Uses session history to understand user intent.
    Uses critic feedback during research retries.
    """

    def __init__(self, config: Config):
        self.config = config

    @traceable(run_type="tool", name="agent:research")
    async def run(
        self,
        topic: str,
        session_history: list[dict],
        previous_findings: list[str],
        critic_feedback: str,
    ) -> str:

        logger.info(f"ResearchAgent: researching '{topic}'")

        history_context = ""

        if session_history:
            recent = session_history[-4:]

            history_context = (
                "\n\nPrevious conversation context:\n"
                + "\n".join(
                    f"{m['role'].upper()}: {m['content']}"
                    for m in recent
                )
            )

        previous_context = ""

        if previous_findings:
            previous_context = (
                "\n\nPrevious research findings:\n"
                + "\n\n".join(previous_findings)
            )

        feedback_context = ""

        if critic_feedback:
            feedback_context = (
                "\n\nVerification feedback. Address these issues "
                "and gather additional relevant information:\n"
                f"{critic_feedback}"
            )

        prompt = (
            "You are an expert AI research specialist.\n\n"
            f"Research topic: {topic}\n\n"
            "Find 5 important facts, developments, technical details, "
            "and relevant evidence about this topic.\n"
            "Prioritize accuracy, relevance, and specific information.\n"
            "Clearly distinguish established facts from uncertain claims.\n"
            "Include source information when available.\n"
            f"{history_context}"
            f"{previous_context}"
            f"{feedback_context}"
        )

        return await _tz_call(
            self.config,
            "research_summarize",
            prompt,
        )


# 4. REPORT AGENT

class ReportAgent:
    """
    Combines summarization and report writing.

    Generates structured reports using:
    - Current research findings
    - Long-term memory context
    - Verification feedback
    """

    def __init__(self, config: Config):
        self.config = config

    @traceable(run_type="tool", name="agent:report")
    async def run(
        self,
        topic: str,
        search_results: list[str],
        ltm_context: str,
        critic_feedback: str,
    ) -> str:

        logger.info("ReportAgent: summarizing and writing report")

        combined_findings = "\n\n".join(search_results)

        ltm_section = ""

        if ltm_context:
            ltm_section = (
                "\n\nPREVIOUS RESEARCH CONTEXT:\n"
                "Use this information as reference. "
                "Build upon previous findings and identify "
                "outdated or changed information.\n"
                f"{ltm_context[:2000]}"
            )

        feedback_section = ""

        if critic_feedback:
            feedback_section = (
                "\n\nVERIFICATION FEEDBACK:\n"
                "Address the following issues in the revised report. "
                "Do not ignore identified problems.\n"
                f"{critic_feedback}"
            )

        prompt = (
            "You are an expert research analyst and technical writer.\n\n"
            f"Research topic: {topic}\n\n"
            "First, analyze and summarize the research findings. "
            "Remove repetition and organize related information.\n\n"
            "Then generate a comprehensive, well-structured research report.\n\n"
            "Use the following structure:\n"
            "1. Executive Summary\n"
            "2. Key Findings\n"
            "3. Detailed Analysis\n"
            "4. Technical Insights (where applicable)\n"
            "5. Conclusion\n"
            "6. References and Sources (when available)\n\n"
            "Do not invent facts, statistics, or references. "
            "Clearly mention limitations when information is insufficient.\n\n"
            f"Research findings:\n{combined_findings}"
            f"{ltm_section}"
            f"{feedback_section}"
        )

        return await _tz_call(
            self.config,
            "report_write",
            prompt,
        )


# 5. VERIFICATION AGENT

class VerificationAgent:
    """
    Independently reviews the generated research report.

    Returns PASS or REVISE with actionable feedback.
    """

    def __init__(self, config: Config):
        self.config = config

    @traceable(run_type="tool", name="agent:verification")
    async def run(self, report: str) -> tuple[bool, str]:

        logger.info("VerificationAgent: checking report")

        check = await _tz_call(
            self.config,
            "research_summarize",
            (
                "You are an independent research quality reviewer.\n\n"
                "Evaluate the report for:\n"
                "1. Factual consistency.\n"
                "2. Logical coherence.\n"
                "3. Relevance to the research topic.\n"
                "4. Unsupported claims and invented references.\n"
                "5. Missing important information.\n"
                "6. Contradictions and repetition.\n\n"
                "Do not claim that facts or sources are verified "
                "unless supporting evidence is actually available.\n\n"
                "Respond in exactly this format:\n\n"
                "PASS\n"
                "or\n"
                "REVISE: [Explain the specific problems and "
                "what needs improvement]\n\n"
                f"REPORT:\n{report[:self.config.agent_report_truncate]}"
            ),
        )

        result = check.strip()

        if result.upper().startswith("PASS"):
            return True, ""

        if result.upper().startswith("REVISE"):
            return False, result

        # Treat ambiguous responses as failed verification.
        return False, (
            "REVISE: Verification response was unclear. "
            f"Reviewer response: {result[:1000]}"
        )


# 6. LANGGRAPH ORCHESTRATOR

class OrchestratorAgent:
    """
    Coordinates the three specialized agents.

    Workflow:
        Research -> Report -> Verification

    If verification fails:
        Verification -> Research -> Report -> Verification

    Stops after agent_max_iterations.
    """

    def __init__(self, config: Config):

        self.config = config

        self.research_agent = ResearchAgent(config)
        self.report_agent = ReportAgent(config)
        self.verification_agent = VerificationAgent(config)

    @traceable(run_type="chain", name="orchestrator:research")
    async def research_node(self, state: ResearchState) -> dict:

        result = await self.research_agent.run(
            topic=state["topic"],
            session_history=state.get("session_history", []),
            previous_findings=state.get("search_results", []),
            critic_feedback=state.get("critic_feedback", ""),
        )

        return {
            "search_results": [result],
        }

    @traceable(run_type="chain", name="orchestrator:report")
    async def report_node(self, state: ResearchState) -> dict:

        report = await self.report_agent.run(
            topic=state["topic"],
            search_results=state.get("search_results", []),
            ltm_context=state.get("ltm_context", ""),
            critic_feedback=state.get("critic_feedback", ""),
        )

        return {
            "report": report,
            "iterations": state.get("iterations", 0) + 1,
        }

    @traceable(run_type="chain", name="orchestrator:verification")
    async def verification_node(self, state: ResearchState) -> dict:

        verified, feedback = await self.verification_agent.run(
            state["report"]
        )

        logger.info(
            f"Verification result: {'PASS' if verified else 'REVISE'}"
        )

        return {
            "verified": verified,
            "critic_feedback": feedback,
        }

    def route(self, state: ResearchState) -> str:

        if state["verified"]:
            logger.info("Report approved. Workflow completed.")
            return END

        if state.get("iterations", 0) < self.config.agent_max_iterations:

            logger.info(
                f"Report rejected. Starting revision cycle "
                f"{state['iterations']}"
            )

            return "research"

        logger.warning(
            "Maximum iterations reached. Returning latest report."
        )

        return END


# ==========================================
# 7. BUILD LANGGRAPH WORKFLOW
# ==========================================

def build_graph(config: Config):

    orchestrator = OrchestratorAgent(config)

    workflow = StateGraph(ResearchState)

    # Register three agents
    workflow.add_node(
        "research",
        orchestrator.research_node,
    )

    workflow.add_node(
        "report",
        orchestrator.report_node,
    )

    workflow.add_node(
        "verification",
        orchestrator.verification_node,
    )

    # Main workflow
    workflow.add_edge(START, "research")
    workflow.add_edge("research", "report")
    workflow.add_edge("report", "verification")

    # Conditional retry
    workflow.add_conditional_edges(
        "verification",
        orchestrator.route,
        {
            "research": "research",
            END: END,
        },
    )

    return workflow.compile()
