import os
import frontmatter
from pathlib import Path
from pypdf import PdfReader
from app.config import DOCS_PATH


def load_documents(docs_path: Path = DOCS_PATH) -> list[dict]:
    """
    Walk docs_path, parse every .md and .pdf file.
    Returns a list of dicts with keys: filename, title, content, filepath
    """
    documents = []

    md_files = sorted(docs_path.rglob("*.md"))
    pdf_files = sorted(docs_path.rglob("*.pdf"))
    files = [*md_files, *pdf_files]

    if not files:
        print(f"Warning: no .md or .pdf files found in {docs_path}")
        return documents

    for filepath in files:
        try:
            if filepath.suffix.lower() == ".pdf":
                title, content = _load_pdf(filepath)
            else:
                title, content = _load_markdown(filepath)

            if not content:
                print(f"Skipping empty file: {filepath.name}")
                continue

            documents.append({
                "filename": filepath.name,
                "filepath": str(filepath),
                "title": title,
                "content": content,
            })

        except Exception as e:
            print(f"Error loading {filepath.name}: {e}")
            continue

    print(f"Loaded {len(documents)} documents from {docs_path}")
    return documents


def _load_markdown(filepath: Path) -> tuple[str, str]:
    post = frontmatter.load(filepath)
    title = (
        post.metadata.get("title")
        or _extract_title_from_content(post.content)
        or _title_from_filename(filepath)
    )
    return title, post.content.strip()


def _load_pdf(filepath: Path) -> tuple[str, str]:
    reader = PdfReader(str(filepath))
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            pages.append(f"[Page {page_number}]\n{text}")

    return _title_from_filename(filepath), "\n\n".join(pages).strip()


def _extract_title_from_content(content: str) -> str | None:
    """Pull the first # heading from the markdown as the title."""
    for line in content.splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    return None


def _title_from_filename(filepath: Path) -> str:
    return filepath.stem.replace(".pdf", "").replace("-", " ").replace("_", " ").title()
