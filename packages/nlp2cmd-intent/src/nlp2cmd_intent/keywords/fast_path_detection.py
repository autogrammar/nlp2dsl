"""Fast-path intent detection helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence

from nlp2cmd_intent.keywords.fast_path_terms import (
    BROWSER_COMPLEX,
    BROWSER_CONTEXT_SIGNALS,
    BROWSER_PHRASE_PATTERNS,
    COMPOSE_SUBCOMMANDS,
    COMPOSE_VERBS,
    DOCKER_CONTAINER_ACTIONS,
    DOCKER_TERMS,
    K8S_NOT_RESOURCES,
    K8S_TERMS,
    K8S_VERBS,
    KUBECTL_COMMANDS,
    KUBECTL_SUBCOMMANDS,
    LIMIT_KEYWORDS,
    SHELL_TERMS,
    SQL_EXACT,
    SQL_NL,
    TABLE_NAME_KEYWORDS,
    USER_TABLE_KEYWORDS,
)
from nlp2cmd_intent.keywords.keyword_patterns import KeywordPatterns


@dataclass(frozen=True)
class FastPathHit:
    domain: str
    intent: str
    confidence: float
    entities: dict[str, Any] = field(default_factory=dict)
    matched_keyword: str = ""


ExplicitOverride = tuple[str, str, str, str]


_IMAGE_FILE = re.compile(r"\.(?:png|jpe?g|gif|svg|webp|bmp|ico|iso|img)\b")
_ARTICLE = re.compile(r"\b(?:the|this|that|my|an?)\s+(?=(?:files?|director(?:y|ies)|folders?|process(?:es)?)\b)")
_REQUEST_START = r"(?:(?:please|proszę|prosze)\s+)?"

_RESTART_ELSEWHERE = re.compile(
    r"\b(?:docker|kontener|container|compose|kubernetes|k8s|pod(?:y|s|a)?\b|deployment|daemonset|statefulset)"
)
_COMPUTER = re.compile(
    r"\s+(?:(?:the|my|this|mój|moj|ten|cały|caly)\s+)?(?:komputer|computer|s[iy]stem(?:u|em)?\b|serwer|server|maszyn|machine|laptop|host\b|pc\b)"
)
_EMPTY_TABLE = re.compile(
    rf"{_REQUEST_START}(?:(?:wyczyść|wyczysc|opróżnij|oproznij|clear|empty)\s+(?:the\s+)?(?:tabel[ęe]|table)\b"
    r"|(?:usuń|usun|skasuj)\s+wszystko\s+z\s+tabeli\b|delete\s+everything\s+from\s+(?:the\s+)?table\b)"
)


def has_term(text: str, term: str) -> bool:
    """Find a term that starts where a word starts.

    The ending may differ, so "delete file" also finds "delete files". But "move
    file" is not found in "remove file".
    """
    start = text.find(term)
    while start >= 0:
        if start == 0 or not (term[0].isalnum() and (text[start - 1].isalnum() or text[start - 1] == "_")):
            return True
        start = text.find(term, start + 1)
    return False


def normalize_url(raw: str) -> str:
    u = (raw or "").strip().strip('""')
    if not u:
        return u
    if u.startswith(("http://", "https://", "file://")):
        return u
    if u.startswith("www."):
        return f"https://{u}"
    if re.match(r"^[a-zA-Z0-9][\w\-\.]*\.[a-zA-Z]{2,}(?:/[^\s\'\"]*)?$", u):
        return f"https://{u}"
    return u


def match_explicit_overrides(
    overrides: Sequence[ExplicitOverride],
    text_normalized: str,
) -> Optional[FastPathHit]:
    for kw, domain, intent, matched_kw in overrides:
        if kw in text_normalized:
            return FastPathHit(domain=domain, intent=intent, confidence=0.95, matched_keyword=matched_kw)
    return None


def match_exact_commands(text_lower: str) -> Optional[FastPathHit]:
    _EXACT_COMMANDS = {
        "ps": ("shell", "list_processes"),
        "ls": ("shell", "list"),
        "top": ("shell", "list_processes"),
        "df": ("shell", "disk_usage"),
        "du": ("shell", "disk_usage"),
        "pwd": ("shell", "list"),
    }
    stripped = text_lower.strip()
    if stripped in _EXACT_COMMANDS:
        domain, intent = _EXACT_COMMANDS[stripped]
        return FastPathHit(domain=domain, intent=intent, confidence=0.95, matched_keyword=stripped)
    if re.fullmatch(r"cat(?:\s+[\w./~*-]+)", stripped) or re.match(r"cat\s+\S*[./]", stripped):
        return FastPathHit(domain="shell", intent="text_cat", confidence=0.95, matched_keyword="cat")
    return None


def _match_compose(text: str) -> Optional[FastPathHit]:
    """The subcommand of Docker Compose, not "up" for every mention of it."""
    tool = re.search(r"\b(?:docker[ -])?compose\b(?:\s+(?:-[fp]|--file|--project-name)[ =]\S+)*(?:\s+(\w+))?(.*)", text)
    if not tool:
        return None
    subcommand, rest = tool.groups()
    if subcommand not in COMPOSE_SUBCOMMANDS:
        before = re.sub(rf"^{_REQUEST_START}", "", text[: tool.start()])
        places = (before, f"{subcommand or ''}{rest}")
        subcommand = next(
            (name for place in places for verb, name in COMPOSE_VERBS if re.match(verb, place)), None
        )
        if subcommand is None:
            return None
    intent = "restart" if subcommand == "restart" else f"compose_{subcommand}"
    if intent == "compose_up" and "--build" in rest:
        intent = "compose_up_build"
    if intent == "compose_down" and re.search(r"\s(?:-v|--volumes)\b", rest):
        intent = "compose_down_volumes"
    return FastPathHit(domain="docker", intent=intent, confidence=0.95, matched_keyword=f"compose {subcommand}")


def _match_kubectl(text: str) -> Optional[FastPathHit]:
    """The subcommand of kubectl, not "get" for every command."""
    command = re.match(
        rf"{_REQUEST_START}kubectl\s+(?:(?:-n|--namespace|--context|--kubeconfig)[ =]\S+\s+)*"
        r"((\w[\w-]*)(?:\s+([a-z][a-z-]*))?.*)",
        text,
    )
    if not command or command[2] in {"get", "logs"}:
        return None
    request, name, argument = command.groups()
    if name not in KUBECTL_COMMANDS:
        return _match_k8s(request)  # the user's own words, for example "pokaż pody"
    intent = KUBECTL_SUBCOMMANDS.get(f"{name} {argument}") or KUBECTL_SUBCOMMANDS.get(name) or name
    return FastPathHit(domain="kubernetes", intent=intent, confidence=0.95, matched_keyword=f"kubectl {name}")


def _match_restart(text: str) -> Optional[FastPathHit]:
    """Restart a service. Only an explicit request restarts the computer."""
    verb = re.match(rf"{_REQUEST_START}(?:z?restartuj|restart|uruchom ponownie)\b(.*)", text)
    if not verb or _RESTART_ELSEWHERE.search(text):
        return None
    if _COMPUTER.match(verb[1]):
        return FastPathHit(domain="shell", intent="reboot", confidence=0.95, matched_keyword=verb[0])
    if not re.search(r"\w", verb[1]):  # nothing says what to restart
        return FastPathHit(domain="system_control", intent="restart", confidence=0.9, matched_keyword=verb[0])
    return FastPathHit(domain="shell", intent="service_restart", confidence=0.9, matched_keyword=verb[0])


def _match_empty_table(text: str) -> Optional[FastPathHit]:
    if hit := _EMPTY_TABLE.match(text):
        return FastPathHit(domain="sql", intent="truncate", confidence=0.95, matched_keyword=hit[0])
    return None


def _term_hit(
    text_lower: str,
    terms: Sequence[tuple[str, str]],
    *,
    domain: str,
    confidence: float,
) -> Optional[FastPathHit]:
    for kw, intent in terms:
        if has_term(text_lower, kw):
            return FastPathHit(domain=domain, intent=intent, confidence=confidence, matched_keyword=kw)
    return None


def _match_sql_exact(text_lower: str) -> Optional[FastPathHit]:
    for kw, intent in SQL_EXACT.items():
        if has_term(text_lower, kw):
            return FastPathHit(domain="sql", intent=intent, confidence=0.95, matched_keyword=kw)
    return None


def _match_docker(text_lower: str) -> Optional[FastPathHit]:
    if hit := _term_hit(text_lower, DOCKER_TERMS, domain="docker", confidence=0.9):
        return hit
    hit = _term_hit(text_lower, DOCKER_CONTAINER_ACTIONS, domain="docker", confidence=0.88)
    if hit and hit.intent == "rmi" and _IMAGE_FILE.search(text_lower):
        return None  # a picture or a disk image, not a Docker image
    return hit


def _k8s_entities(text_lower: str, intent: str) -> dict[str, Any]:
    if intent == "get" and "namespace" in text_lower:
        ns_match = re.search(r"namespace\s+(\S+)", text_lower)
        return {"namespace": ns_match.group(1)} if ns_match else {}
    if intent == "scale" and ("replik" in text_lower or "replica" in text_lower):
        replica_match = re.search(r"(\d+)\s+(?:replik|repliki|replicas)", text_lower)
        if replica_match:
            return {"replicas": replica_match.group(1)}
    return {}


def _k8s_verb(text_lower: str, resource: str) -> Optional[str]:
    """Intent of the verb at the start of a request about a Kubernetes resource."""
    if resource in K8S_NOT_RESOURCES:
        return None
    for pattern, intent in K8S_VERBS:
        if re.match(rf"\s*{_REQUEST_START}(?:kubectl\s+)?(?:{pattern})", text_lower):
            return intent
    return None


def _match_k8s(text_lower: str) -> Optional[FastPathHit]:
    for kw, intent in K8S_TERMS:
        if not has_term(text_lower, kw):
            continue
        if intent == "get":
            intent = _k8s_verb(text_lower, kw) or intent
        entities = _k8s_entities(text_lower, intent)
        return FastPathHit(
            domain="kubernetes",
            intent=intent,
            confidence=0.9,
            entities=entities,
            matched_keyword=kw,
        )
    return None


def _shell_find_entities(text_lower: str) -> dict[str, Any]:
    if not ("*" in text_lower or ".py" in text_lower or ".txt" in text_lower or ".json" in text_lower):
        return {}
    file_pattern_match = re.search(r"(\*\\\?[a-zA-Z0-9]+|\*[a-zA-Z0-9]+)", text_lower)
    if file_pattern_match:
        return {"pattern": file_pattern_match.group(1)}
    if ".py" in text_lower:
        return {"pattern": "*.py"}
    if ".txt" in text_lower:
        return {"pattern": "*.txt"}
    if ".json" in text_lower:
        return {"pattern": "*.json"}
    return {}


def _shell_intent_entities(text_lower: str, intent: str) -> dict[str, Any]:
    if intent == "find":
        return _shell_find_entities(text_lower)
    if intent == "process_kill":
        pid_match = re.search(r"(?:pid\s*)?(\d{2,})", text_lower)
        return {"pid": pid_match.group(1)} if pid_match else {}
    if intent == "create_dir":
        dir_match = re.search(r"(?:katalog|folder|directory)\s+([\w./_-]+)", text_lower)
        return {"directory": dir_match.group(1)} if dir_match else {}
    if intent == "permissions_chmod":
        entities: dict[str, Any] = {}
        perm_match = re.search(r"\b(\d{3,4})\b", text_lower)
        if perm_match:
            entities["permissions"] = perm_match.group(1)
        file_match = re.search(r"(?:pliku?\s+|of\s+|file\s+)([\w./_-]+)", text_lower)
        if file_match:
            entities["file"] = file_match.group(1)
        return entities
    if intent == "compress_tar":
        src_match = re.search(r"(?:folder|katalog|directory)\s+([\w./_-]+)", text_lower)
        return {"source": src_match.group(1)} if src_match else {}
    return {}


def _match_shell(text_lower: str) -> Optional[FastPathHit]:
    has_browser_context = any(has_term(text_lower, s) for s in BROWSER_CONTEXT_SIGNALS)
    text_lower = _ARTICLE.sub("", text_lower)
    for kw, intent in SHELL_TERMS.items():
        if not has_term(text_lower, kw):
            continue
        if kw == "skasuj" and _term_hit(text_lower, SQL_NL, domain="sql", confidence=0.85):
            continue  # "skasuj tabelę" is about a table, not a file
        if has_browser_context and intent in ("copy", "move", "remove"):
            continue
        entities = _shell_intent_entities(text_lower, intent)
        return FastPathHit(
            domain="shell",
            intent=intent,
            confidence=0.88,
            entities=entities,
            matched_keyword=kw,
        )
    return None


def _sql_nl_table_entities(text_lower: str, kw: str) -> dict[str, Any]:
    if kw in TABLE_NAME_KEYWORDS:
        table_match = re.search(rf"{re.escape(kw)}\s+(\w+)", text_lower)
        return {"table": table_match.group(1)} if table_match else {}
    if " tabeli " in text_lower or " table " in text_lower:
        table_match = re.search(r"(\w+)\s+tabeli|tabeli\s+(\w+)|(\w+)\s+table|table\s+(\w+)", text_lower)
        if table_match:
            table_name = next((group for group in table_match.groups() if group), None)
            if table_name:
                return {"table": table_name}
    if kw in USER_TABLE_KEYWORDS:
        return {"table": "users"}
    return {}


def _sql_nl_entities(text_lower: str, kw: str) -> dict[str, Any]:
    entities = _sql_nl_table_entities(text_lower, kw)
    if "gdzie" in text_lower or "where" in text_lower:
        where_match = re.search(r"(?:gdzie|where)\s+([^,.!?]+)", text_lower)
        if where_match:
            entities["where"] = where_match.group(1).strip()
    if kw in LIMIT_KEYWORDS:
        limit_match = re.search(r"(\d+)\s+(?:rekordów|rekordow|records|wierszy|rows)", text_lower)
        if limit_match:
            entities["limit"] = limit_match.group(1)
    return entities


def _match_sql_nl(text_lower: str) -> Optional[FastPathHit]:
    for kw, intent in SQL_NL:
        if not has_term(text_lower, kw):
            continue
        entities = _sql_nl_entities(text_lower, kw)
        return FastPathHit(
            domain="sql",
            intent=intent,
            confidence=0.85,
            entities=entities,
            matched_keyword=kw,
        )
    return None


def _browser_url_entities(text_lower: str) -> dict[str, Any]:
    url_match = re.search(r"\b(https?://[^\s'\"]+)", text_lower)
    if url_match:
        return {"url": normalize_url(url_match.group(1))}
    domain_in_text = re.search(
        r"\b([a-zA-Z0-9][\w\-]*\.(?:com|org|net|io|ai|dev|pl|app|co|de|uk|eu)(?:/[^\s'\"]*)?)",
        text_lower,
    )
    if domain_in_text:
        return {"url": normalize_url(domain_in_text.group(1))}
    return {}


def _match_browser_phrases(text_lower: str) -> Optional[FastPathHit]:
    for pattern, domain, intent in BROWSER_PHRASE_PATTERNS:
        if not re.search(pattern, text_lower):
            continue
        return FastPathHit(
            domain=domain,
            intent=intent,
            confidence=0.92,
            entities=_browser_url_entities(text_lower),
            matched_keyword=pattern,
        )
    return None


def _match_browser_complex(text_lower: str) -> Optional[FastPathHit]:
    for kw, domain, intent in BROWSER_COMPLEX:
        if not has_term(text_lower, kw):
            continue
        url_match = re.search(r"\b(https?://[^\s'\"]+)", text_lower)
        entities = {"url": normalize_url(url_match.group(1))} if url_match else {}
        return FastPathHit(domain=domain, intent=intent, confidence=0.95, entities=entities, matched_keyword=kw)
    return None


def _match_url_navigate(text_lower: str) -> Optional[FastPathHit]:
    url_match = re.search(r"\b(https?://[^\s'\"]+)", text_lower)
    if url_match:
        return FastPathHit(
            domain="browser",
            intent="navigate",
            confidence=0.95,
            entities={"url": normalize_url(url_match.group(1))},
        )
    www_match = re.search(r"\b(www\.[^\s'\"]+)", text_lower)
    if www_match:
        return FastPathHit(
            domain="browser",
            intent="navigate",
            confidence=0.92,
            entities={"url": normalize_url(www_match.group(1))},
        )
    domain_match = re.search(
        r"\b([a-zA-Z0-9][\w\-]*\.(?:com|org|net|io|ai|dev|pl|app|de|uk|eu|gov|edu|tv|co)(?:/[^\s'\"]*)?)\b",
        text_lower,
    )
    if domain_match:
        return FastPathHit(
            domain="browser",
            intent="navigate",
            confidence=0.9,
            entities={"url": normalize_url(domain_match.group(1))},
        )
    return None


def _match_browser_keywords(text_lower: str, patterns: KeywordPatterns) -> Optional[FastPathHit]:
    if any(has_term(text_lower, kw) for kw in patterns.fast_path_browser_keywords):
        return FastPathHit(domain="browser", intent="web_action", confidence=0.8)
    return None


def _match_search_keywords(text_lower: str, patterns: KeywordPatterns) -> Optional[FastPathHit]:
    if any(has_term(text_lower, kw) for kw in patterns.fast_path_search_keywords):
        return FastPathHit(domain="shell", intent="search_web", confidence=0.8)
    return None


def run_domain_fast_path_after_exact(
    text_lower: str,
    patterns: KeywordPatterns,
) -> Optional[FastPathHit]:
    matchers = (
        lambda: _match_sql_exact(text_lower),
        lambda: _match_docker(text_lower),
        lambda: _match_k8s(text_lower),
        lambda: _match_shell(text_lower),
        lambda: _match_sql_nl(text_lower),
        lambda: _match_browser_phrases(text_lower),
        lambda: _match_browser_complex(text_lower),
        lambda: _match_url_navigate(text_lower),
        lambda: _match_browser_keywords(text_lower, patterns),
        lambda: _match_search_keywords(text_lower, patterns),
    )
    for matcher in matchers:
        if hit := matcher():
            return hit
    return None


def fast_path_detect(
    text_lower: str,
    patterns: KeywordPatterns,
    *,
    domain_rules: bool = True,
) -> Optional[FastPathHit]:
    text_normalized = " ".join(text_lower.split())
    for matcher in (_match_compose, _match_kubectl, _match_restart, _match_empty_table):
        if hit := matcher(text_normalized):
            return hit
    if hit := match_explicit_overrides(patterns.explicit_overrides, text_normalized):
        return hit
    if hit := match_exact_commands(text_lower):
        return hit
    if not domain_rules:
        return None
    return run_domain_fast_path_after_exact(text_lower, patterns)
