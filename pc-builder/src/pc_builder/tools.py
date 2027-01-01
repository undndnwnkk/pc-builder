import httpx

from pc_builder.models import Component, SSDFormFactor
from pc_builder.validator import MODELS
from pc_builder.repository import PartsRepo
from uuid import uuid5, NAMESPACE_URL

FRANKFURTER_API_BASE_URL = "https://api.frankfurter.dev" 
FRANKFURTER_API_TIMEOUT = 5

def search_parts(repository: PartsRepo, category: str, max_price: int | None = None, order: str = "cheap", limit: int = 8) -> dict:
    if category not in MODELS:
        raise ValueError(f"unknown category {category}. available: {" ".join(MODELS)}")
    
    items, total = repository.find(category, max_price, order, limit)
    return {
        "total": total,
        "items": items
    }

def check_compatibility(repository: PartsRepo, cpu_id: str, motherboard_id: str, ram_id: str, case_id: str, psu_id: str, cooler_id: str, ssd_id: str, gpu_id: str | None = None) -> dict:
    cpu = repository.get("cpus",cpu_id)
    motherboard  = repository.get("motherboards", motherboard_id)
    ram = repository.get("rams", ram_id)
    case = repository.get("cases", case_id)
    psu = repository.get("psus", psu_id)
    cooler = repository.get("coolers", cooler_id)
    ssd = repository.get("ssds", ssd_id)
    gpu = None
    if gpu_id is not None:
        gpu = repository.get("gpus", gpu_id)
    
    problems: list[str] = []
    if cpu.socket != motherboard.socket:
        problems.append(f"cpu and motherboard has different sockets. cpu socket: {cpu.socket.value}, motherboard socket: {motherboard.socket.value}")
    if motherboard.memory_type not in cpu.memory_types:
        problems.append(f"cpu don't have motherboard's memory type. motherboard's memory type: {motherboard.memory_type.value}, cpu memory types: {" ".join(cpu.memory_types)}")
    if ram.memory_type != motherboard.memory_type:
        problems.append(f"different ram and motherboard memory types. ram: {ram.memory_type.value}, motherboard: {motherboard.memory_type.value}")
    if ram.modules > motherboard.ram_slots:
        problems.append(f"not enough ram slots in motherboard. ram modules: {ram.modules}, motherboard ram slots: {motherboard.ram_slots}")
    if ram.total_capacity_gb > motherboard.max_memory_gb:
        problems.append(f"not enough memory in motherboard. ram capacity: {ram.modules * ram.module_capacity_gb}, motherboard max memory: {motherboard.max_memory_gb}")
    if motherboard.form_factor not in case.supported_motherboards:
        problems.append(f"form factor not supported. motherboard's form factor: {motherboard.form_factor.value}, case's supported motherboards: {" ".join(case.supported_motherboards)}")
    if psu.form_factor not in case.supported_psu:
        problems.append(f"form factor not supported. psu form factor: {psu.form_factor.value}, case's supported psu's: {" ".join(case.supported_psu)}")
    if cpu.socket not in cooler.supported_sockets:
        problems.append(f"cooler doesn't support cpu socket. cpu socket: {cpu.socket.value}, cooler's supported sockets: {" ".join(cooler.supported_sockets)}")
    if cooler.max_tdp_w < cpu.tdp_w:
        problems.append(f"cooler is too weak for cpu. cooler max tdp: {cooler.max_tdp_w}, cpu tdp: {cpu.tdp_w}")
    if cooler.height_mm > case.max_cooler_height_mm:
        problems.append(f"cooler is too tall for case. cooler height: {cooler.height_mm}, case's max cooler height: {case.max_cooler_height_mm}")
    if ssd.form_factor == SSDFormFactor.M2 and motherboard.m2_slots < 1:
        problems.append(f"no m.2 slot for ssd in motherboard. ssd form factor: {ssd.form_factor.value}, motherboard m.2 slots: {motherboard.m2_slots}")
    if gpu is not None:
        if psu.wattage_w < gpu.recommended_psu_w:
            problems.append(f"psu not have enough wattage for gpu. psu wattage: {psu.wattage_w}, gpu recommended psu: {gpu.recommended_psu_w}")
        if gpu.length_mm > case.max_gpu_length_mm:
            problems.append(f"gpu is too long for case. gpu length: {gpu.length_mm}, case's max gpu length: {case.max_gpu_length_mm}")
    else:
        if not cpu.has_integrated_graphics:
            problems.append(f"we don't have GPU and CPU: {cpu.id} don't has integrated graphics")

    is_compatibile = True if len(problems) == 0 else False
    total_price = cpu.price + motherboard.price + ram.price + case.price + psu.price + cooler.price + ssd.price
    if gpu is not None:
        total_price += gpu.price
    return {
        "compatible": is_compatibile,
        "problems": problems,
        "total_price": total_price
    }

def convert_currency(amount: float, from_currency: str, to_currency: str) -> dict:
    if amount <= 0:
        raise ValueError(f"amount must be more than 0. now: {amount}")
    if len(from_currency) != 3 or len(to_currency) != 3:
        raise ValueError(f"currency code length must be 3 symbols. from_currency length: {len(from_currency)}, to_currency length: {len(to_currency)}")
    from_currency = from_currency.upper()
    to_currency = to_currency.upper()
    if from_currency == to_currency:
        return {"amount": amount, "from_currency": from_currency, "to_currency": to_currency, "rate": 1, "converted": amount}

    rate = fetch_rate(from_currency, to_currency)
    converted = round(amount * rate, 2)

    return {
        "amount": amount,
        "from_currency": from_currency,
        "to_currency": to_currency,
        "rate": rate,
        "converted": converted
    }

def calculate_total(repository: PartsRepo, ids: list[str]) -> dict:
    if len(ids) == 0:
        raise ValueError("empty ids list in calculate_total")

    found = {component.id: component for component in repository.get_many(ids)}
    unknown = [id for id in ids if id not in found]
    if unknown:
        raise ValueError(f"components not found. ids: {" ".join(unknown)}")

    # get_many returns each component once, so go through ids to keep repeated ones
    components = [found[id] for id in ids]
    return {
        "items": [{"id": c.id, "name": c.name, "price": c.price} for c in components],
        "total_price": sum(c.price for c in components)
    }

def place_order(repository: PartsRepo, call_id: str, ids: list[str]) -> dict:
    total = calculate_total(repository, ids)

    return {
        "order_id": str(uuid5(NAMESPACE_URL, call_id)),
        "items": total["items"],
        "total_price": total["total_price"]
    }


def fetch_rate(from_currency: str, to_currency: str) -> float:
    try:
        resp = httpx.get(
            f"{FRANKFURTER_API_BASE_URL}/v2/rate/{from_currency}/{to_currency}",
            timeout=FRANKFURTER_API_TIMEOUT
        )
        resp.raise_for_status()
    except httpx.HTTPError as e:
        raise ValueError(f"currency rate service unavailable: {e}") from e

    return resp.json()["rate"]

