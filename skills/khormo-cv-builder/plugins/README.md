# Khormologia CV: distribution packages

## 1. Claude

| File | For |
|---|---|
| `claude-plugin/khormologia-cv.plugin` | Claude Desktop app (Cowork). Easiest for non-technical buyers |
| `claude-plugin/khormologia-cv-marketplace.zip` | Claude Code (terminal / VS Code) |
| `claude-plugin/khormologia-cv/` | Source. Push this folder to a private GitHub repo for auto-updates |

User data lives in the buyer's own folder, never in the plugin:
`master-profile.md` and `output/{company}/` (job, JSON, PDF). Updating the plugin never touches them.

Rebuild packages after editing the source:

```bash
cd claude-plugin/khormologia-cv && claude plugin validate . \
  && rm -f ../khormologia-cv.plugin && zip -qr ../khormologia-cv.plugin . -x "*.DS_Store" \
  && cd .. && rm -f khormologia-cv-marketplace.zip && zip -qr khormologia-cv-marketplace.zip khormologia-cv -x "*.DS_Store"
```

Bump `version` in `.claude-plugin/plugin.json` on each release.

### Buyer instructions: Claude Desktop

1. Download `khormologia-cv.plugin`.
2. In Claude Desktop, open Cowork and drop the file into the chat (or install it from the plugins settings). Accept the install.
3. Choose a folder for your CVs and say: "Build my master profile."
4. Then paste a job link and say: "Apply to this job."

### Buyer instructions: Claude Code

1. Unzip `khormologia-cv-marketplace.zip`.
2. In Claude Code, run:
   ```
   /plugin marketplace add ~/Downloads/khormologia-cv
   /plugin install khormologia-cv@khormologia
   ```
   (With private GitHub access instead: `/plugin marketplace add YOUR_ORG/khormologia-cv`.)
3. Open any folder for your CVs and say: "Build my master profile."

## 2. ChatGPT (Custom GPT)

Create once at chatgpt.com/gpts/editor:

1. **Instructions**: paste `chatgpt-gpt/instructions.txt`.
2. **Knowledge**: upload every file in `chatgpt-gpt/knowledge/`.
3. **Capabilities**: enable Web Search and Code Interpreter & Data Analysis.
4. **Conversation starters**: "Build my master profile", "Assess this job and make my CV", "Write a cover letter for this job".
5. Test with the sample profile, then share as **"Anyone with the link"** (not GPT Store).
6. Send the link to buyers in the purchase email.

Limits vs Claude version:
- Profile does not persist: buyer re-uploads `master-profile.md` each chat, or keeps it in a ChatGPT Project.
- Anyone with the link can use the GPT. There is no per-buyer access control.
