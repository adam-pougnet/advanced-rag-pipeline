from app.services.chunking_service import ChunkingService
from app.utils.file_parsing import ParsedPage


def test_chunking_preserves_heading_and_page_metadata():
    service = ChunkingService()
    pages = [
        ParsedPage(
            page_number=2,
            text="""
            Security Training

            Employees must complete security training before accessing internal systems.
            Managers verify completion during onboarding.
            """,
        )
    ]

    chunks = service.chunk_pages(pages)

    assert chunks
    assert chunks[0].page_number == 2
    assert chunks[0].section_title == "Security Training"
    assert "security training" in chunks[0].text.lower()
    assert chunks[0].parent_id
