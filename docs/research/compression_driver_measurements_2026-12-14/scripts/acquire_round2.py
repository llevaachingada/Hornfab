"""Round 2 acquisition: BMS, Eighteen Sound, RCF PDFs and AudioHorn / ATH measurement images."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import netcache as nc  # noqa: E402

records = []

def grab(group: str, url: str, rel: str, note: str = "") -> None:
    rec = nc.fetch_to_cache(url, f"{group}/{rel}")
    rec.update({"group": group, "note": note})
    records.append(rec)
    print(f"{group:22s} {rel[:52]:52s} status={rec['status']} bytes={rec['bytes']}")

# --- BMS datasheets (official where available; distributor mirror otherwise) --------------------
grab("bms_5530nd", "https://bmsspeakers.com/wp-content/uploads/2022/01/bms_5530_datasheet.pdf",
     "bms_5530_datasheet.pdf", "official BMS 5530ND datasheet (PWT specs)")
grab("bms_4550", "https://bmsspeakers.com/wp-content/uploads/2021/12/bms_4550_t.data_.pdf",
     "bms_4550_t.data_.pdf", "official BMS 4550 datasheet")
for url, name in (
    ("https://www.lautsprechershop.de/pdf/bms/bms-4552nd.pdf", "bms-4552nd.pdf"),
    ("https://bmsspeakers.com/wp-content/uploads/2021/12/bms_4552nd_t.data.pdf", "bms_4552nd_official_guess.pdf"),
    ("https://bmsspeakers.com/wp-content/uploads/2022/01/bms_4552nd_datasheet.pdf", "bms_4552nd_datasheet_guess.pdf"),
):
    grab("bms_4552nd", url, name, "BMS 4552ND datasheet attempt")

# --- Eighteen Sound datasheets ----------------------------------------------------------------
grab("eightsound_hd1050", "https://www.topservicepro.it/pdf/18SOUND/HF_Ferrite/HD1050.PDF",
     "HD1050.PDF", "Eighteen Sound HD1050 datasheet (distributor mirror)")
grab("eightsound_hd1050", "https://www.loudspeakersplus.com/v/vspfiles/templates/driven/pdfs/HD1050.pdf",
     "HD1050_lsp.PDF", "Eighteen Sound HD1050 datasheet (retailer mirror)")
grab("eightsound_nd1460a", "https://www.takesound.pt/m/1404/nd1460a.PDF",
     "nd1460a.PDF", "Eighteen Sound ND1460A datasheet (distributor mirror)")
grab("eightsound_nd1460a", "https://cdn.korn.eu/documents/product/158664_i.pdf",
     "nd1460a_korn.pdf", "Eighteen Sound ND1460A datasheet (distributor mirror)")

# --- RCF CD350 acoustic measurements PDF --------------------------------------------------------
rcf_tpl = ("https://www.rcf.it/es/products/product-detail/cd350?p_p_id=it_dvel_rcf_products_frontend_web_portlet_"
           "ProductInformationsPortlet&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_resource_id="
           "downloadProductFileEntry&p_p_cacheability=cacheLevelPage&_it_dvel_rcf_products_frontend_web_portlet_"
           "ProductInformationsPortlet_productCode=STP0079&_it_dvel_rcf_products_frontend_web_portlet_"
           "ProductInformationsPortlet_profileId={}")
for profile, name in ((241558, "cd350_profile_241558.pdf"), (251526, "cd350_profile_251526.pdf")):
    grab("rcf_cd350", rcf_tpl.format(profile), name, f"RCF CD350 document library profile {profile}")

# --- AudioHorn images: driver response / distortion / polar / sonogram -------------------------
AH_BASE = "https://audiohorn.net"
ah_1 = [
    "SPL-X33.jpg", "SPL-X33-faital.jpg", "disto-rcf.jpg", "disto-de360.jpg", "disto-cp385nd.jpg",
    "disto-faital-HF10AK.jpg", "disto-CDX1-1430.jpg", "H2.jpg", "H3.jpg",
    "Sonogram-RCF-CD350.jpg", "Sonogram-RCF-350ND.jpg", "Sonogram-BMS-5530.jpg", "Sonogram-BMS-4552.jpg",
    "Sonogram-18sound-1090.jpg", "Sonogram-18sound-1095N.jpg", "Sonogram-18sound-ND1TP.jpg",
    "Sonogram-faital-HF108R.jpg", "Sonogram-BC-DE360.jpg", "Sonogram-Celestion-CDV1-1757.jpg",
    "Sonogram-TAD-TD2001.jpg", "Sonogram-Beyma-CP385Nd.jpg",
    "X33-polar-RCF-CD350.jpg", "X33-polar-BMS-5530.jpg", "X33-polar-BMS-4552.jpg",
    "X33-polar-18sound-1090.jpg", "X33-polar-18sound-1095N.jpg", "X33-polar-faital-HF108R.jpg",
    "X33-polar-CDV1-1757.jpg", "X25-polar-RCF-350ND.jpg",
]
for name in ah_1:
    grab("audiohorn_1inch", f"{AH_BASE}/img/test/compression/1inch/{name}", name)
ah_14 = [
    "SPL-X34.jpg", "SPL-GC.jpg", "H2.jpg", "H3.jpg", "H3-top.jpg",
    "Sonogram-Faital-HF1440.jpg", "Sonogram-Faital-HF1460.jpg", "Sonogram-Faital-HF144.jpg",
    "Sonogram-18Sound-1460.jpg", "Sonogram-18Sound-1480N.jpg", "Sonogram-18Sound-ND3ST.jpg",
    "Sonogram-18Sound-ND3SN.jpg", "Sonogram-18Sound-ND3A.jpg", "Sonogram-JBL-2450SL.jpg",
    "X34-polar-Faital-HF1440.jpg", "X34-polar-Faital-HF1460.jpg", "X34-polar-Faital-HF144.jpg",
    "X34-polar-18Sound-1460.jpg", "X34-polar-18Sound-1480N.jpg", "X34-polar-18Sound-ND3SN.jpg",
    "X34-polar-18Sound-ND3ST.jpg", "X34-polar-18Sound-ND3A.jpg",
]
for name in ah_14:
    grab("audiohorn_14inch", f"{AH_BASE}/img/test/compression/1.4inch/{name}", name)

# --- ATH Gen2 measurement plots (relative, uncalibrated SPL) ------------------------------------
ath_page = (nc.PAGES / "ath_gen2.html").read_text(encoding="utf-8", errors="replace")
ath_imgs = sorted(set(re.findall(r'img/gen2/meas/[A-Za-z0-9_.-]+\.png', ath_page)))
keep = ("hf108", "de360", "DH450", "DFM", "df10", "ndx595", "rosso", "bms4554", "cdx14", "ND3T", "2535")
for rel in ath_imgs:
    if any(k.lower() in rel.lower() for k in keep):
        grab("ath_gen2", f"https://at-horns.eu/{rel}", rel.replace("/", "_"))

out = nc.RESEARCH / "sources" / "acquired_round2.json"
out.write_text(json.dumps(records, indent=2), encoding="utf-8")
print("records", len(records), "ok", sum(1 for r in records if r["status"] == 200))
