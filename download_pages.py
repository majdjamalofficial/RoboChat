
##  TODO: 
##          Add TQDM
##          Add Cost Management for image extraction
##


""" Downloads pages from the website in pages/ as .md files. 
"""

__author__ = 'Majd Jamal'

from bs4 import BeautifulSoup
from markdownify import markdownify
import pandas as pd
import requests 
import uuid 
import time 
from sha256 import sha256 
from dotenv import load_dotenv
from urllib.parse import urljoin
from utils.image_reader import ReadImage

load_dotenv()

meta_data = []
PATH = 'data/pages.csv'
OUTPUT_PATH = 'data/pages'


def HTMLExtractor(PATH: str):
    """Download each page listed in pages.csv and save its text as Markdown.

    Also writes data/meta_data.csv, with one row per page.

    :param PATH: path to the CSV file with the page addresses.
    """

    meta_data = []

    for page in pd.read_csv(PATH).itertuples():

        response = requests.get(page.url, timeout=30)
        response.raise_for_status()

        soup = BeautifulSoup(response.content, 'html.parser')

        # Chooses the body for parsing
        main = soup.select_one('[itemprop=articleBody]') or soup.find('main')

        # Parse images part of the content.
        image_texts = {}
        for img in main.select('img[src*="article_attachments"]'):
            text = ReadImage(urljoin(page.url, img['src']))
            if text:
                marker = uuid.uuid4().hex
                image_texts[marker] = text

                # Add a marker instead of the image, to then put the text in it.
                img.replace_with(marker)

        # Remove unnecessary information from the page, such as
        # styles, footer, menu, and style
        for tag in main.select('nav, footer, script, style, img'):
            tag.decompose()

        # Extract emails when they are hidden
        for tag in main.select('[data-cfemail]'):  # e-mail addresses hidden by Cloudflare
            code = bytes.fromhex(tag['data-cfemail'])
            tag.replace_with(bytes(b ^ code[0] for b in code[1:]).decode())


        ##
        #   Convert HTML to .markdown format 
        ##
        content = markdownify(str(main), heading_style='ATX').strip()

        # put the picture texts where the markers are
        for marker, text in image_texts.items():
            content = content.replace(marker, f'\n\n{text}\n\n')

        title = f'# {page.name_of_page}'
        if not content.startswith(title):
            content = f'{title}\n\n{content}'

        # Generate an id for the content file
        content_id = uuid.uuid5(uuid.NAMESPACE_URL, page.url)

        # Save it in pages/
        with open(f'{OUTPUT_PATH}/{content_id}.md', 'w', encoding='utf-8') as file:
            file.write(content)

        # Add a hash to know later if the content changed when updating the page download. 
        hash_code = sha256(content.encode()).hexdigest()
        meta_data.append((page.name_of_page, page.subject, page.url, content_id, hash_code))
        time.sleep(1)

    df = pd.DataFrame(meta_data, columns=['name', 'subject', 'url', 'content_id', 'hash_code'])
    df.to_csv('data/meta_data.csv', index=False)


if __name__ == '__main__':

    HTMLExtractor(PATH)