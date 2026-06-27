import json
from typing import Any

from openai import AsyncOpenAI

from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, SYSTEM_PROMPT
from tools import TOOL_DEFINITIONS, TOOL_HANDLERS

MAX_TURN_COUNT = 10


class Agent:
    def __init__(self) -> None:
        self.client = AsyncOpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
        self.messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    async def run(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})

        for _ in range(MAX_TURN_COUNT):
            response = await self.client.chat.completions.create(
                model=LLM_MODEL,
                messages=self.messages,
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
            )

            choice = response.choices[0]
            message = choice.message

            if message.tool_calls:
                self.messages.append(message.model_dump())

                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_args = json.loads(tool_call.function.arguments)

                    try:
                        print(f"\n  [tool] {tool_name}({json.dumps(tool_args, ensure_ascii=False)})")
                    except UnicodeEncodeError:
                        print(f"\n  [tool] {tool_name}({json.dumps(tool_args)})")

                    handler = TOOL_HANDLERS.get(tool_name)
                    if handler:
                        try:
                            result = await handler(**tool_args)
                        except Exception as e:
                            result = f"ToolError: {type(e).__name__}: {e}"
                    else:
                        result = f"Error: Unknown tool '{tool_name}'"

                    self.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result,
                    })

            elif message.content:
                self.messages.append({"role": "assistant", "content": message.content})
                return message.content

        return "Agent stopped: maximum tool-calling turns reached."

    def reset(self) -> None:
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
