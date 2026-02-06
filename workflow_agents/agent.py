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

