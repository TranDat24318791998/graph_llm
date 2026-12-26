# Cited works

Local copies of the works cited in the "Thực tập 2" report (`report/sections/ref.bib`), kept so that claims about prior work can be checked against the source text.

- `index.csv` is the map from each BibTeX key to its title, the venue as cited, the landing page, the exact download URL, the version downloaded, the local file, its page count and its SHA-256. It is in git.
- `pdf/<bib_key>.pdf` are the downloaded files. They are not in git (copyright of the publishers, about 150 MB); re-download them from the `download_url` column and compare the checksum.

State on 2026-12-13: 35 of 37 works downloaded, and the cited title was found on the first two pages of every file.

- 32 are arXiv versions. For a work that is cited by its conference or journal, the arXiv version can differ from the published one (page numbers, late edits); the column `version_downloaded` says which version the file is.
- 3 are published versions: Dror et al. and Nishida et al. (ACL Anthology), Ilves et al. (LREC proceedings).
- 2 are not downloaded because the publisher (Springer) requires a subscription: McNemar (1947) and Dijkstra (1959). Their DOIs are in the index; add the PDF by hand under `pdf/` if you have access.

When a new work is cited, add its row to `index.csv` and its file to `pdf/` in the same step.
