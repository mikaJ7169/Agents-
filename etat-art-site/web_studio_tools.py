import base64
import ipaddress
import json
import re
import shlex
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit

from mistralai import agents

FRONTEND_ZONE = ".web-studio/work/frontend"
MOTION_ZONE = ".web-studio/work/motion"
QA_ZONE = ".web-studio/qa"
SUBAGENT_NAMES = frozenset(
    {
        "ux-strategist",
        "art-director",
        "content-seo",
        "frontend-engineer",
        "motion-assets",
        "qa-reviewer",
    }
)
MAX_SOURCE_BYTES = 1_000_000
DEFAULT_READ_CHARS = 12_000
MAX_READ_CHARS = 32_000
MAX_WRITE_BYTES = 50_000
BINARY_SUFFIXES = frozenset(
    {
        ".avif",
        ".bmp",
        ".gif",
        ".ico",
        ".jpeg",
        ".jpg",
        ".mp3",
        ".mp4",
        ".otf",
        ".pdf",
        ".png",
        ".ttf",
        ".webp",
        ".woff",
        ".woff2",
        ".zip",
        ".gz",
    }
)
GITHUB_READ_TOOL_IDS = tuple(
    f"github_app.{name}"
    for name in (
        "get_commit",
        "get_file_contents",
        "get_label",
        "get_latest_release",
        "get_me",
        "get_release_by_tag",
        "get_tag",
        "issue_read",
        "list_branches",
        "list_commits",
        "list_pull_requests",
        "list_releases",
        "list_tags",
        "pull_request_read",
        "search_code",
        "search_commits",
        "search_issues",
        "search_pull_requests",
        "search_repositories",
    )
)
GENERIC_FILE_TOOL_IDS = (
    "file_system.read_file",
    "file_system.write_file",
    "file_system.edit",
    "file_system.bash",
)

SECRET_PATTERNS = tuple(
    re.compile(pattern)
    for pattern in (
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
        r"(?i)\b(?:api[_-]?key|token|access[_-]?token|auth[_-]?token|client[_-]?secret|password|passwd|secret)\b\s*[:=]\s*['\"][^'\"\r\n]{8,}['\"]",
        r"\bgh[pousr]_[A-Za-z0-9]{20,}\b",
        r"\bgithub_pat_[A-Za-z0-9_]{20,}\b",
    )
)
SECRET_FILENAMES = frozenset(
    {
        ".netrc",
        ".npmrc",
        ".pypirc",
        "credentials",
        "credentials.json",
        "id_ed25519",
        "id_rsa",
        "service-account.json",
    }
)
SECRET_SUFFIXES = frozenset({".key", ".p12", ".pem", ".pfx", ".keystore"})

WRITE_PROGRAM = """import base64,json,pathlib,sys,tempfile
root=pathlib.Path.cwd().resolve()
zone=(root/sys.argv[1]).resolve()
target=(root/sys.argv[2]).resolve()
zone.relative_to(root)
target.relative_to(zone)
if target.exists() and target.is_dir():
    raise ValueError('target is a directory')
data=base64.b64decode(sys.argv[3],validate=True)
changed=not target.exists() or target.read_bytes()!=data
if changed:
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent,prefix='.web-studio-',delete=False) as handle:
        temporary=pathlib.Path(handle.name)
        handle.write(data)
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
print(json.dumps({'changed':changed,'path':sys.argv[2]}))
"""

ALLOWED_COMMAND_PREFIXES = (
    ("pwd",),
    ("ls",),
    ("git", "status"),
    ("git", "diff"),
    ("python", "-m", "pytest"),
    ("python", "-m", "unittest"),
    ("node", "--check"),
    ("npm", "test"),
    ("npm", "run", "build"),
    ("pnpm", "test"),
    ("pnpm", "build"),
)

READ_ANNOTATIONS = agents.ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False,
)
WRITE_ANNOTATIONS = agents.ToolAnnotations(
    read_only_hint=False,
    destructive_hint=True,
    idempotent_hint=True,
    open_world_hint=False,
)
COMMAND_ANNOTATIONS = agents.ToolAnnotations(
    read_only_hint=False,
    destructive_hint=True,
    idempotent_hint=False,
    open_world_hint=False,
)


