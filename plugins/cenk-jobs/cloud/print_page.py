#!/usr/bin/env python3
"""Prints one local HTML page (a letter of make_letter_pdf.py) to PDF where no Chrome is there: CHROME in the cloud's
job-search.env names this file, which takes Chrome's own arguments and lets LibreOffice do the printing."""
import glob
import os
import shutil
import subprocess
import sys
import tempfile

made = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--print-to-pdf="))
page = next(a for a in sys.argv if a.startswith("file://"))[7:]
page = "/" + page.lstrip("/")
with tempfile.TemporaryDirectory() as t:
    html = open(page, encoding="utf-8").read()  # the contact line on one line in this program's fonts
    with open(os.path.join(t, "page.html"), "w", encoding="utf-8") as f:
        f.write(html.replace("</style>", ".contact { font-size: 8.4pt; }\n</style>", 1))
    subprocess.run(["soffice", f"-env:UserInstallation=file://{t}/profile", "--headless", "--convert-to",
                    "pdf:writer_web_pdf_Export", "--outdir", t, os.path.join(t, "page.html")], check=True, timeout=100)
    out = glob.glob(os.path.join(t, "*.pdf"))
    if not out:
        sys.exit("LibreOffice printed nothing")
    shutil.copy(out[0], made)
