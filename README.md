# Chabad Article Content Extractor

A Python web-scraping project that collects article links from a Chabad Library index page, extracts the main article content, and exports the results into a single HTML document.

The script is designed for Chabad Library series or catalog pages whose article links follow the site's `/library/.../aid/.../jewish/...htm` URL pattern.

## Features

- Collects article links from a starting index page.
- Removes URL fragments and skips duplicate links and the index page itself.
- Visits each candidate article and waits for its article body to load.
- Extracts headings, paragraphs, list items, and blockquotes from the main article area.
- Preserves Hebrew paragraphs with right-to-left text direction.
- Adds a heading and a page break between successfully extracted articles.
- Exports the combined content, successful article URLs, and URLs that raised scraping errors.

## Project structure

```text
FMproject/
├── main.py
├── README.md
└── requirements.txt
```

## Requirements

- Python 3
- Google Chrome installed on the computer
- The Python packages listed in [requirements.txt](requirements.txt)
- An internet connection

## Installation

Clone the repository:

```bash
git clone https://github.com/RachelYu132465/FMproject.git
cd FMproject
```

(Optional) Create and activate a virtual environment.

**Windows (Command Prompt):**

```bat
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

## Configuration

Open `main.py` and update the settings near the top of the file:

```python
START_URL = "https://www.chabad.org/library/tanya/tanya_cdo/aid/460068/jewish/Likutei-Amarim.htm"

OUTPUT_HTML = "Chabad_Inner_Content.html"
OUTPUT_URLS_TXT = "Collected_Article_URLs.txt"
FAILED_URLS_TXT = "Failed_URLs.txt"
```

- `START_URL`: the Chabad Library index or series page from which article links are collected.
- `OUTPUT_HTML`: the combined HTML output file.
- `OUTPUT_URLS_TXT`: a text file containing URLs for articles with extracted content.
- `FAILED_URLS_TXT`: a text file containing URLs that raised an exception during processing. This file is written only when such errors occur.

The link collector currently targets article URLs under `www.chabad.org/library/` that contain an `aid` identifier and end in `.htm`. A different website or URL structure may require changes to the filtering expression in `collect_links_from_index()`.

## Run

Run the script from the project directory:

```bash
python main.py
```

The script opens a Chrome browser through Undetected ChromeDriver, loads the index page, and processes the collected article links one by one. It prints progress and extraction results in the terminal.

If the website displays a verification or challenge page, follow the site's permitted verification process in the opened browser. The script uses explicit wait timeouts, so a page that does not load the expected links or article body may be skipped or recorded as a failure.

## Output files

The files are written to the current working directory:

| File | Description |
|---|---|
| `Chabad_Inner_Content.html` | Combined article content, with article headings, Hebrew right-to-left paragraphs, and page-break styling. |
| `Collected_Article_URLs.txt` | URLs of pages from which article content was successfully extracted. |
| `Failed_URLs.txt` | URLs that raised an exception during processing. Created only when the script records failures. |

Open `Chabad_Inner_Content.html` in a web browser to review the extracted content. The HTML includes basic print page-break styling, which may also be useful when printing or saving it from a browser.

## Current behavior and limitations

- The script collects links found on the configured starting page; it does not recursively crawl links from every article.
- It does not currently handle pagination or automatically discover additional index pages.
- Only pages matching the configured Chabad Library URL pattern are considered.
- Pages without extractable article content are skipped. They are not added to `Failed_URLS.txt` unless an exception is raised.
- The output contains extracted text and basic formatting, not the original page layout, images, or interactive elements.
- The script does not currently provide command-line arguments, a graphical interface, or automated tests.
- Output files are written relative to the directory from which the script is run.

## Responsible use

Use the tool in accordance with Chabad.org's terms, applicable copyright rules, and the website's access policies. Keep request volume reasonable and use extracted material in ways you are authorized to use it.
