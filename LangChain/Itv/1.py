import json
import subprocess
from pathlib import Path
from openai import OpenAI

client = OpenAI()
WORKSPACE = Path(".").resolve()

# --- 1. Define Sandbox-Safe Tools ---
def safe_path(filepath: str) -> Path:
    target = (WORKSPACE / filepath).resolve()
    if not str(target).startswith(str(WORKSPACE)):
        raise ValueError("Access denied: path escapes workspace.")
    return target

def read_file(filepath: str) -> str:
    path = safe_path(filepath)
    return path.read_text() if path.exists() else f"Error: {filepath} not found."

def write_file(filepath: str, content: str) -> str:
    path = safe_path(filepath)
    path.write_text(content)
    return f"Successfully wrote to {filepath}."

def run_tests() -> str:
    result = subprocess.run(
        ["pytest", "-q"],
        cwd=WORKSPACE,
        capture_output=True,
        text=True,
        timeout=15
    )
    return f"EXIT_CODE: {result.returncode}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"

TOOL_REGISTRY = {
    "read_file": lambda args: read_file(args["filepath"]),
    "write_file": lambda args: write_file(args["filepath"], args["content"]),
    "run_tests": lambda args: run_tests(),
}

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file in the repository.",
            "parameters": {
                "type": "object",
                "properties": {"filepath": {"type": "string"}},
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Overwrite a file with updated code.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_tests",
            "description": "Run pytest and return exit code and output.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

# --- 2. Run the Agent Loop ---
def run_coding_agent(goal: str, max_steps: int = 8):
    messages = [
        {
            "role": "system",
            "content": (
                "You are an autonomous coding agent. Inspect the files, run tests to see "
                "what fails, fix the implementation (do not alter tests unless instructed), "
                "and re-run tests until EXIT_CODE is 0."
            ),
        },
        {"role": "user", "content": goal},
    ]

    for step in range(1, max_steps + 1):
        print(f"\n--- Step {step} ---")
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=TOOLS_SCHEMA,
        )
        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            print("Agent finished:", msg.content)
            break

        for tool_call in msg.tool_calls:
            fn_name = tool_call.function.name
            fn_args = json.loads(tool_call.function.arguments)
            print(f"Calling {fn_name}({list(fn_args.keys())})")

            output = TOOL_REGISTRY[fn_name](fn_args)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": output,
            })

if __name__ == "__main__":
    run_coding_agent("Fix the failing tests in test_math_utils.py by updating math_utils.py.")
