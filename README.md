# bosspg.com

Boss Property Group website. Static site served by GitHub Pages from `docs/`.

- Edit wording in `src/pages/*.html`, styles in `src/site.css` / `src/site-extra.css`.
- Rebuild with `python build.py` (writes `docs/`).
- Forms post to the Google Apps Script in `apps-script/Code.gs`
  (Sheet "Boss PG Website Leads" + email to info@bosspg.com + optional Slack).
  The deployed web app URL goes in `src/form_endpoint.txt`.
