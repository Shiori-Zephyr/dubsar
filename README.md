# dubsar

A small GUI tool that extracts chapter timestamps from YouTube videos. Paste a URL, get a formatted chapter list.

Built with [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) and [yt-dlp](https://github.com/yt-dlp/yt-dlp).

## Features

- Extracts chapter titles and timestamps from any YouTube video
- Three output formats: `0:00 Title`, `1. Title 0:00`, `0:00 – Title`
- Falls back to video description if no chapters are found
- Copy to clipboard or save as `.txt`

## Requirements

- Python 3.10+
- `customtkinter`
- `yt-dlp`

## Installation

```bash
pip install customtkinter yt-dlp
```

## Usage

```bash
python dubsar.py
```

Paste a YouTube URL into the input field, hit **Fetch** (or press Enter), and the chapters will appear in the text area below. Use the radio buttons to switch between formats, then copy or save the result.


