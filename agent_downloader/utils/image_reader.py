"""Turns pictures into text with Claude."""

__author__ = 'Majd Jamal'

import base64
import time
import uuid
from pathlib import Path

import anthropic
import requests
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """Your mission is to extract all information in this picture that is important for a customer.
Copy rules, terms and size charts word for word, and write tables as Markdown tables.
If it is a screenshot of the website, also say in one sentence what it shows the customer how to do.
Leave out example data, such as a shopping cart, opening hours or stock, and don't describe arrows, icons or colours.
Write your own words in Swedish. Don't use headings (#), use bold text instead.
Never guess. If the picture has no such information, answer only: NONE"""

client = anthropic.Anthropic()

def ReadImage(url: str) -> str:
    """Return the text in the picture at url, or '' if it has none.

    Answers are saved in data/images/, so each picture is only paid for once.
    """
    saved = Path(f'data/images/{uuid.uuid5(uuid.NAMESPACE_URL, url)}.md')

    if not saved.exists():
        time.sleep(1)
        picture = requests.get(url, timeout=30)
        picture.raise_for_status()
        text = AnalyzeMyImage(picture.content, picture.headers['content-type'])
        saved.parent.mkdir(exist_ok=True)
        saved.write_text(text, encoding='utf-8')

    text = saved.read_text(encoding='utf-8').strip()
    return '' if text == 'NONE' else text

def AnalyzeMyImage(img_bytes: bytes, media_type: str) -> str:
    """Return the customer information in a picture as text.

    :param img_bytes: the content of the picture file.
    :param media_type: image/png, image/jpeg, image/gif or image/webp.
    """
    response = client.beta.messages.create(
        model='claude-opus-5-6',
        max_tokens=16000,
        output_config={'effort': 'medium'},
        system=SYSTEM_PROMPT,
        messages=[{
            'role': 'user',
            'content': [
                {'type': 'image', 'source': {
                    'type': 'base64',
                    'media_type': media_type,
                    'data': base64.standard_b64encode(img_bytes).decode(),
                }},
                {'type': 'text', 'text': 'Turn this picture into text.'},
            ],
        }],
        # If Claude declines a picture by mistake, let another model try
        betas=['server-side-fallback-2026-07-01'],
        fallbacks=[{'model': 'claude-opus-4-8'}],
    )

    if response.stop_reason != 'end_turn':
        raise RuntimeError(f'No complete answer: {response.stop_reason}')
    return ''.join(block.text for block in response.content if block.type == 'text')


if __name__ == '__main__':
    # Test: the size chart for Elvine
    picture = requests.get('https://support.ahlens.se/hc/article_attachments/30053799521809', timeout=30)
    picture.raise_for_status()
    print(AnalyzeMyImage(picture.content, picture.headers['content-type']))