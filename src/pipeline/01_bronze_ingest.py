"""Bronze: fetch every primary source into data/bronze with a dated name and SHA-256.

Run:  python src/pipeline/01_bronze_ingest.py
      python src/pipeline/01_bronze_ingest.py --only ukpop   (one source)

I re-run this whenever I want a fresh snapshot; old snapshots are kept, so a
page that changes after publication shows up as two files with different hashes.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import BRONZE, fetch, record, verify_bronze  # noqa: E402

ONS = "https://www.ons.gov.uk"
POPEST = f"{ONS}/peoplepopulationandcommunity/populationandmigration/populationestimates"
MIGR = f"{ONS}/peoplepopulationandcommunity/populationandmigration/internationalmigration"

# (source_id, stem, ext, url, description)
SOURCES = [
    # --- Step 2: the national figure and its components -------------------
    ("ons_provisional_mid2026_bulletin", "provisional_pop_estimate_uk_mid2026", "html",
     f"{POPEST}/bulletins/provisionalpopulationestimatefortheuk/mid2026",
     "Provisional population estimate for the UK: mid-2026 (released 26 Nov 2026). Load-bearing quote is in section 1."),
    ("ons_provisional_mid2026_bulletin", "provisional_pop_estimate_uk_mid2026_pdf", "pdf",
     f"{POPEST}/bulletins/provisionalpopulationestimatefortheuk/mid2026/pdf",
     "PDF rendering of the same bulletin, kept as a second, print-stable copy of the wording."),
    ("ons_provisional_mid2025_bulletin", "provisional_pop_estimate_uk_mid2025", "html",
     f"{POPEST}/bulletins/provisionalpopulationestimatefortheuk/mid2025",
     "Provisional population estimate for the UK: mid-2025 (Nov 2025). Source of the 69,487,000 provisional figure."),
    ("ons_mye_mid2025_bulletin", "pop_estimates_uk_mid2025", "html",
     f"{POPEST}/bulletins/annualmidyearpopulationestimates/mid2025",
     "Population estimates for the UK, England, Wales, Scotland and Northern Ireland: mid-2025 (1 Oct 2026)."),
    ("ons_ltim_provisional_ye_jun2026", "ltim_provisional_ye_jun2026", "html",
     f"{MIGR}/bulletins/longterminternationalmigrationprovisional/yearendingjune2026",
     "Long-term international migration, provisional: year ending June 2026 (26 Nov 2026). Source of net migration 77,000."),
    ("ons_ukpop_timeseries", "ukpop", "csv",
     f"{ONS}/generator?format=csv&uri=/peoplepopulationandcommunity/populationandmigration/populationestimates/timeseries/ukpop/pop",
     "UKPOP: United Kingdom population mid-year estimate, CSV download."),
    ("ons_ukpop_timeseries", "ukpop_data", "json",
     f"{POPEST}/timeseries/ukpop/pop/data",
     "UKPOP as JSON, which carries the release date and next-release metadata the CSV omits."),
    ("ons_ukpop_timeseries", "ukpop_page", "html",
     f"{POPEST}/timeseries/ukpop/pop",
     "UKPOP time-series web page."),

    # --- Step 3: evidence for each cell of the availability matrix ----------
    # Release histories: these carry the publication dates the matrix cells cite.
    ("ons_release_histories", "ew_mye_previous_releases", "html",
     f"{POPEST}/bulletins/populationestimatesforenglandandwales/previousreleases",
     "Release history: Population estimates for England and Wales (country, region, LA by single year of age and sex)."),
    ("ons_release_histories", "uk_mye_previous_releases", "html",
     f"{POPEST}/bulletins/annualmidyearpopulationestimates/previousreleases",
     "Release history: Population estimates for the UK, England, Wales, Scotland and Northern Ireland."),
    ("ons_release_histories", "sape_previous_releases", "html",
     f"{POPEST}/bulletins/annualsmallareapopulationestimates/previousreleases",
     "Release history: small area population estimates (OA, LSOA, MSOA, health geographies incl. ICB)."),
    ("ons_release_histories", "provisional_uk_previous_releases", "html",
     f"{POPEST}/bulletins/provisionalpopulationestimatefortheuk/previousreleases",
     "Release history: Provisional population estimate for the UK."),
    # The bulletins themselves, one per filled cell group.
    ("ons_ew_mye_bulletins", "ew_mye_mid2025", "html",
     f"{POPEST}/bulletins/populationestimatesforenglandandwales/mid2025",
     "Population estimates for England and Wales: mid-2025 (29 Jul 2026)."),
    ("ons_ew_mye_bulletins", "ew_mye_mid2024", "html",
     f"{POPEST}/bulletins/populationestimatesforenglandandwales/mid2024",
     "Population estimates for England and Wales: mid-2024 (30 Jul 2025)."),
    ("ons_uk_mye_bulletins", "uk_mye_mid2024", "html",
     f"{POPEST}/bulletins/annualmidyearpopulationestimates/mid2024",
     "Population estimates for the UK, England, Wales, Scotland and Northern Ireland: mid-2024 (26 Sep 2025)."),
    ("ons_sape_bulletins", "sape_mid2025_revised_mid2022_to_mid2024", "html",
     f"{POPEST}/bulletins/annualsmallareapopulationestimates/mid2025revisedmid2022tomid2024",
     "Small area population estimates, England and Wales: mid-2025, revised mid-2022 to mid-2024 (1 Dec 2026)."),
    ("ons_sape_bulletins", "sape_mid2023_mid2024_revised_mid2022", "html",
     f"{POPEST}/bulletins/annualsmallareapopulationestimates/mid2023andmid2024revisedmid2022",
     "Small area population estimates, England and Wales: mid-2023 and mid-2024, revised mid-2022 (7 Nov 2025)."),
    # Dataset landing pages: these list the actual files, so a filled cell
    # means a downloadable estimate exists, not just a bulletin mentioning one.
    ("ons_dataset_pages", "ds_uk_mye", "html",
     f"{POPEST}/datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland",
     "Dataset page: Estimates of the population for the UK, England, Wales, Scotland and Northern Ireland."),
    ("ons_dataset_pages", "ds_msoa_accredited", "html",
     f"{POPEST}/datasets/middlesuperoutputareamidyearpopulationestimatesnationalstatistics",
     "Dataset page: MSOA population estimates (accredited official statistics, five-year age groups by sex)."),
    ("ons_dataset_pages", "ds_health_geographies", "html",
     f"{POPEST}/datasets/clinicalcommissioninggroupmidyearpopulationestimates",
     "Dataset page: health geographies population estimates (SICBL, ICB, NHS England region)."),
    # The data files behind the mid-2025 cells. I open these in Silver to count
    # geographies, ages and sexes, so "filled" is checked against rows, not titles.
    ("ons_mye_mid2025_data", "mye25tablesuk", "xlsx",
     f"{ONS}/file?uri=/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland/mid2025/mye25tablesuk.xlsx",
     "MYE mid-2025 tables, UK (1 Oct 2026): country, region, LA, by single year of age and sex."),
    ("ons_mye_mid2025_data", "mye24tablesuk", "xlsx",
     f"{ONS}/file?uri=/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland/mid2024/mye24tablesuk.xlsx",
     "MYE mid-2024 tables, UK (26 Sep 2025, pre-revision): the mid-2024 column's original LA-level release."),
    ("ons_sape_mid2025_data", "sapeicb20222025", "xlsx",
     f"{ONS}/file?uri=/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/clinicalcommissioninggroupmidyearpopulationestimates/mid2025includingrevisedmid2022tomid2024dec2026integratedcareboards2026geography/sapeicb20222025.xlsx",
     "Health geographies, ICB 2026 geography, mid-2022 to mid-2025 (1 Dec 2026)."),
    ("ons_sape_mid2025_data", "sapemsoaquinaryage20222025", "xlsx",
     f"{ONS}/file?uri=/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/middlesuperoutputareamidyearpopulationestimatesnationalstatistics/mid2025includingrevisedmid2022tomid2024dec2026/sapemsoaquinaryage20222025.xlsx",
     "MSOA by five-year age and sex, mid-2022 to mid-2025 (1 Dec 2026), accredited."),
    # The forward plan.
    ("ons_quarterly_update_nov2026", "quarterly_update_nov2026", "html",
     f"{POPEST}/articles/quarterlyupdateonpopulationandmigrationstatistics/november2026",
     "Quarterly update on population and migration statistics: November 2026 (16 Nov 2026). Forward release plan."),
]


def register_step1_snapshot() -> None:
    """The step 1 snapshot was fetched with curl before this script existed.

    I copied it in unchanged (SHA-256 821aa77c…81c7fa) and record it here with
    its original fetch time, so it sits in the same provenance trail.
    """
    folder = BRONZE / "ons_provisional_mid2026_bulletin"
    for p in folder.glob("provisional_pop_estimate_uk_mid2026__fetched_2026-12-03T225413Z.html"):
        record("ons_provisional_mid2026_bulletin", p, SOURCES[0][3],
               SOURCES[0][4] + " Step 1 snapshot, fetched with curl.",
               "2026-12-03T225413Z", 200, "text/html;charset=utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="fetch only sources whose id or stem contains this")
    args = ap.parse_args()

    register_step1_snapshot()
    for source_id, stem, ext, url, desc in SOURCES:
        if args.only and args.only not in source_id and args.only not in stem:
            continue
        e = fetch(source_id, url, stem, ext, desc)
        print(f"{e['http_status']}  {e['bytes']:>9,} B  {e['sha256'][:12]}  {source_id}/{e['file']}")

    problems = verify_bronze()
    print("Bronze checksums:", "all match" if not problems else problems)


if __name__ == "__main__":
    main()
