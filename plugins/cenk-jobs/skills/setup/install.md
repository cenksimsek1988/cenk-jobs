# Programs

`check_setup.py --all` says which are there. Install only what is missing and what the person agreed to, from these sources; an install accepts the program's licence.

| Program | Why | Windows | Mac | Linux |
|---|---|---|---|---|
| Python 3.11 or newer | runs every script | `winget install -e --id Python.Python.3.12` | `brew install python` | the distribution's `python3` |
| Google Chrome | prints CVs and letters; forms are filled in it | `winget install -e --id Google.Chrome` | `brew install --cask google-chrome` | google.com/chrome |
| pypdf | reads the person's PDFs | `python -m pip install pypdf` | `python3 -m pip install pypdf` | `sudo apt install python3-pypdf` |
| Poppler, optional | shows a PDF page as a picture: scans, a CV's layout | `winget install -e --id oschwartz10612.Poppler` | `brew install poppler` | `sudo apt install poppler-utils` |
| Google Drive for desktop, optional | keeps the main folder in Drive and on this computer | `winget install -e --id Google.GoogleDrive` | `brew install --cask google-drive` | none |

- A command with `sudo` or an administrator's window is the person's to run: give them the line.
- A new program is found only by a session started after the install.
- **Claude in Chrome** is the extension that lets Claude work in the person's Chrome: they add it from the Chrome Web Store, pin it, and sign in with the account they use for Claude. Chrome asks them for each new site.
- **cenk-base** is the plugin that keeps the profile. It comes with cenk-jobs; "cenk-base cannot be used" means: `/plugin install cenk-base@cenk`, then a new session. There but without `rules/common.md`, it is older than 0.8.0: `/plugin update cenk-base@cenk`.
