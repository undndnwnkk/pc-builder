import httpx

from pc_builder.models import Component
from pc_builder.validator import Catalog, MODELS

FRANKFURTER_API_BASE_URL = "https://api.frankfurter.dev" 
FRANKFURTER_API_TIMEOUT = 5

def search_parts(catalog: Catalog, category: str, max_price: int = None) -> list[Component]:
    if category not in MODELS:
        raise ValueError(f"unknown category {category}. available: {" ".join(MODELS)}")
    comps = catalog.components.get(category, [])
    res = sorted([p for p in comps if max_price is None or p.price <= max_price], key=lambda x: x.price)
    return res

def check_compatibility(catalog: Catalog, cpu_id: str, motherboard_id: str, ram_id: str, case_id: str, psu_id: str, gpu_id: str | None = None) -> dict:
    cpu = find_component_by_id(catalog, "cpus",cpu_id)
    motherboard  = find_component_by_id(catalog, "motherboards", motherboard_id)
    ram = find_component_by_id(catalog, "rams", ram_id)
    case = find_component_by_id(catalog, "cases", case_id)
    psu = find_component_by_id(catalog, "psus", psu_id)
    gpu = None
    if gpu_id is not None:
        gpu = find_component_by_id(catalog, "gpus", gpu_id)
    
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
    if gpu is not None:
        if psu.wattage_w < gpu.recommended_psu_w:
            problems.append(f"psu not have enough wattage for gpu. psu wattage: {psu.wattage_w}, gpu recommended psu: {gpu.recommended_psu_w}")
        if gpu.length_mm > case.max_gpu_length_mm:
            problems.append(f"gpu is too long for case. gpu length: {gpu.length_mm}, case's max gpu length: {case.max_gpu_length_mm}")
    else:
        if not cpu.has_integrated_graphics:
            problems.append(f"we don't have GPU and CPU: {cpu.id} don't has integrated graphics")

    is_compatibile = True if len(problems) == 0 else False
    total_price = cpu.price + motherboard.price + ram.price + case.price + psu.price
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

def find_component_by_id(catalog: Catalog, category: str, id: str) -> Component:
    cat = catalog.components.get(category, [])
    for component in cat:
        if component.id == id:
                return component
    raise ValueError(f"component not found. id: {id}")
