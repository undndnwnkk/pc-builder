import ollama
import math

def embed(texts: list[str]) -> list[list[float]]:
    return ollama.embed(model="bge-m3", input=texts)["embeddings"]