import ollama
import math

PARTS: dict[str, str] = {
    "case_silent": (
        "Mid-tower case with sound-dampening panels and quiet fans, "
        "designed for a noise-free workspace or bedroom. "
        "The closed front hides the drives and keeps dust out."
    ),
    "case_airflow": (
        "Case with a full mesh front panel and wide open intakes that keeps hot components cool "
        "under heavy load. Tempered glass on the side shows off RGB lighting."
    ),
    "gpu_flagship": (
        "High-end graphics card for 4K gaming with ray tracing and for training neural networks. "
        "It is large, power-hungry, and needs a roomy, well-ventilated chassis."
    ),
    "gpu_budget": (
        "Affordable, compact graphics card for esports titles and everyday 1080p gaming. "
        "It draws little power and fits into small builds."
    ),
    "psu_modular": (
        "Fully modular power supply with high efficiency and a fan that stays off at low load. "
        "Detachable cables make for a tidy build, with enough headroom for future upgrades."
    ),
    "ram_fast": (
        "Fast DDR5 memory kit with aluminum heat spreaders, aimed at gamers and overclockers "
        "who want higher frame rates."
    ),
    "ram_capacity": (
        "Large-capacity memory kit for video editing, virtual machines, and heavy multitasking. "
        "It favors stability over peak speed, and its low-profile modules fit under big air coolers."
    ),
    "cpu_cooler": (
        "Large tower air cooler with slow-spinning fans that keeps the processor cool "
        "almost silently, even during long rendering sessions."
    ),
}

def embed(texts: list[str]) -> list[list[float]]:
    return ollama.embed(model="bge-m3", input=texts)["embeddings"]

def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.hypot(*a) * math.hypot(*b))

if __name__ == "__main__":
    names = list(PARTS)
    vectors = embed(list(PARTS.values()))
    
    query1 = embed(["silent case"])[0]
    query2 = embed(["gpu for AI"])[0]
    query3 = embed(["small computer in guest room"])[0]
    query4 = embed(["case without backlight"])[0]
    query5 = embed(["gpu cheaper 500 usd"])[0]

    scored1 = sorted([(cosine(query1, v), name) for name, v in zip(names, vectors)], reverse=True)
    scored2 = sorted([(cosine(query2, v), name) for name, v in zip(names, vectors)], reverse=True)
    scored3 = sorted([(cosine(query3, v), name) for name, v in zip(names, vectors)], reverse=True)
    scored4 = sorted([(cosine(query4, v), name) for name, v in zip(names, vectors)], reverse=True)
    scored5 = sorted([(cosine(query5, v), name) for name, v in zip(names, vectors)], reverse=True)

    print("silent case: ", scored1[:3])
    print("gpu for AI: ", scored2[:3])
    print("small computer in guest room: ", scored3[:3])
    print("case without backlight: ", scored4[:3])
    print("gpu cheaper 500 usd: ", scored5[:3])