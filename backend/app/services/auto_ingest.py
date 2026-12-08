
from pathlib import Path

from pypdf import PdfReader

from app.config import get_settings
from app.services.store import get_store
from app.utils.chunking import chunk_text, stable_id


def ingest_knowledge_base() -> int:
    """
    Automatically read and index PDF files from the knowledge_base folder.
    Already indexed documents are skipped.
    """

    backend_dir = Path(__file__).resolve().parents[2]
    knowledge_dir = backend_dir / "knowledge_base"

    knowledge_dir.mkdir(parents=True, exist_ok=True)

    settings = get_settings()
    store = get_store()

    pdf_files = sorted(knowledge_dir.glob("*.pdf"))

    if not pdf_files:
        print("[AutoIngest] No PDF files found.")
        return 0

    indexed_count = 0

    for pdf_path in pdf_files:
        try:
            print(f"[AutoIngest] Reading: {pdf_path.name}")

            reader = PdfReader(str(pdf_path))

            text_parts = []

            for page in reader.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_parts.append(page_text)

            content = "\n\n".join(text_parts).strip()

            if not content:
                print(f"[AutoIngest] No readable text: {pdf_path.name}")
                continue

            file_size = pdf_path.stat().st_size

            doc_id = stable_id(
                pdf_path.name,
                content[:200],
                str(file_size),
            )

            # Skip documents that are already indexed.
            if store.get_document(doc_id):
                print(f"[AutoIngest] Already indexed: {pdf_path.name}")
                continue

            chunks = chunk_text(
                content,
                chunk_size=settings.chunk_size,
                overlap=settings.chunk_overlap,
                document_id=doc_id,
                filename=pdf_path.name,
            )

            if not chunks:
                print(f"[AutoIngest] No chunks created: {pdf_path.name}")
                continue

            document = store.add_document(
                filename=pdf_path.name,
                content=content,
                chunks=chunks,
                size=file_size,
            )

            indexed_count += 1

            print(
                f"[AutoIngest] Indexed: {pdf_path.name} "
                f"({document['chunks']} chunks)"
            )

        except Exception as exc:
            print(f"[AutoIngest] Failed: {pdf_path.name}: {exc}")

    print(f"[AutoIngest] Newly indexed documents: {indexed_count}")

    return indexed_count
