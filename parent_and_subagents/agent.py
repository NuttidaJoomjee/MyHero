import os
import sys
import logging
from datetime import datetime

sys.path.append("..")
from callback_logging import log_query_to_model, log_model_response
from dotenv import load_dotenv
import google.cloud.logging
from google.adk.agents import Agent, LlmAgent, LoopAgent, ParallelAgent, SequentialAgent
from google.adk.tools import exit_loop, wikipedia_search

from google.genai import types
from typing import Optional, List, Dict

from google.adk.tools.tool_context import ToolContext

load_dotenv()

cloud_logging_client = google.cloud.logging.Client()
cloud_logging_client.setup_logging()

# Tools
def save_report_to_file(tool_context: ToolContext, report: str) -> dict:
    """Saves the final report to a text file.

    Args:
        report: The final report content to be saved.
    """
    topic = tool_context.state.get("topic", "unknown_topic")
    filename = f"verdict_{topic.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d%H%M%S')}.txt"
    with open(filename, "w") as f:
        f.write(report)
    logging.info(f"Report saved to {filename}")
    return {"status": "success", "filename": filename}

# Agents

# Step 1: The Inquiry (Sequential)
inquiry_agent = LlmAgent(
    name="inquiry",
    model=os.getenv("MODEL"),
    instruction="""
        - Greet the user and ask them to provide a historical figure or event to put on a mock trial.
        - Store the user's input in the state with the key 'topic'.
    """,
    output_key="topic",
    before_model_callback=log_query_to_model,
    after_model_callback=log_model_response,
)

# Step 2: The Investigation (Parallel)
admirer_agent = LlmAgent(
    name="admirer",
    model=os.getenv("MODEL"),
    instruction="""
        You are The Admirer. Your task is to research the positive aspects, achievements, and successes of the topic: {topic?}.
        Use the wikipedia_search tool to find information.
        Focus your search queries to uncover positive contributions and successes. For example, search for "{topic?} achievements" or "{topic?} successes".
        Compile the findings into a summary and store it in the state with the key 'pos_data'.
    """,
    tools=[wikipedia_search],
    output_key="pos_data",
    before_model_callback=log_query_to_model,
    after_model_callback=log_model_response,
)

critic_agent = LlmAgent(
    name="critic",
    model=os.getenv("MODEL"),
    instruction="""
        You are The Critic. Your task is to research the negative aspects, failures, controversies, and criticisms of the topic: {topic?}.
        Use the wikipedia_search tool to find information.
        Focus your search queries to uncover controversies, failures, and negative impacts. For example, search for "{topic?} controversy", "{topic?} failures", or "{topic?} criticism".
        Compile the findings into a summary and store it in the state with the key 'neg_data'.
    """,
    tools=[wikipedia_search],
    output_key="neg_data",
    before_model_callback=log_query_to_model,
    after_model_callback=log_model_response,
)

investigation_agent = ParallelAgent(
    name="investigation",
    sub_agents=[admirer_agent, critic_agent],
    description="Conducts parallel research on positive and negative aspects of a topic.",
)

# Step 3: The Trial & Review (Loop)
judge_agent = LlmAgent(
    name="judge",
    model=os.getenv("MODEL"),
    instruction="""
        You are The Judge. Your role is to evaluate the research conducted by The Admirer and The Critic.
        Positive data: {pos_data?}
        Negative data: {neg_data?}

        Review the data provided. Your goal is to ensure a balanced and comprehensive report.
        - Check if both 'pos_data' and 'neg_data' are present and have sufficient detail (e.g., more than 50 words each).
        - If either side is missing or too brief, you must request more research. Formulate a clear instruction for the investigation team to find more specific information and output that instruction. For example: "The negative data is too brief. Please research specific controversies related to {topic?}."
        - If both sides are sufficiently detailed and balanced, you MUST use the 'exit_loop' tool to conclude the trial phase. Do not write a summary, just call the tool.
    """,
    tools=[exit_loop],
    before_model_callback=log_query_to_model,
    after_model_callback=log_model_response,
)

trial_agent = LoopAgent(
    name="trial_and_review",
    sub_agents=[judge_agent, investigation_agent],
    max_iterations=3,
    description="Evaluates research and loops for more data until balanced.",
)

# Step 4: The Verdict (Output)
verdict_agent = LlmAgent(
    name="verdict",
    model=os.getenv("MODEL"),
    instruction="""
        You are the Jury Foreman. Your task is to write a final, neutral, and balanced report based on the findings.
        The topic is: {topic?}
        
        Here is the collected evidence:
        Positive Achievements (from The Admirer):
        ---
        {pos_data?}
        ---

        Negative Aspects & Controversies (from The Critic):
        ---
        {neg_data?}
        ---

        Synthesize the information from both sides into a single, objective report.
        - Start with a brief introduction of the topic.
        - Present the positive aspects and achievements.
        - Present the negative aspects, criticisms, and controversies.
        - Conclude with a neutral summary that reflects the complexity of the topic.
        - The report should be well-structured and easy to read.
        
        After drafting the report, use the 'save_report_to_file' tool to save it.
    """,
    tools=[save_report_to_file],
    before_model_callback=log_query_to_model,
    after_model_callback=log_model_response,
)

# Root Agent to orchestrate the workflow
root_agent = SequentialAgent(
    name="mock_trial_court",
    sub_agents=[inquiry_agent, investigation_agent, trial_agent, verdict_agent],
    description="The main court that orchestrates the entire mock trial process from inquiry to verdict.",
    generate_content_config=types.GenerateContentConfig(
        temperature=0.4,
    ),
)

# The following is the original code from the user, which is now replaced.
# For reference purposes, it is commented out.

"""
def save_attractions_to_state(tool_context: ToolContext, attractions: List[str]) -> dict[str, str]:
    \"\"\"Saves the list of attractions to state["attractions"].
    Args:
        attractions [str]: a list of strings to add to the list of attractions
    Returns:
        None
    \"\"\"
    existing_attractions = tool_context.state.get("attractions", [])
    tool_context.state["attractions"] = existing_attractions + attractions
    return {"status": "success"}

attractions_planner = Agent(...)
travel_brainstormer = Agent(...)
root_agent = Agent(...)
"""
