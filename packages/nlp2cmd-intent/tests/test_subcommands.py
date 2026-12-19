"""A request never selects the opposite of what it says (NLP-020)."""

import pytest

from nlp2cmd_intent.keywords.keyword_detector import KeywordIntentDetector


@pytest.fixture(scope="module")
def detector():
    return KeywordIntentDetector()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("docker compose up", "docker/compose_up"),
        ("docker compose up --build", "docker/compose_up_build"),
        ("docker compose down", "docker/compose_down"),
        ("docker-compose down -v", "docker/compose_down_volumes"),
        ("docker compose -f prod.yml down", "docker/compose_down"),
        ("docker compose stop", "docker/compose_stop"),
        ("docker compose restart", "docker/restart"),
        ("docker compose logs web", "docker/compose_logs"),
        ("please stop docker compose", "docker/compose_stop"),
        ("zatrzymaj docker compose", "docker/compose_stop"),
        ("pokaż logi docker compose", "docker/compose_logs"),
        ("uruchom docker compose", "docker/compose_up"),
        ("docker compose", "docker/compose_up"),
        ("docker compose usuń", "docker/compose_down"),
        ("docker compose zatrzymaj web", "docker/compose_stop"),
        ("docker compose uruchom ponownie", "docker/restart"),
        ("docker compose uruchom", "docker/compose_up"),
        ("docker compose pokaż logi", "docker/compose_logs"),
        ("docker compose pokaż", "docker/compose_ps"),
        ("pokaż docker compose", "docker/compose_ps"),
        ("docker compose ls", "docker/compose_ls"),
        ("kill container web", "docker/stop"),
        ("zabij kontener web", "docker/stop"),
    ],
)
def test_docker(detector, text, expected):
    result = detector.detect(text)
    assert f"{result.domain}/{result.intent}" == expected


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("kubectl get pods", "get"),
        ("kubectl apply -f a.yaml", "apply"),
        ("kubectl drain node1", "drain"),
        ("kubectl delete pod web", "delete"),
        ("kubectl rollout undo deployment/web", "rollout_undo"),
        ("kubectl rollout restart deployment web", "rollout_restart"),
        ("kubectl top pods", "top_pods"),
        ("kubectl create namespace test", "namespace_create"),
        ("kubectl create -f a.yaml", "create"),
        ("kubectl config view", "config_view"),
        ("kubectl logs web", "logs"),
        ("kubectl -n prod delete pod web", "delete"),
        ("kubectl -n prod get pods", "get"),
        ("kubectl pokaż pody", "get"),
        ("kubectl list pods", "get"),
        ("kubectl pods", "get"),
        ("kubectl remove pod web", "delete"),
        ("proszę kubectl usuń pod web", "delete"),
        ("kubectl skaluj deployment web do 3", "scale"),
        ("kubectl restart deployment web", "rollout_restart"),
        ("kubectl logi pod web", "logs"),
    ],
)
def test_kubectl(detector, text, intent):
    result = detector.detect(text)
    assert (result.domain, result.intent) == ("kubernetes", intent)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("restart serwis nginx", "shell/service_restart"),
        ("zrestartuj usługę nginx", "shell/service_restart"),
        ("restart the nginx service", "shell/service_restart"),
        ("uruchom ponownie nginx", "shell/service_restart"),
        ("zrestartuj usługę server apache2", "shell/service_restart"),
        ("restart", "system_control/restart"),
        ("uruchom ponownie", "system_control/restart"),
        ("restart the computer", "shell/reboot"),
        ("proszę zrestartuj system", "shell/reboot"),
        ("restartuj sistem", "shell/reboot"),  # typing error
        ("uruchom ponownie komputer", "shell/reboot"),
        ("reboot", "system_control/reboot"),
        ("restart container web", "docker/restart"),
        ("restart deployment web", "kubernetes/rollout_restart"),
    ],
)
def test_only_an_explicit_request_restarts_the_computer(detector, text, expected):
    result = detector.detect(text)
    assert f"{result.domain}/{result.intent}" == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("wyczyść tabelę users", "sql/truncate"),
        ("usuń wszystko z tabeli users", "sql/truncate"),
        ("clear the table users", "sql/truncate"),
        ("wyczyść ekran", "system_control/clear"),
        ("pokaż dane z tabeli users", "sql/select"),
    ],
)
def test_emptying_a_table(detector, text, expected):
    result = detector.detect(text)
    assert f"{result.domain}/{result.intent}" == expected