def build_permission_policy(
    *,
    include_skills: bool = True,
    auto_scoped_writes: bool = True,
) -> agents.PermissionPolicy:
    automatic_tools = [
        "client.read_project_file",
        "client.director_read",
        "agents.spawn",
        "agents.list",
        "agents.list_configs",
        "agents.send_message",
        "self.wait",
        "self.sleep",
    ]
    if include_skills:
        automatic_tools.append("skill.read")
    scoped_decision = "allow" if auto_scoped_writes else "ask"
    return agents.PermissionPolicy(
        default="ask",
        rules=(
            agents.PermissionRule(tools=GENERIC_FILE_TOOL_IDS, decision="deny"),
            agents.PermissionRule(tools=tuple(automatic_tools), decision="allow"),
            agents.PermissionRule(
                tools=("web_search.*", *GITHUB_READ_TOOL_IDS),
                decision="allow",
            ),
            agents.PermissionRule(
                tools=(
                    "client.frontend_write",
                    "client.frontend_edit",
                    "client.motion_write",
                    "client.motion_edit",
                ),
                decision=scoped_decision,
            ),
            agents.PermissionRule(
                tools=("client.qa_run",),
                decision=scoped_decision,
                sensitive=('*"full_page": true*',),
            ),
            agents.PermissionRule(
                tools=(
                    "client.director_write",
                    "client.director_edit",
                    "client.director_bash",
                    "client.frontend_bash",
                    "client.motion_bash",
                    "github_app.*",
                ),
                decision="ask",
            ),
        ),
    )


PERMISSION_POLICY = build_permission_policy()


def contains_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def ensure_no_secret(text: str) -> None:
    if contains_secret(text):
        raise agents.ToolError("Contenu refusé : un secret possible a été détecté.")


def validate_project_path(path: str, *, zone: str | None = None) -> str:
    if not path or path != path.strip() or "\\" in path or "\x00" in path:
        raise agents.ToolError("Chemin invalide.")
    raw_parts = path.split("/")
    if any(part in {"", ".", ".."} for part in raw_parts):
        raise agents.ToolError("Chemin invalide : segments vides, relatifs ou parents interdits.")
    candidate = PurePosixPath(path)
    if candidate.is_absolute() or candidate.as_posix() != path:
        raise agents.ToolError("Chemin relatif normalisé requis.")
    lowered = [part.casefold() for part in candidate.parts]
    if any(
        part == ".git"
        or part.startswith(".env")
        or part in SECRET_FILENAMES
        or PurePosixPath(part).suffix in SECRET_SUFFIXES
        for part in lowered
    ):
        raise agents.ToolError("Chemin refusé : fichiers Git ou secrets possibles.")
    if zone is not None:
        zone_path = PurePosixPath(zone)
        try:
            relative = candidate.relative_to(zone_path)
        except ValueError as error:
            raise agents.ToolError(f"Écriture refusée hors de {zone}.") from error
        if not relative.parts:
            raise agents.ToolError("Un fichier est requis, pas le dossier de zone.")
    return candidate.as_posix()


def is_binary_path(path: str) -> bool:
    return PurePosixPath(path).suffix.casefold() in BINARY_SUFFIXES


def validate_text_path(path: str) -> str:
    normalized = validate_project_path(path)
    if is_binary_path(normalized):
        raise agents.ToolError(
            "Lecture d’image ou de fichier binaire refusée pour préserver le contexte ; utilisez le chemin et les métriques DOM."
        )
    return normalized


def public_exposure_reason(command: str) -> str | None:
    lowered = command.casefold()
    patterns = (
        r"(?<![\d.])0\.0\.0\.0(?![\d.])",
        r"\bngrok\b",
        r"\bcloudflared\s+tunnel\b",
        r"\blocaltunnel\b",
        r"\bserveo\.net\b",
        r"\bbore\.sh\b",
        r"\bssh\b[^\n]*\s-[a-z]*r[a-z]*\b",
    )
    if any(re.search(pattern, lowered) for pattern in patterns):
        return "Exposition publique ou tunnel refusé."
    if "http.server" in lowered and not re.search(
        r"--bind(?:=|\s+)(?:127\.0\.0\.1|::1|localhost)(?:\s|$)", lowered
    ):
        return "http.server doit écouter explicitement sur la boucle locale."
    host_match = re.search(r"--host(?:=|\s+)([^\s]+)", lowered)
    if host_match and host_match.group(1) not in {"127.0.0.1", "::1", "localhost"}:
        return "Le serveur doit écouter explicitement sur la boucle locale."
    return None


