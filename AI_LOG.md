# AI assistance log

SI 507 · Tangxuan Zeng · ChatGPT/Codex

## November 16–22, 2026

I wrote two functions for displaying tables in Streamlit and built the Python data structures those functions used.

## November 27, 2026

I finished the charts and designed the Streamlit interface. This was the layout I started from when I later asked Codex to simplify the dashboard.

## December 1, 2026

- **Data.** I asked Codex to find a public wearable dataset so someone could try the app without uploading personal records. It found PMData and prepared the bundled Fitbit sample from participant p01.
- **Uploads and analysis.** Codex implemented the Apple Health upload and analysis workflow, including XML and ZIP parsing, daily aggregation, and period comparisons. It also implemented the final date index using binary search and prefix sums. I chose to leave the proposed AI chatbot out of the app.
- **UI revision.** I asked for shorter labels and a clearer way to switch views. Codex removed the taglines, shortened the coverage label to `Avg · 30/30 days`, and moved the three views into the main navigation.
- **Checks and write-up.** Codex tested the index against a direct scan. The initial suite passed 32 tests, and all three views were checked in a browser after the navigation change. Codex also helped edit the README, specification, and submission materials and prepared deployment instructions.
