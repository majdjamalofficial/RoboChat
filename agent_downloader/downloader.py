
##  TODO: 
##          Add TQDM
##          Add Cost Management for image extraction
##

""" Downloads pages from the website in pages/ as .md files. 

It needs pages.csv, which is obtained by Claude or ChatGPT for a website, or created manually for now. 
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
import json
from pathlib import Path

load_dotenv()

meta_data = []
PATH = 'data/pages.csv'
OUTPUT_PATH = 'data/pages'

def DownloadPages(PATH: str):
    """Save each page listed in pages.csv as HTML. Broken pages are skipped.

    :param PATH: path to the CSV file with the page addresses.
    """
    Path('data/html').mkdir(exist_ok=True)

    for page in pd.read_csv(PATH).itertuples():

        print(page.url)
        content_id = uuid.uuid5(uuid.NAMESPACE_URL, page.url)

        try:
            response = requests.get(page.url, timeout=30)
            response.raise_for_status()
            Path(f'data/html/{content_id}.html').write_bytes(response.content)
        except requests.RequestException as error:
            print('SKIPPED:', error)

        time.sleep(1)


def HTMLExtractor(PATH: str):
    """Download each page listed in pages.csv and save its text as Markdown.

    Also writes data/meta_data.csv, with one row per page.

    :param PATH: path to the CSV file with the page addresses.
    """
    
    Path(OUTPUT_PATH).mkdir(exist_ok=True)

    RULES = json.loads(Path('data/rules.json').read_text(encoding='utf-8'))
    meta_data = []

    for page in pd.read_csv(PATH).itertuples():

        # Read the saved page, or go on to the next one if it was skipped
        saved = Path(f'data/html/{uuid.uuid5(uuid.NAMESPACE_URL, page.url)}.html')
        if not saved.exists():
            continue

        soup = BeautifulSoup(saved.read_bytes(), 'html.parser')
        
        # Use the page's own title if the list has no name for it
        page_name = page.name_of_page
        if not isinstance(page_name, str):
            page_name = soup.title.get_text(strip=True) if soup.title else page.url

        for rule in RULES['text']:
            main = soup.select_one(rule)
            if main:
                break

        if not main:
            print('NO TEXT FOUND, maybe a JavaScript page:', page.url)
            continue

        # Parse images part of the content.
        image_texts = {}
        for img in main.select(RULES['pictures']):
            
            try:
                text = ReadImage(urljoin(page.url, img['src']))
            except Exception as error:
                print('PICTURE SKIPPED:', error)
                continue

            if text:
                marker = uuid.uuid4().hex
                image_texts[marker] = text

                # Add a marker instead of the image, to then put the text in it.
                img.replace_with(marker)

        # Delivery companies are only shown as logos, so write their names instead
        # Some names are only shown as logos, so write the name instead
        for img in main.select('img[src]'):
            name = img['src'].split('/')[-1]
            if name in RULES['logos']:
                img.replace_with(RULES['logos'][name])

        # Remove unnecessary information from the page, such as
        # styles, footer, menu, and style
        for rule in ['nav, footer, script, style, img'] + RULES['remove_parts']:
            for tag in main.select(rule):
                tag.decompose()

        # Extract emails when they are hidden
        for tag in main.select('[data-cfemail]'):  # e-mail addresses hidden by Cloudflare
            code = bytes.fromhex(tag['data-cfemail'])
            tag.replace_with(bytes(b ^ code[0] for b in code[1:]).decode())
        
        # Their links get a new code on every download, so keep only the address
        for link in main.select('a[href*="/email-protection"]'):
            link.unwrap()

        ##
        #   Convert HTML to .markdown format 
        ##
        content = markdownify(str(main), heading_style='ATX').strip()
        
        # Remove lines that don't belong to the text
        lines = []
        for line in content.split('\n'):
            if line in RULES['remove_lines']:
                continue
            if line.startswith(tuple(RULES['remove_lines_starting_with'])):
                continue
            if line.startswith('* [') and any(f']({link}' in line for link in RULES['remove_menus_with_links_to']):
                continue
            lines.append(line)
        content = '\n'.join(lines)


        # put the picture texts where the markers are
        for marker, text in image_texts.items():
            content = content.replace(marker, f'\n\n{text}\n\n')

        title = f'# {page_name}'
        
        if not content.startswith(title):
            content = f'{title}\n\n{content}'

        # Generate an id for the content file
        content_id = uuid.uuid5(uuid.NAMESPACE_URL, page.url)

        # Save it in pages/
        with open(f'{OUTPUT_PATH}/{content_id}.md', 'w', encoding='utf-8') as file:
            file.write(content)

        # Add a hash to know later if the content changed when updating the page download. 
        hash_code = sha256(content.encode()).hexdigest()
        meta_data.append((page_name, page.subject, page.url, content_id, hash_code))

    df = pd.DataFrame(meta_data, columns=['name', 'subject', 'url', 'content_id', 'hash_code'])
    df.to_csv('data/meta_data.csv', index=False)

if __name__ == '__main__':

    DownloadPages(PATH)
    HTMLExtractor(PATH)