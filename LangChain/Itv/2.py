import json
from openai import OpenAI

# Initialize client (reads OPENAI_API_KEY from environment automatically)
client = OpenAI()

# 1. Define Python functions
def check_service_status(service_name: str) -> str:
    return f"Service '{service_name}' is UNHEALTHY (Error 503: Memory limit exceeded)."

def restart_service(service_name: str) -> str:
    return f"Service '{service_name}' has been restarted and is now HEALTHY."

# Map tool names to functions and approval requirements
TOOL_REGISTRY = {
    "check_service_status": {"fn": check_service_status, "requires_approval": False},
    "restart_service": {"fn": restart_service, "requires_approval": True},
}

# 2. Define JSON schemas for OpenAI function calling
TOOLS_SCHEMA = [
    {
        "type": "function",
        "name": "check_service_status",
        "description": "Checks the current health status of a service (Safe / Read-only).",
        "parameters": {
            "type": "object",
            "properties": {
                "service_name": {"type": "string", "description": "Name of the service"}
            },
            "required": ["service_name"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "restart_service",
        "description": "Restarts a production service (High-stakes / Requires approval).",
        "parameters": {
            "type": "object",
            "properties": {
                "service_name": {"type": "string", "description": "Name of the service"}
            },
            "required": ["service_name"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

# 3. Run the Agent Loop
def run_agent(user_prompt: str):
    input_items = [{"role": "user", "content": user_prompt}]

    while True:
        response = client.responses.create(
            model="gpt-4.1-mini",  # Or "gpt-4.1" / "o4-mini"
            instructions=(
                "You are an incident-response agent. Diagnose issues first using status checks, "
                "then take remediation steps if needed."
            ),
            tools=TOOLS_SCHEMA,
            input=input_items,
        )

        # Append model output items to the running conversation state
        input_items.extend(response.output)

        # Filter for function calls in the response
        tool_calls = [item for item in response.output if item.type == "function_call"]

        # If no tools were called, print the final response and exit
        if not tool_calls:
            print(f"\nAgent: {response.output_text}")
            break

        # Execute each tool call with HITL approval gating
        for call in tool_calls:
            tool_info = TOOL_REGISTRY[call.name]
            args = json.loads(call.arguments)

            if tool_info["requires_approval"]:
                consent = input(f"\n[APPROVAL REQUIRED] Run {call.name}({args})? (y/n): ")
                if consent.strip().lower() != "y":
                    result = "Action rejected by human operator. Do not retry; report status instead."
                else:
                    result = tool_info["fn"](**args)
            else:
                print(f"[AUTO-EXEC] Running {call.name}({args})...")
                result = tool_info["fn"](**args)

            # Append function output tied to call_id
            input_items.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": result,
                }
            )

if __name__ == "__main__":
    run_agent("The checkout-api is throwing alerts. Can you diagnose and fix it?")