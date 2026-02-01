# Blog Pages (Test)

Two simple blogging pages for quick testing:

- `js-blog/index.html` — plain JavaScript single-file blog using localStorage
- `py-blog/app.py` — minimal Flask app (in-memory posts)

How to run:

JS page: open `js-blog/index.html` in a browser.

Python page:

```bash
cd py-blog
python -m venv .venv
.\.venv\Scripts\activate  # on Windows
pip install -r requirements.txt
python app.py
# then browse http://127.0.0.1:5000
```
