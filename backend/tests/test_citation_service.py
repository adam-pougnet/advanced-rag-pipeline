from app.schemas.query import RetrievalResult
from app.services.citation_service import CitationService


def test_citation_panel_uses_retrieval_metadata():
    service = CitationService()
    citations = service.build_citations(
        [
            RetrievalResult(
                chunk_id="chunk-1",
                document_id="doc-1",
                document_name="employee_handbook.pdf",
                page_number=12,
                section_title="Security Training",
                chunk_text="Employees complete security training before system access.",
                final_score=0.91,
            )
        ]
    )

    assert citations[0].id == 1
    assert citations[0].document_name == "employee_handbook.pdf"
    assert citations[0].page_number == 12
    assert citations[0].score == 0.91


def test_citation_coverage_counts_cited_sentences():
    service = CitationService()

    coverage = service.citation_coverage("Training is required. Access is granted after completion. [1]")

    assert coverage == 0.5
