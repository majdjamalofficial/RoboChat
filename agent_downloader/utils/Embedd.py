""" Utilities to embed text with Qwen3-Embedding-4B.
"""

__author__ = 'Majd Jamal'

from sentence_transformers import SentenceTransformer
import numpy as np

model = SentenceTransformer('Qwen/Qwen3-Embedding-4B', truncate_dim=1024)

def EmbeddMe(txt: str, is_question: bool = False) -> np.ndarray:
    """ Uses Qwen to embed the text and returns it as a NumPy array.
    :param txt: Text to be embedded
    :param is_question: True for a question you search with, False for a section
    :return: Numpy array with a numerical representation of the text
    """
    prompt = 'query' if is_question else None
    return model.encode(txt, prompt_name=prompt, normalize_embeddings=True)