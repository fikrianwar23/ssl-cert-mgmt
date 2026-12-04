import csv, io
from openpyxl import load_workbook

ALLOWED_FIELDS = {
    "hostname", "domain", "url", "ssl_provider", "dns_provider",
    "hosting_provider", "azure_app_service", "environment", "owner_team",
    "renewal_enabled"
}

def read_inventory(filename: str, content: bytes):
    name = filename.lower()
    if name.endswith(".csv"):
        text = content.decode("utf-8-sig")
        rows = list(csv.DictReader(io.StringIO(text)))
    elif name.endswith((".xlsx", ".xlsm")):
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        values = ws.iter_rows(values_only=True)
        headers = [str(x).strip().lower() if x is not None else "" for x in next(values)]
        rows = [dict(zip(headers, row)) for row in values]
    else:
        raise ValueError("Only .csv, .xlsx, and .xlsm files are supported")
    result = []
    for row in rows:
        normalized = {str(k).strip().lower(): (str(v).strip() if v is not None else "") for k, v in row.items() if k}
        hostname = normalized.get("hostname") or normalized.get("domain") or normalized.get("url")
        if not hostname:
            continue
        hostname = hostname.replace("https://", "").replace("http://", "").split("/")[0].split(":")[0].lower().rstrip(".")
        if not hostname:
            continue
        item = {"hostname": hostname}
        for field in ALLOWED_FIELDS - {"hostname", "domain", "url"}:
            if normalized.get(field):
                item[field] = normalized[field]
        # Imported inventory must never authorize certificate renewal.
        # Renewal authorization is a separate, explicit administrative workflow.
        item["renewal_enabled"] = False
        item["source"] = "import"
        result.append(item)
    return result
