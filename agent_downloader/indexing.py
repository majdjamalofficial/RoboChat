""" Goes through the downloaded pages,
    splits them into sections,
    and makes embeddings out of them.

    Saves them in a local SQLite database, app.db.
    TODO: Azure Database for Postgres.
"""

__author__ = 'Majd Jamal'

import re
import sqlite3
from pathlib import Path

import pandas as pd

from utils.Embedd import EmbeddMe

chunks = []

# One row per page. Pages with exactly the same text are only used once.
df_metadata = pd.read_csv('data/meta_data.csv').drop_duplicates('hash_code')

def Split():

    for page in df_metadata.itertuples():

        print(page.name)
        md = Path(f'data/pages/{page.content_id}.md').read_text(encoding='utf-8')

        # Cut the page at its headings
        for section in re.split(r'\n(?=#{1,3} )', md):

            text = page.name + '\n\n' + section
            emb = EmbeddMe(text).tobytes()
            chunks.append((page.url, page.subject, text, emb))

def SaveSQL(pre_db: list, cloud: bool = False):

    if cloud:
        raise NotImplementedError('Azure is not set up yet')

    with sqlite3.connect('app.db') as conn:

        # Start over each time, so that no old sections are left
        conn.execute('DROP TABLE IF EXISTS sections')
        conn.execute('CREATE TABLE sections (url text, subject text, text text, embedding blob)')
        conn.executemany('INSERT INTO sections VALUES (?, ?, ?, ?)', pre_db)

if __name__ == '__main__':
    Split()
    SaveSQL(chunks)
    print(f'Saved {len(chunks)} sections in app.db')