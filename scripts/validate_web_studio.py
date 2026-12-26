from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VIBE_DIR = ROOT / ".vibe"
AGENTS_DIR = VIBE_DIR / "agents"
PROMPTS_DIR = VIBE_DIR / "prompts"
SKILLS_DIR = VIBE_DIR / "skills"
WEB_STUDIO_DIR = VIBE_DIR / "web-studio"

EXPECTED_AGENTS: dict[str, dict[str, Any]] = {
    "web-director": {
        "agent_type": "agent",
        "skill": "web-orchestration",
        "tools": {"ask_user_question", "bash", "grep", "read_file", "skill", "search_replace", "task", "todo", "webfetch", "websearch", "write_file"},
        "ask": {"bash", "search_replace", "write_file"},
    },
    "ux-strategist": {
        "agent_type": "subagent",
        "skill": "ux-strategy",
        "tools": {"read_file", "skill"},
        "ask": set(),
    },
    "art-director": {
        "agent_type": "subagent",
        "skill": "art-direction",
        "tools": {"read_file", "skill"},
        "ask": set(),
    },
    "content-seo": {
        "agent_type": "subagent",
        "skill": "content-seo",
        "tools": {"read_file", "skill"},
        "ask": set(),
    },
    "frontend-engineer": {
        "agent_type": "subagent",
        "skill": "frontend-production",
        "tools": {"read_file", "skill", "search_replace", "write_file", "bash"},
        "ask": {"bash", "search_replace", "write_file"},
    },
    "motion-assets": {
        "agent_type": "subagent",
        "skill": "motion-assets",
        "tools": {"read_file", "skill", "search_replace", "write_file", "bash"},
        "ask": {"bash", "search_replace", "write_file"},
    },
    "qa-reviewer": {
        "agent_type": "subagent",
        "skill": "visual-qa",
        "tools": {"read_file", "skill", "bash"},
        "ask": {"bash"},
    },
}

EXPECTED_RESPONSIBLES = {
    "COORD-01": "web-director",
    "COORD-02": "web-director",
    "COORD-03": "web-director",
    "COORD-04": "web-director",
    "COORD-05": "web-director",
    "UX-01": "ux-strategist",
    "UX-02": "ux-strategist",
    "UX-03": "ux-strategist",
    "UX-04": "ux-strategist",
    "ART-01": "art-director",
    "ART-02": "art-director",
    "ART-03": "art-director",
    "ART-04": "art-director",
    "ART-05": "art-director",
    "ART-06": "art-director",
    "CONTENT-01": "content-seo",
    "CONTENT-02": "content-seo",
    "CONTENT-03": "content-seo",
    "CONTENT-04": "content-seo",
    "FRONT-01": "frontend-engineer",
    "FRONT-02": "frontend-engineer",
    "FRONT-03": "frontend-engineer",
    "FRONT-04": "frontend-engineer",
    "FRONT-05": "frontend-engineer",
    "MOTION-01": "motion-assets",
    "MOTION-02": "motion-assets",
    "MOTION-03": "motion-assets",
    "MOTION-04": "motion-assets",
    "MOTION-05": "motion-assets",
    "QA-01": "qa-reviewer",
    "QA-02": "qa-reviewer",
    "QA-03": "qa-reviewer",
    "QA-04": "qa-reviewer",
    "QA-05": "qa-reviewer",
}

REQUIRED_TOP_LEVEL = {
    "agent_type",
    "display_name",
    "description",
    "system_prompt_id",
    "enabled_skills",
    "enabled_tools",
    "tools",
}
FORBIDDEN_SUBAGENT_KEYS = {"mcp_servers", "connectors", "plugins", "github_app", "websearch", "webfetch"}
FORBIDDEN_PUBLICATION_KEYS = {"publish", "publishing", "deploy", "deployment", "auto_publish", "auto_deploy", "automatic_delivery"}
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"(?im)^\s*(?:api_key|api_secret|access_token|auth_token|client_secret|password)\s*=\s*[\"'][^\"']{8,}[\"']"),
]
SECRET_FILENAMES = {".env", "credentials.json", "id_rsa", "id_ed25519"}
MATRIX_HEADERS = [
    "Identifiant de la compétence",
    "Compétence extraite de la source",
    "Agent responsable unique",
    "Agents contributeurs",
    "Skill concernée",
    "Entrée nécessaire",
    "Livrable attendu",
    "Chevauchements interdits",
]
ART_MARKERS = [
    "dégradés violets ou bleus génériques",
    "glassmorphism systématique",
    "grille de trois cartes identiques répétées",
    "titres gras centrés systématiquement",
    "lorem ipsum",
    "palette limitée et justifiée",
    "interligne cible d’au moins 1,5",
    "composants cohérents",
]
CAPTURE_MARKERS = [
    "1440×900",
    "768×900",
    "390×844",
    "deviceScaleFactor = 1",
    "qualité environ 70",
    "captures viewport privilégiées",
    "4000 px",
    "1200 px",
    "6 images analysées par tour",
    "métriques DOM",
]
STRONG_CAPTURE_MARKERS = CAPTURE_MARKERS[:9]


