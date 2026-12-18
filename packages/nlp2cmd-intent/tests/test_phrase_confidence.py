"""A phrase is recognized no matter how many synonyms its intent has (NLP-019)."""

import pytest

from nlp2cmd_intent.keywords.keyword_detector import KeywordIntentDetector


@pytest.fixture(scope="module")
def detector():
    return KeywordIntentDetector()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("system prune", "docker/prune"),
        ("storage devices", "utility/sys_lsblk"),
        ("porównaj zmiany", "utility/git_diff"),
        ("how much space", "shell/disk"),
        ("Please, system prune!", "docker/prune"),
        ("restart serwis", "shell/service_restart"),  # not "restart": reboot
        ("wyczyść tabelę", "sql/truncate"),  # not "wyczyść": clear the terminal
        ("proszę śledź log", "text_processing/tail"),
    ],
)
def test_a_whole_phrase_is_enough(detector, text, expected):
    result = detector.detect(text)
    assert (result.matched, f"{result.domain}/{result.intent}") == (True, expected)


@pytest.mark.parametrize(
    "text",
    [
        "cpu",  # one word is too general
        "please cpu",
        "usuń nieużywane app.py",  # the rest of the request would be ignored
        "search file nginx",
    ],
)
def test_a_part_of_a_request_does_not_decide(detector, text):
    assert not detector.detect(text).matched


def test_more_synonyms_do_not_weaken_a_phrase():
    synonyms = ["frob the thing"] + [f"synonym number {n}" for n in range(50)]
    detector = KeywordIntentDetector(custom_patterns={"shell": {"frobnicate": synonyms}})
    result = detector.detect("frob the thing")
    assert (result.matched, result.intent) == (True, "frobnicate")


def test_a_recognized_request_keeps_its_result(detector):
    result = detector.detect("remove file a.txt")
    assert (result.domain, result.intent) == ("shell", "remove")
