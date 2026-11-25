"""The one chat model every agent shares: Claude on AWS Bedrock, configured from the root .env."""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_aws import ChatBedrockConverse

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

# A cross-region inference profile id. List the ones your account can call with `make models`.
DEFAULT_MODEL_ID = "global.anthropic.claude-opus-5-5"


def bedrock_model() -> ChatBedrockConverse:
    """Build the Bedrock chat model from the .env credentials (temporary ones need the session token)."""
    return ChatBedrockConverse(
        model=os.getenv("BEDROCK_MODEL_ID") or DEFAULT_MODEL_ID,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        aws_session_token=os.getenv("AWS_SESSION_TOKEN"),
    )
