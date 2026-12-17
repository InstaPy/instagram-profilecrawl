# Instagram Profilecrawl

This repository includes a **local-only audit tool** for the Instagram account
owner's own data export. It reads JSON files from an Instagram export directory
or ZIP archive and inventories posts, comments, likes, followers, following,
and shared-post records when those categories are present.

The audit does not log in to Instagram, request passwords or cookies, scrape
profiles, or contact Instagram. To include data from your private account, use
the official Instagram account data export for that account and analyze only
the export you are authorized to access.

## Create an account audit

1. Request and download your information through Instagram's official
   **Accounts Center → Your information and permissions → Download your
   information** flow. Choose JSON where available.
2. Keep the downloaded export private. Run the audit against either its ZIP
   file or the directory where you extracted it:

   ```bash
   python3 audit_instagram_export.py /path/to/instagram-export.zip
   # or
   python3 audit_instagram_export.py /path/to/extracted-export
   ```

3. The tool writes `instagram_audit.json` in the current directory. Choose a
   different destination with `-o`:

   ```bash
   python3 audit_instagram_export.py /path/to/instagram-export.zip \
     --output /path/to/private/audit.json
   ```

The report keeps each parsed record with its source filename. Category statuses
distinguish records found, a matching export file with no recognized records,
and a category not included in the export. It also calculates the overlap
between followers and following when both lists are present.

## Limits

- Instagram does not provide a complete profile visitor history in its
  account export. The tool reports visitors as unavailable; it cannot tell you
  who visited your profile.
- Some data may be absent from an export or represented differently by
  Instagram. An absent category is not evidence that the activity never
  happened.
- Private or hidden activity, including other people's private data and likes
  that are not included in your export, cannot be recovered by this tool.
- Shared-post records are included only when a matching JSON file is present in
  the supplied export.

The repository's older Selenium crawler and login examples are legacy code;
they are not used by this audit workflow. Do not provide account passwords or
session cookies to run the audit.

## Tests

Run the focused parser tests with:

```bash
python3 -m unittest discover -s tests
```
