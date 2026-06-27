import asyncio
import sys
import traceback

from agent import Agent


def safe_print(*args, **kwargs):
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        text = " ".join(str(a) for a in args)
        text = text.encode(sys.stdout.encoding, errors="replace").decode(sys.stdout.encoding)
        print(text, **{k: v for k, v in kwargs.items() if k != "end"})
        if kwargs.get("end"):
            sys.stdout.write(kwargs["end"])


async def main():
    safe_print("=" * 55)
    safe_print("  VibeAgent - Your AI Assistant with Tools")
    safe_print("  Type /help for commands, /exit to quit")
    safe_print("=" * 55)

    try:
        agent = Agent()
    except Exception as e:
        safe_print(f"Failed to initialize agent: {e}")
        traceback.print_exc()
        return

    while True:
        try:
            user_input = input("\nYou> ").strip()
        except (EOFError, KeyboardInterrupt):
            safe_print("\nGoodbye!")
            break
        except Exception as e:
            safe_print(f"Input error: {e}")
            continue

        if not user_input:
            continue

        if user_input.lower() in ("/exit", "/quit"):
            safe_print("Goodbye!")
            break

        if user_input.lower() == "/help":
            safe_print("\nCommands:")
            safe_print("  /help   - Show this help")
            safe_print("  /reset  - Clear conversation history")
            safe_print("  /exit   - Exit the agent")
            safe_print("\nI can help with:")
            safe_print("  - Fetching & summarizing web pages")
            safe_print("  - Checking weather for any city")
            safe_print("  - Parsing and analyzing CSV files")
            safe_print("  - Reading local files")
            continue

        if user_input.lower() == "/reset":
            agent.reset()
            safe_print("Conversation history cleared.")
            continue

        safe_print()
        try:
            response = await agent.run(user_input)
            safe_print(f"Agent> {response}")
        except Exception as e:
            safe_print(f"Error: {type(e).__name__}: {e}")
            traceback.print_exc()


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        safe_print("\nGoodbye!")
