from pathlib import Path

from core.knowledge.external.wordnet import WordNet


ROOT = (
    Path(__file__).resolve().parents[1]
    / "resources"
    / "normalized"
    / "oewn2025"
    / "oewn2025"
)


def test_wordnet_resource_exists():
    assert ROOT.exists()
    assert (ROOT / "index.noun").exists()
    assert (ROOT / "data.noun").exists()


def test_architecture_lookup():
    wordnet = WordNet(ROOT)

    results = wordnet.lookup("architecture")

    assert results
    assert len(results) >= 4

    synset_ids = {
        result["synset_id"]
        for result in results
    }

    assert "00610530-n" in synset_ids
    assert "02115459-n" in synset_ids
    assert "04305115-n" in synset_ids
    assert "05510482-n" in synset_ids


def test_architecture_has_definitions():
    wordnet = WordNet(ROOT)

    results = wordnet.lookup(
        "architecture",
        pos="noun",
    )

    assert results

    for result in results:
        assert result["part_of_speech"] == "noun"
        assert result["gloss"]


def test_pos_filter():
    wordnet = WordNet(ROOT)

    nouns = wordnet.lookup(
        "architecture",
        pos="noun",
    )

    assert nouns
    assert all(
        item["part_of_speech"] == "noun"
        for item in nouns
    )


def test_missing_word_returns_empty():
    wordnet = WordNet(ROOT)

    assert wordnet.lookup(
        "thisworddoesnotexistindictionary"
    ) == []


def test_synsets():
    wordnet = WordNet(ROOT)

    synsets = wordnet.synsets(
        "architecture",
        pos="noun",
    )

    assert "00610530-n" in synsets


def test_provenance():
    wordnet = WordNet(ROOT)

    provenance = wordnet.provenance()

    assert provenance["source"] == "Open English WordNet"
    assert provenance["local_only"] is True
    assert provenance["role"] == "external_reference_knowledge"
