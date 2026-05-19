from app.models.schemas import ContentKind, SourceItem, TopicCategory
from app.services.collector import deduplicate_items


def test_deduplicate_items_removes_duplicates() -> None:
    first = SourceItem(
        title="Regulatory Shift in Fintech",
        summary="A",
        url="https://example.com/a",
        source="NewsAPI",
        topic=TopicCategory.regulatory,
        kind=ContentKind.news,
    )
    duplicated = SourceItem(
        title="Regulatory Shift in Fintech!",
        summary="B",
        url="https://example.com/a?ref=1",
        source="RSS",
        topic=TopicCategory.regulatory,
        kind=ContentKind.news,
    )
    unique = deduplicate_items(items=[first, duplicated])
    assert len(unique) == 1

