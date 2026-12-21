"""Add phone tools to a Foundry voice agent and save a new version.

Run in Azure Cloud Shell (or anywhere `az login` works):

    export PROJECT_ENDPOINT="https://<resource>.services.ai.azure.com/api/projects/<project>"
    export AGENT_NAME="ep09-support-line"
    export TRANSFER_NUMBER="+15555550100"   # E.164 number of the person who takes transfers
    python3 add_phone_tools.py

It reads the agent's latest version, adds collect_dtmf, transfer and end_conversation,
turns on conversation storage (store: true), and saves the result as a new version.
"""
import json
import os
import subprocess
import tempfile

EP = os.environ["PROJECT_ENDPOINT"].rstrip("/")
AGENT = os.environ.get("AGENT_NAME", "ep09-support-line")
TRANSFER_NUMBER = os.environ["TRANSFER_NUMBER"]
URL = f"{EP}/agents/{AGENT}/versions?api-version=v1"


def az_rest(method, url, body=None):
    cmd = ["az", "rest", "--method", method, "--url", url, "--resource", "https://ai.azure.com"]
    if body is not None:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(body, f)
        cmd += ["--body", f"@{f.name}", "--headers", "Content-Type=application/json"]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    return json.loads(out) if out.strip() else {}


# 1. Read the latest version of the agent
versions = az_rest("get", URL)
items = versions.get("data", versions if isinstance(versions, list) else [])
latest = max(items, key=lambda v: int(v.get("version", 0)))
definition = latest["definition"]
print(f"Read {AGENT} version {latest.get('version')}")

# 2. Add the phone tools (keep any tools that are already there)
phone_tools = [
    {"type": "system", "name": "end_conversation"},
    {"type": "system", "name": "collect_dtmf", "timeout_seconds": 90},
    {
        "type": "system",
        "name": "transfer",
        "timeout_seconds": 60,
        "targets": [
            {
                "name": "engineer",
                "description": "A human support engineer, for urgent issues or when the caller asks for a person.",
                "destinations": [{"type": "phone_number", "value": TRANSFER_NUMBER}],
                "routing": {"strategy": "sequential", "ring_timeout_seconds": 25},
            }
        ],
    },
]
names = {t["name"] for t in phone_tools}
tools = [t for t in definition.get("tools", []) if t.get("name") not in names]
definition["tools"] = tools + phone_tools
definition["tool_choice"] = "auto"
definition["store"] = True  # keeps transcripts and audio for call replay

# 3. Save as a new version
created = az_rest("post", URL, {"definition": definition})
print(f"Saved {AGENT} version {created.get('version')}")
