---
name: RefineStudyNotes
description: Reads the active NotebookLM notebook, extracts key concepts, and generates a character-accurate dialogue-style script (strictly under 450 words), saved to src/refined_script.txt.
---

# RefineStudyNotes Skill

## Purpose
Convert dense study notes or research from NotebookLM into an entertaining, character-voiced monologue script — ready to feed directly into the voice synthesis pipeline (Module 1: The Mouth).

## When to Trigger
Triggered when the user says `@RefineStudyNotes for [Character Name]` or asks to "refine notes" / "make a script" from their NotebookLM content.

---

## Step-by-Step Instructions

### Step 1 — List notebooks and find the active one
Use `mcp_notebooklm-mcp-server_notebook_list` to list all notebooks.
Pick the most recently modified one, OR if the user specifies a notebook name, find it by title.

### Step 2 — Get notebook content
Call `mcp_notebooklm-mcp-server_notebook_get` with the chosen `notebook_id` to retrieve sources.
Then call `mcp_notebooklm-mcp-server_notebook_query` with a broad query like:
> "What are the key concepts, arguments, and facts covered in this notebook? Give me a dense summary."

### Step 3 — Extract key technical concepts
From the query response, extract 3–5 core concepts or arguments. These are the "beats" the script must cover. Examples:
- A geopolitical trap or military strategy
- A software architectural pattern
- A historical analogy or cautionary tale

### Step 4 — Write the character script
Generate a dialogue-style monologue (NOT a Q&A, just a solo rant/explanation) in the voice of the requested character.

**Character profiles:**

**Peter Griffin** (from Family Guy):
- Opens with "Holy crap!" or a rambling non-sequitur comparison
- Explains serious topics through absurd analogies (sports, fast food, TV shows)
- Uses his signature laughing stutter: "hehehe"
- Frequently references Lois, Meg, or Quahog
- Ends with a panicked, breathless punchline
- Tone: Chaotic, dumb-but-surprisingly-insightful, funny

**Generic Character fallback:**
- Keep the tone casual and conversational
- Use simple language, short punchy sentences
- Add personality via exclamations, repetition, and humor

**Hard constraints:**
- ✅ Strictly UNDER 450 words (count before saving)
- ✅ Must cover all 3–5 extracted key concepts
- ✅ Single uninterrupted monologue (no narration tags like "[laughs]")
- ✅ No meta-commentary ("In this script..." etc.)

### Step 5 — Save the output
Write the final script to `src/refined_script.txt` in the project root using `write_to_file`.
Overwrite if the file already exists.

### Step 6 — Report back
Tell the user:
- The notebook used
- The key concepts extracted
- The word count of the output script
- Confirmation that `src/refined_script.txt` was saved
