"""Generate sample invoices so anyone can try InvoiceFlow in seconds."""

from __future__ import annotations

import os

SAMPLES = {
    "inv-2026-0042-sinar-jaya.txt": """VENDOR: PT Sinar Jaya Abadi
INVOICE: INV-2026-0042
DATE: 2026-11-20
CURRENCY: IDR
ITEM: Kertas A4 80gsm | 10 | 52000
ITEM: Tinta printer hitam | 2 | 185000
TOTAL: 890000
""",
    "inv-2026-0043-kopi-nusantara.txt": """VENDOR: Kopi Nusantara
INVOICE: KN-1187
DATE: 2026-11-21
CURRENCY: IDR
ITEM: Kopi arabika 1kg | 5 | 145000
ITEM: Gula aren 500g | 4 | 35000
TOTAL: 865000
""",
    # Total is deliberately wrong (items sum to 640000, stated 600000).
    "inv-2026-0044-mismatch.txt": """VENDOR: PT Sinar Jaya Abadi
INVOICE: INV-2026-0044
DATE: 2026-11-22
CURRENCY: IDR
ITEM: Stapler besar | 4 | 95000
ITEM: Map plastik | 20 | 13000
TOTAL: 600000
""",
    # Same vendor + number as the first file: a duplicate.
    "inv-2026-0042-duplicate.txt": """VENDOR: PT Sinar Jaya Abadi
INVOICE: INV-2026-0042
DATE: 2026-11-20
CURRENCY: IDR
ITEM: Kertas A4 80gsm | 10 | 52000
ITEM: Tinta printer hitam | 2 | 185000
TOTAL: 890000
""",
    "invoices-export.csv": """vendor,invoice_number,date,currency,item_description,quantity,unit_price,total
Toko Bangunan Maju,TBM-2026-077,2026-11-19,IDR,Cat tembok 5kg,3,210000,730000
Toko Bangunan Maju,TBM-2026-077,2026-11-19,IDR,Kuas rol 4 inch,5,20000,730000
Digital Office Ltd,DO-9912,2026-11-23,USD,Cloud storage 1TB yearly,1,120.00,120.00
""",
}


def generate_samples(out_dir: str) -> list[str]:
    """Write the sample invoice files; returns the paths written."""
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for name, content in SAMPLES.items():
        path = os.path.join(out_dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
        written.append(path)
    return written
