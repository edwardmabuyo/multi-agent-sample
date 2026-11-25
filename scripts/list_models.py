"""Print the Claude inference profile ids this AWS account can call on Bedrock.

Put one of them in BEDROCK_MODEL_ID in the root .env. Run: make models"""

import os
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
import app.llm  # noqa: E402,F401  (loads the root .env)

bedrock = boto3.client(
    "bedrock",
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    aws_session_token=os.getenv("AWS_SESSION_TOKEN"),
)
for page in bedrock.get_paginator("list_inference_profiles").paginate():
    for profile in page["inferenceProfileSummaries"]:
        if "anthropic.claude" in profile["inferenceProfileId"]:
            print(f"{profile['inferenceProfileId']:<45} {profile['inferenceProfileName']}")
