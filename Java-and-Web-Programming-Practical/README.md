# VIBE

VIBE is a Flask based place and food discovery site. It serves the visitor pages, preference recommendations, searchable collections, saved places, and an analytics overview at `/admin`.

## Run locally

1. Install Python 3.10 or newer.
2. From this project directory, install the dependency:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Start the website:

   ```powershell
   .\start-vibe.bat
   ```

   Or run `python app.py` and open <http://127.0.0.1:8080/>. The activity overview is at <http://127.0.0.1:8080/admin>.

The main application code is in `app.py`. Keep the `css`, `js`, `images`, and `src/main/resources/datasets` folders alongside it; the application loads its styling, scripts, images, and listing data from those paths. `data/vibe_activity.sqlite3` is created automatically to store preference submissions locally.

## GitHub and hosting

Commit the source files and datasets to GitHub. GitHub Pages only hosts static files and does not run the Flask backend, so use a Python capable host to run the complete app. Set `VIBE_SECRET_KEY` to a private random value in the host's environment before exposing the app publicly. The default key is for local development only.

## Main visitor flows

- `/`, `/curate`, `/savor`, `/escape`, and `/search` browse and search the datasets.
- `/vibe` accepts preferences and redirects to personalized recommendations.
- Place detail pages can save and remove places through `/shortlist`.
- `/admin` summarizes dataset and submission activity and supports submission filters.
