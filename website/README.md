# Public website

The site at **locallevellab.com** uses the root README as its homepage. Linked
Markdown documents become subpages with the same source hierarchy. Images are
copied into the site; CSVs, scientific artifacts and code link to GitHub. Editing
the public Markdown updates both the repository and the website on the next
published push. The numerical analysis is separate from the website build.

## Plain-language openings for sealed pages

Many study pages are sealed: their bytes are recorded in evidence receipts, so
their text is not edited. To give such a page a plain-language opening, add a
Markdown file at `website/summaries/<path of the page>`. The site shows it in a
box under the page title. The page's own source stays unchanged, and the box
appears on the website only. Links inside a summary are written relative to the
page it introduces. A summary that starts with the line
`<!-- collapse-opening -->` also folds the page's original opening, up to its
first table or section, under "Technical notes from the original report".

## Build and check locally

```sh
~/venv/bin/python -m pip install -r website/requirements.txt
~/venv/bin/python website/build.py --output /tmp/local-level-lab-site
~/venv/bin/python -m pytest website/tests -q
~/venv/bin/python -m http.server 8000 --directory /tmp/local-level-lab-site
```

Open `http://localhost:8000`. The generated site includes a build report, sitemap,
responsive tables, equations and Mermaid diagrams. Equations and diagrams load
pinned browser libraries from this site. Document text and navigation work
without JavaScript. The build expands `vendor/browser-libraries.zip` offline,
including the MathJax fonts, extensions and speech maps. To reproduce the
bundle, download the mathjax 3.2.2 and mermaid 11.12.0 npm release tarballs
and pass both paths in that order to `~/venv/bin/python website/vendor/pack.py`.
The packer verifies their SHA-512 digests and includes both licenses.
The builder follows explicit documentation links and never inventories local
data directories. It does not run analysis, change measurements or rewrite source
documents. Rebuild into a fresh output directory.

## Publishing

The `pages` GitHub Actions workflow builds on pushes to `main` affecting public
Markdown, documentation images or website files. It also supports a manually
requested deployment. Pull requests build and test without publishing.

GitHub Pages uses the **GitHub Actions** publishing source and the custom domain
`locallevellab.com`. DNS is managed separately at the domain registrar. HTTPS can
be enforced once GitHub validates the DNS records and provisions its certificate.
Site publication does not host the upload server or participant recordings.

### Checking a deployment

The homepage can still return HTTP 200 while the previous version is live.
Compare the source digests in the public build report with a local build of
the same revision. Run the build above first, then fetch the small report
separately from the site.

```sh
curl --fail --silent --show-error --max-time 30 --max-filesize 2000000 --output /tmp/local-level-lab-live.json https://locallevellab.com/build-report.json
~/venv/bin/python -B -c 'import json, sys; local, live = [json.load(open(p)) for p in sys.argv[1:]]; print("Local and live page counts", local["page_count"], live["page_count"]); sys.exit(0 if local["sources"] == live["sources"] else "Published Markdown differs")' /tmp/local-level-lab-site/build-report.json /tmp/local-level-lab-live.json
```

The comparison covers the linked Markdown. Check the changed page itself for
updates to templates, images or summaries. If a deployment stalls at
`syncing_files`, check the build log for site size and missing pages and
anchors. GitHub imposes a [ten-minute deployment limit](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).
Increasing the runner timeout cannot extend that limit. A successful build
and upload can be reused by retrying only the failed deployment job.
