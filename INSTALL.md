**English** · [Türkçe](KURULUM.md)

# Installation

The skill can be installed in two environments: **Claude Code** (on your computer) and
**claude.ai / Cowork** (in the browser). The skill itself is identical in both; only
the installation path differs.

Before or after installing, fill in
[`tez-atif-dogrulama/references/proje-yapilandirma.md`](tez-atif-dogrulama/references/proje-yapilandirma.md)
— if you skip this, the skill fills it in with you by asking questions on its first run.
(The template is in Turkish; you can answer in English.)

---

## Option A — Claude Code (recommended)

Claude Code accesses your thesis folder directly, so PDF scanning and script execution
run fastest here.

### A.1. Copy the skill folder

**To use it only in your thesis project** (recommended): copy the `tez-atif-dogrulama/`
folder into the `.claude/skills/` folder inside your thesis directory.

```bash
mkdir -p "/path/to/your-thesis/.claude/skills"
cp -R tez-atif-dogrulama "/path/to/your-thesis/.claude/skills/"
```

**To use it across all your projects:** copy it into the skills folder in your home
directory.

```bash
mkdir -p ~/.claude/skills
cp -R tez-atif-dogrulama ~/.claude/skills/
```

### A.2. Verify

Open Claude Code in your thesis folder and type:

> "Which skills do you have? Is tez-atif-dogrulama listed?"

or try it directly:

> "Verify the citations in Chapter 2."

Claude should invoke the skill on its own. If it does not, you can call it manually
with `/tez-atif-dogrulama`.

### A.3. Python requirements

The scripts run on standard Python 3. For PDF text extraction, at least **one** of the
following should be present (the script tries them in order):

```bash
# macOS
brew install poppler

# Ubuntu/Debian
sudo apt install poppler-utils

# Alternative (any platform)
pip install pymupdf
```

Optional, for scanned PDFs without a text layer:

```bash
pip install ocrmypdf
```

---

## Option B — claude.ai / Cowork

### B.1. Build the .skill package

A `.skill` file is a ZIP archive of the skill folder:

```bash
cd "this-repository-folder"
zip -r tez-atif-dogrulama.skill tez-atif-dogrulama
```

(On Windows: right-click the folder → *Compress*, then rename `.zip` to `.skill`.)

> Important: the ZIP root must contain the `tez-atif-dogrulama/` folder itself, not
> the files directly.

### B.2. Upload

1. On claude.ai open **Settings → Capabilities**.
2. Use **Upload skill** and select `tez-atif-dogrulama.skill`.
3. Start a new chat/Cowork session; when you say "verify my citations", the skill
   appears in the list and activates.

### B.3. File access

In Cowork, Claude cannot reach the thesis folder on your computer directly; at the
start of the session you need to add the relevant chapter files and the source PDFs to
the session (or connect your folder via Cowork's folder access). The skill knows this
and tells you which files it needs.

---

## Updating

When you update the repository (`git pull`), repeat the copy/packaging step. Your
`proje-yapilandirma.md` is the version you filled in — back it up before copying so
it is not overwritten.

## Uninstalling

- Claude Code: delete the `.claude/skills/tez-atif-dogrulama` folder.
- claude.ai: remove the skill under Settings → Capabilities.