def normalized(value: str) -> str:
    return value.casefold().replace("’", "'")


def read_text(path: Path, errors: list[str]) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        errors.append(f"Lecture impossible de {path.relative_to(ROOT)} : {exc}")
        return ""


def parse_scalar(value: str, path: Path, errors: list[str]) -> str:
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            errors.append(f"YAML invalide dans {path.relative_to(ROOT)} : {exc}")
            return ""
        if not isinstance(parsed, str):
            errors.append(f"Scalaire YAML non textuel dans {path.relative_to(ROOT)}")
            return ""
        return parsed
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if not value or value[0] in "[]{}&*!|>'%@`" or ": " in value or " #" in value:
        errors.append(f"Scalaire YAML non pris en charge dans {path.relative_to(ROOT)} : {value}")
        return ""
    return value


def parse_frontmatter(path: Path, errors: list[str]) -> dict[str, str]:
    text = read_text(path, errors)
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        errors.append(f"Frontmatter YAML absent dans {path.relative_to(ROOT)}")
        return {}
    end = next((index for index in range(1, len(lines)) if lines[index].strip() == "---"), None)
    if end is None:
        errors.append(f"Frontmatter YAML non terminé dans {path.relative_to(ROOT)}")
        return {}
    metadata: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        if line[:1].isspace():
            errors.append(f"Indentation YAML non prise en charge dans {path.relative_to(ROOT)} : {line}")
            continue
        key, separator, value = line.partition(":")
        if not separator or key not in {"name", "description"}:
            errors.append(f"Clé YAML inattendue dans {path.relative_to(ROOT)} : {line}")
            continue
        if key in metadata:
            errors.append(f"Clé YAML dupliquée {key} dans {path.relative_to(ROOT)}")
            continue
        metadata[key] = parse_scalar(value.strip(), path, errors)
    return metadata