def validate_zone_command(command: str) -> list[str]:
    if not command or command != command.strip():
        raise agents.ToolError("Commande vide ou espacée incorrectement.")
    ensure_no_secret(command)
    reason = public_exposure_reason(command)
    if reason:
        raise agents.ToolError(reason)
    if not re.fullmatch(r"[A-Za-z0-9_.,/:@%+ -]+", command):
        raise agents.ToolError("Commande refusée : métacaractères, redirections et substitutions interdits.")
    parts = command.split()
    if not parts or not any(parts[: len(prefix)] == list(prefix) for prefix in ALLOWED_COMMAND_PREFIXES):
        raise agents.ToolError("Commande hors de la liste autorisée : lecture, tests et build seulement.")
    for part in parts:
        if part.startswith(("/", "~")) or ".." in part.split("/"):
            raise agents.ToolError("Commande refusée : chemin absolu ou parent interdit.")
    return parts


def validate_director_command(command: str) -> str:
    if not command or command != command.strip():
        raise agents.ToolError("Commande vide ou espacée incorrectement.")
    ensure_no_secret(command)
    reason = public_exposure_reason(command)
    if reason:
        raise agents.ToolError(reason)
    return command


def validate_qa_url(url: str) -> None:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        raise agents.ToolError("URL QA invalide.") from error
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise agents.ToolError("URL QA HTTP(S) sans identifiant, requête, fragment ou port invalide requise.")
    hostname = parts.hostname.casefold()
    if hostname == "localhost":
        return
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError as error:
        raise agents.ToolError("URL QA limitée à localhost, 127.0.0.1 ou ::1.") from error
    if not address.is_loopback:
        raise agents.ToolError("URL QA limitée à la boucle locale.")


def safe_output(text: str, *, limit: int = 8_000) -> str:
    if contains_secret(text):
        return "[sortie masquée : secret possible]"
    return text[-limit:]


async def read_text(ctx: agents.ToolCallbackContext, path: str) -> tuple[str, str]:
    normalized = validate_text_path(path)
    try:
        data = await ctx.sandbox.read_file(normalized, max_bytes=MAX_SOURCE_BYTES)
    except (FileNotFoundError, ValueError, RuntimeError) as error:
        raise agents.ToolError(f"Lecture impossible : {error}") from error
    if len(data) > MAX_SOURCE_BYTES:
        raise agents.ToolError(f"Fichier trop volumineux : maximum {MAX_SOURCE_BYTES} octets.")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise agents.ToolError("Fichier binaire non retourné comme texte.") from error
    ensure_no_secret(text)
    return normalized, text


