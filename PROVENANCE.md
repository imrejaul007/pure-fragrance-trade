# Source and permission register

Reviewed 17 December 2026. Each path is versioned in Git. Owners below are the roles responsible for replacements. The operator still needs to assign people and confirm rights before public distribution.

| Material | Source and version | Use and limits | Replacement owner |
|---|---|---|---|
| Brand mark | Project-generated [mark.png](web/assets/mark.png), SHA-256 prefix `f4ad9d6a70f6` | Local brand illustration. Confirm the final mark and rights with the operator. | Design |
| Studio image | Project-generated [studio.webp](web/assets/studio.webp), SHA-256 prefix `cf4b18b7b45f` | Local illustration, 143,052 bytes. [Image build](deploy/images.sh) uses ImageMagick to create 480 × 320 and 768 × 512 derivatives with the same rights restrictions. Does not depict an authenticated seller product. | Design |
| Typography and controls | [CSS](web/assets/app.css), system fonts and inline text symbols | No hosted font service or imported icon pack. Review fallbacks in English and Arabic. | Frontend |
| Original supplier snapshot | [Source](https://fragranceoils.com/data) and [citation](https://doi.org/10.5281/zenodo.22157303), 65 records | Source metadata identifies CC BY 4.0. Retain creator, link, licence and change notice. | Data editor |
| Original usage snapshot | [Source](https://fragranceoils.com/guides/fragrance-oil-usage-rates), 15 rows | Source metadata identifies CC BY 4.0. Retain attribution. A range is an editorial reference. | Technical reviewer |
| Directory summaries and marketplace notes | [Dated observations](data/source-checks.json) and [market study](market.py) | Original summaries of linked pages. Review observations individually. No seller endorsements or verified dispatch claims. | Supplier editor |
| Historical price research | [Pack records](data/prices.json) and [candidate links](data/merchant-research.json) | Price redistribution permission is unconfirmed. Keep public launch on hold until display and API rights are checked. Public bulk CSV additionally requires an explicit setting. No licence from either original dataset carries over. | Pricing editor |
| Guides, studies and product concepts | [Editorial source](data/editorial.json), [worked examples](catalogue.py) and [translation](bilingual.py) | AI-assisted project copy. Review claims, bylines and Arabic before release. Concepts and studies have no implied availability or technical approval. | Managing editor |
| Supplier evidence and outbound links | Source URLs in the directory and separately reviewed supplier proposals | Link to public evidence only. External media, names, logos and product documents remain subject to their owners’ permissions. Recheck links and expiry dates. | Supplier editor |
| Historical materials | [Legacy page ledger](data/pages.json), web/pages, web/components and original audit | Baseline comparison and restricted audit only. Legacy scripts, template archives and unreviewed files are excluded from the public asset list. | Engineering |
| Application and operations | Python source, SQL, [system services](deploy), [dependency pin](requirements.txt) and CI workflow | Project source plus Python standard library and Gunicorn. Playwright is used for verification. GnuPG, rclone and Restic are separately installed optional recovery tools. Review third-party terms before distributing packaged software. | Engineering |

The [download manifest](datasets.py) checks every CSV field against the matching JSON. The API exposes full SHA-256 fingerprints, source URLs, attribution and field definitions. A changed file requires another review. Original archive links remain distinct from live profile exports. Field dates apply only to the stated scope. Do not fill unknown supplier facts with inferred values.