def walk_values(value: Any, path: str = ""):
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            yield child_path, key, child
            yield from walk_values(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk_values(child, f"{path}[{index}]")
    else:
        yield path, "", value


def validate_agents(errors: list[str]) -> dict[str, dict[str, Any]]:
    loaded: dict[str, dict[str, Any]] = {}
    files = sorted(AGENTS_DIR.glob("*.toml")) if AGENTS_DIR.is_dir() else []
    if len(files) != 7:
        errors.append(f"Exactement 7 fichiers d’agents requis, {len(files)} trouvé(s)")
    expected_files = {f"{name}.toml" for name in EXPECTED_AGENTS}
    actual_files = {path.name for path in files}
    if actual_files != expected_files:
        errors.append(f"Fichiers d’agents inattendus ou manquants : {sorted(actual_files ^ expected_files)}")
    display_names: set[str] = set()
    prompt_ids: set[str] = set()
    for name, expected in EXPECTED_AGENTS.items():
        path = AGENTS_DIR / f"{name}.toml"
        if not path.is_file():
            continue
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            errors.append(f"TOML invalide dans {path.relative_to(ROOT)} : {exc}")
            continue
        loaded[name] = data
        missing = REQUIRED_TOP_LEVEL - set(data)
        extra = set(data) - REQUIRED_TOP_LEVEL
        if missing:
            errors.append(f"{name} : champs obligatoires manquants {sorted(missing)}")
        if extra:
            errors.append(f"{name} : clés TOML non documentées ou inattendues {sorted(extra)}")
        if data.get("agent_type") != expected["agent_type"]:
            errors.append(f"{name} : agent_type doit être {expected['agent_type']}")
        display_name = data.get("display_name")
        if not isinstance(display_name, str) or not display_name.strip():
            errors.append(f"{name} : display_name invalide")
        elif display_name in display_names:
            errors.append(f"display_name dupliqué : {display_name}")
        else:
            display_names.add(display_name)
        description = data.get("description")
        if not isinstance(description, str) or len(description.strip()) < 40:
            errors.append(f"{name} : description précise d’au moins 40 caractères requise")
        prompt_id = data.get("system_prompt_id")
        if prompt_id != name:
            errors.append(f"{name} : system_prompt_id doit être {name}")
        if not isinstance(prompt_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", prompt_id):
            errors.append(f"{name} : system_prompt_id invalide")
        elif prompt_id in prompt_ids:
            errors.append(f"system_prompt_id dupliqué : {prompt_id}")
        else:
            prompt_ids.add(prompt_id)
            prompt_path = PROMPTS_DIR / f"{prompt_id}.md"
            if not prompt_path.is_file():
                errors.append(f"{name} : prompt absent {prompt_path.relative_to(ROOT)}")
        if data.get("enabled_skills") != [expected["skill"]]:
            errors.append(f"{name} : enabled_skills doit être {[expected['skill']]}")
        tools = data.get("enabled_tools")
        if not isinstance(tools, list) or not all(isinstance(tool, str) for tool in tools):
            errors.append(f"{name} : enabled_tools doit être une liste de chaînes")
            tools = []
        if len(tools) != len(set(tools)):
            errors.append(f"{name} : outils dupliqués dans enabled_tools")
        if set(tools) != expected["tools"]:
            errors.append(f"{name} : outils attendus {sorted(expected['tools'])}, reçus {sorted(tools)}")
        if "active_model" in data:
            errors.append(f"{name} : active_model est interdit pour hériter du modèle de session")
        tool_configs = data.get("tools")
        if not isinstance(tool_configs, dict):
            errors.append(f"{name} : section tools invalide")
            tool_configs = {}
        expected_configs = set(expected["ask"])
        if expected["agent_type"] == "subagent":
            expected_configs |= {"read_file", "skill"}
        if set(tool_configs) != expected_configs:
            errors.append(f"{name} : configurations d’outils attendues {sorted(expected_configs)}, reçues {sorted(tool_configs)}")
        for tool_name, config in tool_configs.items():
            if not isinstance(config, dict) or set(config) != {"permission"}:
                errors.append(f"{name} : configuration de {tool_name} limitée à permission")
                continue
            expected_permission = "ask" if tool_name in expected["ask"] else "always"
            if config.get("permission") != expected_permission:
                errors.append(f"{name} : {tool_name} doit avoir permission = {expected_permission}")
        if expected["agent_type"] == "subagent":
            for value_path, key, value in walk_values(data):
                lowered_key = key.casefold()
                if lowered_key in FORBIDDEN_SUBAGENT_KEYS or any(token in lowered_key for token in ("mcp", "connector", "plugin")):
                    errors.append(f"{name} : connecteur ou plugin interdit à {value_path}")
                if isinstance(value, str) and any(token in value.casefold() for token in ("github_app", "mcp_servers", "websearch", "webfetch")):
                    errors.append(f"{name} : accès externe interdit à {value_path}")
        for value_path, key, _ in walk_values(data):
            if key.casefold() in FORBIDDEN_PUBLICATION_KEYS:
                errors.append(f"{name} : publication automatique interdite à {value_path}")
    agent_types = [data.get("agent_type") for data in loaded.values()]
    if agent_types.count("agent") != 1 or agent_types.count("subagent") != 6:
        errors.append(f"Exactement 1 agent principal et 6 sous-agents requis, reçus {agent_types}")
    return loaded


def validate_skills(errors: list[str]) -> None:
    expected_skills = {expected["skill"] for expected in EXPECTED_AGENTS.values()}
    actual_skills = {path.parent.name for path in SKILLS_DIR.glob("*/SKILL.md")} if SKILLS_DIR.is_dir() else set()
    if actual_skills != expected_skills:
        errors.append(f"Skills inattendues ou manquantes : {sorted(actual_skills ^ expected_skills)}")
    for skill in sorted(expected_skills):
        path = SKILLS_DIR / skill / "SKILL.md"
        if not path.is_file():
            continue
        metadata = parse_frontmatter(path, errors)
        if metadata.get("name") != skill:
            errors.append(f"{path.relative_to(ROOT)} : name doit correspondre à {skill}")
        description = metadata.get("description", "")
        if not description or len(description) > 1024:
            errors.append(f"{path.relative_to(ROOT)} : description YAML invalide")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", metadata.get("name", "")):
            errors.append(f"{path.relative_to(ROOT)} : name de skill invalide")


def matrix_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def validate_matrix(errors: list[str]) -> None:
    path = WEB_STUDIO_DIR / "COMPETENCY_MATRIX.md"
    if not path.is_file():
        errors.append("COMPETENCY_MATRIX.md est absent")
        return
    lines = read_text(path, errors).splitlines()
    header_index = next((index for index, line in enumerate(lines) if line.startswith("| Identifiant")), None)
    if header_index is None:
        errors.append("En-tête de la matrice de compétences absent")
        return
    headers = matrix_cells(lines[header_index])
    if headers != MATRIX_HEADERS:
        errors.append(f"Colonnes de matrice inattendues : {headers}")
    seen_ids: set[str] = set()
    seen_competencies: set[str] = set()
    valid_skills = {expected["skill"] for expected in EXPECTED_AGENTS.values()}
    for line in lines[header_index + 1:]:
        if not line.startswith("|"):
            continue
        cells = matrix_cells(line)
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        if len(cells) != 8:
            errors.append(f"Ligne de matrice à 8 colonnes requise : {line[:100]}")
            continue
        competency_id, competency, responsible, contributors, skill, entry, deliverable, overlaps = cells
        if competency_id in seen_ids:
            errors.append(f"Identifiant de compétence dupliqué : {competency_id}")
        seen_ids.add(competency_id)
        expected_responsible = EXPECTED_RESPONSIBLES.get(competency_id)
        if expected_responsible is None:
            errors.append(f"Compétence inattendue : {competency_id}")
        elif responsible != expected_responsible:
            errors.append(f"{competency_id} : responsable unique attendu {expected_responsible}, reçu {responsible}")
        if responsible not in EXPECTED_AGENTS:
            errors.append(f"{competency_id} : responsable invalide ou multiple : {responsible}")
        contributor_names = {value.strip() for value in contributors.split(",") if value.strip() and value.strip() != "Aucun"}
        if responsible in contributor_names:
            errors.append(f"{competency_id} : le responsable ne peut pas être aussi contributeur")
        invalid_contributors = contributor_names - set(EXPECTED_AGENTS)
        if invalid_contributors:
            errors.append(f"{competency_id} : contributeurs invalides {sorted(invalid_contributors)}")
        if skill.strip("`") not in valid_skills:
            errors.append(f"{competency_id} : skill inconnue {skill}")
        if not all((competency, entry, deliverable, overlaps)):
            errors.append(f"{competency_id} : colonnes descriptives vides")
        competency_key = normalized(competency)
        if competency_key in seen_competencies:
            errors.append(f"Compétence dupliquée : {competency}")
        seen_competencies.add(competency_key)
    missing = set(EXPECTED_RESPONSIBLES) - seen_ids
    extra = seen_ids - set(EXPECTED_RESPONSIBLES)
    if missing or extra:
        errors.append(f"Couverture de compétences incorrecte, manquantes={sorted(missing)}, supplémentaires={sorted(extra)}")


def validate_centralization(errors: list[str]) -> None:
    art_path = SKILLS_DIR / "art-direction" / "SKILL.md"
    art_text = normalized(read_text(art_path, errors)) if art_path.is_file() else ""
    for marker in ART_MARKERS:
        if normalized(marker) not in art_text:
            errors.append(f"Règle anti « look IA » absente de art-direction : {marker}")
    for path in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        if path.parent.name == "art-direction":
            continue
        text = normalized(read_text(path, errors))
        for marker in ART_MARKERS:
            allowed_editorial_copy = path.parent.name == "content-seo" and normalized(marker) == "lorem ipsum"
            if normalized(marker) in text and not allowed_editorial_copy:
                errors.append(f"Règle anti « look IA » dupliquée hors art-direction dans {path.relative_to(ROOT)} : {marker}")
    qa_path = SKILLS_DIR / "visual-qa" / "SKILL.md"
    qa_text = read_text(qa_path, errors) if qa_path.is_file() else ""
    for marker in CAPTURE_MARKERS:
        if normalized(marker) not in normalized(qa_text):
            errors.append(f"Contrainte de capture absente de visual-qa : {marker}")
    for path in sorted(VIBE_DIR.rglob("*.md")):
        if path == qa_path:
            continue
        text = normalized(read_text(path, errors))
        for marker in STRONG_CAPTURE_MARKERS:
            if normalized(marker) in text:
                errors.append(f"Contrainte de capture dupliquée hors visual-qa dans {path.relative_to(ROOT)} : {marker}")


def validate_templates_and_documentation(errors: list[str]) -> None:
    requirements = {
        WEB_STUDIO_DIR / "brief.template.md": ["Objectif du site", "Audience", "Marque et références visuelles", "Pages et fonctionnalités", "Contenus disponibles", "Contraintes techniques", "Budgets de performance", "Critères d’acceptation", "Périmètre de refonte autorisé", "Registre des sources"],
        WEB_STUDIO_DIR / "creative-direction.template.md": ["Concept retenu", "Design tokens", "Règles typographiques et spatiales", "Direction des images et animations", "Éléments interdits", "Registre des sources", "Checklist anti « look IA »"],
        WEB_STUDIO_DIR / "qa-report.template.md": ["Environnement et outils utilisés", "Captures et commandes exécutées", "Métriques DOM", "Défauts avec sévérité et preuves", "Limites de contexte", "Tests non exécutés et raisons", "Verdict"],
        WEB_STUDIO_DIR / "final-report.template.md": ["Sources", "Écarts", "Changements", "Preuves avant/après"],
        ROOT / "WEB_STUDIO.md": ["Architecture", "Dépendances", "Permissions", "navigateur", "nouvelle session", "vibe --agent web-director --approval-policy ask", "vibe --agent web-director", "search_replace", "default_agent", "default_approval_policy"],
    }
    for path, markers in requirements.items():
        if not path.is_file():
            errors.append(f"Fichier requis absent : {path.relative_to(ROOT)}")
            continue
        text = read_text(path, errors)
        for marker in markers:
            if normalized(marker) not in normalized(text):
                errors.append(f"{path.relative_to(ROOT)} : section ou mention requise absente : {marker}")
    director_path = PROMPTS_DIR / "web-director.md"
    director = normalized(read_text(director_path, errors)) if director_path.is_file() else ""
    if "ne jamais publier" not in director or "approbation humaine explicite" not in director:
        errors.append("web-director : interdiction de publication sans approbation humaine explicite absente")
    orchestration_path = SKILLS_DIR / "web-orchestration" / "SKILL.md"
    orchestration = normalized(read_text(orchestration_path, errors)) if orchestration_path.is_file() else ""
    if "désactivée par défaut" not in orchestration or "approbation humaine explicite" not in orchestration:
        errors.append("web-orchestration : logique GitHub désactivée et approbation explicite requises")


def validate_project_config(errors: list[str]) -> None:
    path = VIBE_DIR / "config.toml"
    if not path.is_file():
        errors.append("Configuration de démarrage absente : .vibe/config.toml")
        return
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        errors.append(f"TOML invalide dans {path.relative_to(ROOT)} : {exc}")
        return
    expected = {
        "default_agent": "web-director",
        "default_approval_policy": "ask",
    }
    if data != expected:
        errors.append(f".vibe/config.toml : contenu attendu {expected}, reçu {data}")


def validate_secrets_and_main(errors: list[str]) -> None:
    for path in ROOT.rglob("main.toml"):
        if ".git" not in path.parts:
            errors.append(f"Fichier main.toml interdit : {path.relative_to(ROOT)}")
    scan_roots = [VIBE_DIR, ROOT / "WEB_STUDIO.md", ROOT / "scripts" / "validate_web_studio.py"]
    files: list[Path] = []
    for scan_root in scan_roots:
        if scan_root.is_dir():
            files.extend(path for path in scan_root.rglob("*") if path.is_file())
        elif scan_root.is_file():
            files.append(scan_root)
    for path in sorted(set(files)):
        relative = path.relative_to(ROOT)
        if path.name in SECRET_FILENAMES or path.suffix in {".pem", ".key", ".p12"}:
            errors.append(f"Fichier potentiellement secret : {relative}")
            continue
        if path.stat().st_size > 2_000_000:
            errors.append(f"Fichier trop volumineux pour le scan de secrets : {relative}")
            continue
        text = read_text(path, errors)
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"Secret potentiel détecté dans {relative}")
                break


def main() -> int:
    errors: list[str] = []
    validate_agents(errors)
    validate_skills(errors)
    validate_matrix(errors)
    validate_centralization(errors)
    validate_templates_and_documentation(errors)
    validate_project_config(errors)
    validate_secrets_and_main(errors)
    if errors:
        print(f"VALIDATION ÉCHOUÉE : {len(errors)} erreur(s)")
        for error in errors:
            print(f"- {error}")
        return 1
    print("VALIDATION OK")
    print("7 agents : 1 agent principal et 6 sous-agents")
    print("7 prompts et 7 skills avec frontmatter correspondant")
    print("Démarrage projet : web-director avec approbation ask")
    print(f"Matrice : {len(EXPECTED_RESPONSIBLES)} compétences avec responsable unique")
    print("Permissions natives, absence de connecteurs sous-agents et publication automatique désactivée")
    print("Règles anti « look IA » et contraintes de captures centralisées")
    print("Aucun secret détecté et aucun main.toml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