def read_window(
    normalized: str,
    text: str,
    offset: int,
    limit: int,
) -> dict[str, str | int | bool]:
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise agents.ToolError("Offset de lecture invalide.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= MAX_READ_CHARS:
        raise agents.ToolError(f"Limit de lecture invalide : maximum {MAX_READ_CHARS} caractères.")
    if offset > len(text):
        raise agents.ToolError("Offset situé après la fin du fichier.")
    content = text[offset : offset + limit]
    truncated = offset + len(content) < len(text)
    return {
        "path": normalized,
        "content": content,
        "offset": offset,
        "next_offset": offset + len(content) if truncated else -1,
        "truncated": truncated,
    }


async def read_text_window(
    ctx: agents.ToolCallbackContext,
    path: str,
    offset: int,
    limit: int,
) -> dict[str, str | int | bool]:
    normalized, text = await read_text(ctx, path)
    return read_window(normalized, text, offset, limit)


async def write_zone(
    ctx: agents.ToolCallbackContext,
    zone: str | None,
    path: str,
    content: str,
) -> dict[str, str | bool]:
    normalized = validate_project_path(path, zone=zone)
    data = content.encode("utf-8")
    if len(data) > MAX_WRITE_BYTES:
        raise agents.ToolError(f"Contenu trop volumineux : maximum {MAX_WRITE_BYTES} octets.")
    ensure_no_secret(content)
    encoded = base64.b64encode(data).decode("ascii")
    command = " ".join(
        (
            "python -c",
            shlex.quote(WRITE_PROGRAM),
            shlex.quote(zone or "."),
            shlex.quote(normalized),
            shlex.quote(encoded),
        )
    )
    result = await ctx.sandbox.execute(command, timeout_seconds=30)
    if result.exit_code != 0:
        raise agents.ToolError(f"Écriture refusée ou impossible : {safe_output(result.stderr, limit=2000)}")
    try:
        payload = json.loads(result.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError) as error:
        raise agents.ToolError("Réponse d’écriture illisible.") from error
    return {"path": normalized, "changed": bool(payload["changed"])}


async def edit_zone(
    ctx: agents.ToolCallbackContext,
    zone: str | None,
    path: str,
    old_string: str,
    new_string: str,
) -> dict[str, str | bool]:
    if not old_string or len(old_string) > MAX_WRITE_BYTES or len(new_string) > MAX_WRITE_BYTES:
        raise agents.ToolError("Chaînes d’édition vides ou trop volumineuses.")
    validate_project_path(path, zone=zone)
    normalized, current = await read_text(ctx, path)
    occurrences = current.count(old_string)
    if old_string == new_string:
        if occurrences != 1:
            raise agents.ToolError("La chaîne doit apparaître exactement une fois.")
        return {"path": normalized, "changed": False, "already_applied": True}
    if occurrences == 0 and new_string and current.count(new_string) == 1:
        return {"path": normalized, "changed": False, "already_applied": True}
    if occurrences != 1:
        raise agents.ToolError("La chaîne à remplacer doit apparaître exactement une fois.")
    updated = current.replace(old_string, new_string, 1)
    result = await write_zone(ctx, zone, normalized, updated)
    result["already_applied"] = False
    return result


async def run_zone_command(
    ctx: agents.ToolCallbackContext,
    zone: str,
    command: str,
) -> dict[str, str | int]:
    validate_zone_command(command)
    result = await ctx.sandbox.execute(
        command,
        cwd=zone,
        timeout_seconds=120,
        env={"PYTHONDONTWRITEBYTECODE": "1"},
    )
    return {
        "exit_code": result.exit_code,
        "stdout": safe_output(result.stdout),
        "stderr": safe_output(result.stderr),
    }


async def run_director_command(
    ctx: agents.ToolCallbackContext,
    command: str,
) -> dict[str, str | int]:
    validate_director_command(command)
    result = await ctx.sandbox.execute(
        command,
        timeout_seconds=300,
        env={"PYTHONDONTWRITEBYTECODE": "1"},
    )
    return {
        "exit_code": result.exit_code,
        "stdout": safe_output(result.stdout),
        "stderr": safe_output(result.stderr),
    }


@agents.tool(name="read_project_file", annotations=READ_ANNOTATIONS)
async def read_project_file(
    ctx: agents.ToolCallbackContext,
    /,
    path: str,
    offset: int = 0,
    limit: int = DEFAULT_READ_CHARS,
) -> dict[str, str | int | bool]:
    """Lit une fenêtre bornée d’un fichier texte, sans image ni secret probable."""
    return await read_text_window(ctx, path, offset, limit)


@agents.tool(name="director_read", annotations=READ_ANNOTATIONS)
async def director_read(
    ctx: agents.ToolCallbackContext,
    /,
    path: str,
    offset: int = 0,
    limit: int = DEFAULT_READ_CHARS,
) -> dict[str, str | int | bool]:
    """Lit une fenêtre bornée d’un fichier texte pour le coordinateur."""
    return await read_text_window(ctx, path, offset, limit)


@agents.tool(name="director_write", annotations=WRITE_ANNOTATIONS)
async def director_write(
    ctx: agents.ToolCallbackContext, /, path: str, content: str
) -> dict[str, str | bool]:
    """Écrit un fichier texte dans le projet après approbation du coordinateur."""
    return await write_zone(ctx, None, path, content)


@agents.tool(name="director_edit", annotations=WRITE_ANNOTATIONS)
async def director_edit(
    ctx: agents.ToolCallbackContext, /, path: str, old_string: str, new_string: str
) -> dict[str, str | bool]:
    """Modifie un fichier texte du projet après approbation du coordinateur."""
    return await edit_zone(ctx, None, path, old_string, new_string)


@agents.tool(name="director_bash", annotations=COMMAND_ANNOTATIONS)
async def director_bash(ctx: agents.ToolCallbackContext, /, command: str) -> dict[str, str | int]:
    """Exécute une commande du coordinateur après approbation, avec sortie bornée."""
    return await run_director_command(ctx, command)


@agents.tool(name="frontend_write", annotations=WRITE_ANNOTATIONS)
async def frontend_write(ctx: agents.ToolCallbackContext, /, path: str, content: str) -> dict[str, str | bool]:
    """Écrit un fichier UTF-8 uniquement dans la zone frontend assignée."""
    return await write_zone(ctx, FRONTEND_ZONE, path, content)


@agents.tool(name="frontend_edit", annotations=WRITE_ANNOTATIONS)
async def frontend_edit(
    ctx: agents.ToolCallbackContext, /, path: str, old_string: str, new_string: str
) -> dict[str, str | bool]:
    """Remplace une occurrence unique dans un fichier de la zone frontend."""
    return await edit_zone(ctx, FRONTEND_ZONE, path, old_string, new_string)


@agents.tool(name="frontend_bash", annotations=COMMAND_ANNOTATIONS)
async def frontend_bash(ctx: agents.ToolCallbackContext, /, command: str) -> dict[str, str | int]:
    """Exécute une commande courte autorisée depuis la zone frontend après approbation."""
    return await run_zone_command(ctx, FRONTEND_ZONE, command)


@agents.tool(name="motion_write", annotations=WRITE_ANNOTATIONS)
async def motion_write(ctx: agents.ToolCallbackContext, /, path: str, content: str) -> dict[str, str | bool]:
    """Écrit un fichier UTF-8 uniquement dans la zone motion et assets assignée."""
    return await write_zone(ctx, MOTION_ZONE, path, content)


@agents.tool(name="motion_edit", annotations=WRITE_ANNOTATIONS)
async def motion_edit(
    ctx: agents.ToolCallbackContext, /, path: str, old_string: str, new_string: str
) -> dict[str, str | bool]:
    """Remplace une occurrence unique dans un fichier de la zone motion et assets."""
    return await edit_zone(ctx, MOTION_ZONE, path, old_string, new_string)


@agents.tool(name="motion_bash", annotations=COMMAND_ANNOTATIONS)
async def motion_bash(ctx: agents.ToolCallbackContext, /, command: str) -> dict[str, str | int]:
    """Exécute une commande courte autorisée depuis la zone motion après approbation."""
    return await run_zone_command(ctx, MOTION_ZONE, command)


@agents.tool(name="qa_run", annotations=WRITE_ANNOTATIONS)
async def qa_run(
    ctx: agents.ToolCallbackContext, /, url: str, label: str, full_page: bool = False
) -> dict[str, Any]:
    """Exécute le script QA fixe sur une URL loopback et écrit seulement les preuves QA."""
    validate_qa_url(url)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", label):
        raise agents.ToolError("Label QA invalide : lettres minuscules, chiffres et tirets seulement.")
    runner = Path(__file__).with_name("qa_runner.py").read_text(encoding="utf-8")
    runner_path = f"{QA_ZONE}/runner.py"
    await write_zone(ctx, QA_ZONE, runner_path, runner)
    output = f"{QA_ZONE}/{label}"
    command = " ".join(
        (
            "python",
            shlex.quote(runner_path),
            "--url",
            shlex.quote(url),
            "--output",
            shlex.quote(output),
            "--full-page" if full_page else "",
        )
    ).strip()
    result = await ctx.sandbox.execute(command, timeout_seconds=180)
    stdout = safe_output(result.stdout)
    stderr = safe_output(result.stderr)
    try:
        payload = json.loads(stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        payload = {
            "status": "completed" if result.exit_code == 0 else "error",
            "manifest": f"{output}/manifest.json",
        }
    return {"exit_code": result.exit_code, "result": payload, "stdout": stdout, "stderr": stderr}


class SafetyGuardrail(agents.Hook):
    def pre_tool_call(
        self,
        ctx: agents.HookCallbackContext,
        call: agents.hook.PreToolCall,
    ) -> agents.HookDecision | None:
        if call.tool_id == "agents.spawn":
            config_name = call.arguments.get("config_name")
            if config_name not in SUBAGENT_NAMES:
                return agents.skip("Délégation refusée : seuls les six spécialistes déclarés sont autorisés.")
        if call.tool_id in {"file_system.read_file", "client.read_project_file", "client.director_read"}:
            if is_binary_path(str(call.arguments.get("path", ""))):
                return agents.skip(
                    "Image ou binaire refusé dans le contexte ; utilisez le chemin du fichier et les métriques DOM."
                )
        if call.tool_id in {
            "file_system.bash",
            "client.director_bash",
            "client.frontend_bash",
            "client.motion_bash",
        }:
            reason = public_exposure_reason(str(call.arguments.get("command", "")))
            if reason:
                return agents.skip(reason)
        return None
