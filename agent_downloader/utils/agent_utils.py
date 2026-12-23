
import anthropic
from dotenv import load_dotenv

load_dotenv()  # reads your key from .env

def RunAgent(mission: str, tools: list, task: str):
    """Let Claude work on a task until it's done, and print every step."""
    runner = anthropic.Anthropic().beta.messages.tool_runner(
        model='claude-opus-5-6',
        max_tokens=16000,
        max_iterations=10,
        cache_control={'type': 'ephemeral'},
        system=mission,                                  # was MISSION
        tools=tools,                                     # was [OpenPage, AddPages, ...]
        messages=[{'role': 'user', 'content': task}],    # was f'Put the pages of ...'
    )

    for message in runner:
        for block in message.content:

            if block.type == 'tool_use':
                print('CLAUDE ASKS FOR:', block.name, block.input)

            if block.type == 'text':
                print('CLAUDE SAYS:', block.text)
