# AI assistance log

Tangxuan Zeng · SI 507  
Tool used: ChatGPT/Codex

## November 16–22, 2026 — Table prototype

I wrote two Streamlit table functions and the Python data structures that supplied their rows.

## November 27, 2026 — Charts and layout

I completed the charts and designed the Streamlit interface for the prototype.

## December 1, 2026 — Data integration and testing

I wanted the dashboard to work with either a personal Apple Health export or a public example. I dropped the chatbot idea to keep the project focused on exploring the records.

I asked Codex to find a public dataset. It found PMData and prepared participant p01 as the bundled example. For the submitted app, Codex implemented the upload workflow, including XML/ZIP parsing and daily aggregation. It implemented period comparisons using a sorted date index and prefix sums, and checked the results against a direct scan.

After trying the dashboard, I asked for three visible navigation choices and a shorter coverage label. Codex made those edits and checked each view in a browser. The initial test run passed 32 tests. Codex also helped edit the README and specification and prepared deployment instructions.
