"""Terms match whole words, and the verb decides what happens to a resource (PLF-160)."""

import pytest

from nlp2cmd_intent.keywords.fast_path_detection import fast_path_detect, has_term
from nlp2cmd_intent.keywords.keyword_patterns import KeywordPatterns


@pytest.fixture(scope="module")
def patterns():
    return KeywordPatterns()


@pytest.mark.parametrize(
    ("text", "term", "found"),
    [
        ("move file a.txt", "move file", True),
        ("remove file a.txt", "move file", False),
        ("remove file a.txt and move file b.txt", "move file", True),
        ("delete files", "delete file", True),
        ("list pods", " pods", True),
        ("save to .env", ".env", True),
        ("my_kill 1", "kill ", False),
        ("użyj żkill 1", "kill ", False),
    ],
)
def test_a_term_starts_where_a_word_starts(text, term, found):
    assert has_term(text, term) is found


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("remove file a.txt", "shell/remove"),
        ("move file a.txt to b.txt", "shell/move"),
        ("delete the file a.txt", "shell/remove"),
        ("cat a.txt", "shell/text_cat"),
        ("cat /etc/hosts", "shell/text_cat"),
        ("delete file monkey.txt", "shell/remove"),
        ("skasuj plik a.txt", "shell/remove"),
        ("skasuj tabelę users", "sql/drop_table"),
        ("restart container web", "docker/restart"),
        ("start container web", "docker/start"),
        ("usuń obraz nginx", "docker/rmi"),
        ("remove image nginx", "docker/rmi"),
        ("docker rmi nginx", "docker/rmi"),
        ("docker rm web", "docker/remove"),
        ("delete pod nginx", "kubernetes/delete"),
        ("proszę usuń deployment web", "kubernetes/delete"),
        ("kubectl delete pod nginx", "kubernetes/delete"),
        ("restart deployment web", "kubernetes/rollout_restart"),
        ("zrestartuj deployment web", "kubernetes/rollout_restart"),
        ("kubectl rollout restart deployment web", "kubernetes/rollout_restart"),
        ("edytuj deployment web", "kubernetes/edit"),
        ("describe namespace test", "kubernetes/describe"),
        ("logs of pod nginx", "kubernetes/logs"),
        ("skaluj deployment web do 3", "kubernetes/scale"),
        ("pokaż deployment web", "kubernetes/get"),
        ("kubectl get pods", "kubernetes/get"),
    ],
)
def test_intent(patterns, text, expected):
    hit = fast_path_detect(text, patterns)
    assert hit and f"{hit.domain}/{hit.intent}" == expected


@pytest.mark.parametrize(
    "text",
    ["do not delete pod nginx", "nie usuwaj deployment web", "show pods to delete", "remove old cluster notes"],
)
def test_nothing_is_deleted_without_a_verb_at_the_start(patterns, text):
    hit = fast_path_detect(text, patterns)
    assert hit is None or hit.intent != "delete"


@pytest.mark.parametrize("text", ["skill list", "browse documents", "usuń obraz tlo.png", "cat food recipes"])
def test_part_of_a_word_or_another_meaning_is_not_a_command(patterns, text):
    hit = fast_path_detect(text, patterns)
    assert hit is None or hit.intent not in {"process_kill", "select", "rmi", "text_cat"}
