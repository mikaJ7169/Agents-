import asyncio
import fnmatch
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

os.environ["AGENTS_SDK_TELEMETRY_ENABLED"] = "0"
os.environ["AGENTS_SDK_STUDIO_TRACING_ENABLED"] = "0"
os.environ["AGENTS_SDK_STUDIO_TRACING_INCLUDE_CONTENT"] = "0"

from mistralai import agents

import main as web_studio
import qa_runner
from web_studio_tools import (
    FRONTEND_ZONE,
    MOTION_ZONE,
    PERMISSION_POLICY,
    QA_ZONE,
    SUBAGENT_NAMES,
    SafetyGuardrail,
    build_permission_policy,
    contains_secret,
    director_bash,
    director_edit,
    director_read,
    director_write,
    frontend_edit,
    frontend_write,
    motion_write,
    public_exposure_reason,
    qa_run,
    read_project_file,
    run_director_command,
    run_zone_command,
    validate_project_path,
    validate_qa_url,
    validate_zone_command,
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
EXPECTED_TOOLS = {
    "ux-strategist": {"read_project_file"},
    "art-director": {"read_project_file"},
    "content-seo": {"read_project_file"},
    "frontend-engineer": {"read_project_file", "frontend_write", "frontend_edit", "frontend_bash"},
    "motion-assets": {"read_project_file", "motion_write", "motion_edit", "motion_bash"},
    "qa-reviewer": {"read_project_file", "qa_run"},
}


def tool_names(child: object) -> set[str]:
    return {getattr(tool, "name", getattr(tool, "__name__", str(tool))) for tool in child.tools}


def permission_decision(tool_id: str, policy: object = PERMISSION_POLICY) -> str:
    for rule in policy.rules:
        if any(fnmatch.fnmatchcase(tool_id, pattern) for pattern in rule.tools):
            return rule.decision
    return policy.default


class LocalSandbox:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.commands: list[str] = []

    async def read_file(self, path: str, max_bytes: int = 1_048_576) -> bytes:
        target = (self.root / path).resolve()
        target.relative_to(self.root)
        data = target.read_bytes()
        if len(data) > max_bytes:
            raise ValueError("fichier trop volumineux")
        return data

    async def execute(
        self,
        command: str,
        cwd: str | None = None,
        timeout_seconds: int | None = None,
        env: dict[str, str] | None = None,
    ) -> agents.SandboxExecutionResult:
        self.commands.append(command)
        working_directory = (self.root / cwd).resolve() if cwd else self.root
        working_directory.relative_to(self.root)
        completed = await asyncio.to_thread(
            subprocess.run,
            command,
            shell=True,
            cwd=working_directory,
            env={**os.environ, **(env or {})},
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        return agents.SandboxExecutionResult(
            exit_code=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )


class FakeContext:
    def __init__(self, root: Path) -> None:
        self.sandbox = LocalSandbox(root)


class ConfigurationTests(unittest.TestCase):
    def test_exactly_one_coordinator_and_six_specialists(self) -> None:
        self.assertEqual(web_studio.agent.name, "etat-art-site")
        self.assertEqual(len(web_studio.agent.subagents), 6)
        self.assertEqual({child.name for child in web_studio.agent.subagents}, SUBAGENT_NAMES)
        self.assertEqual(
            {getattr(connector, "connector_name", "") for connector in web_studio.coordinator_connectors()},
            {"github_app", "web_search"},
        )
        for child in web_studio.agent.subagents:
            with self.subTest(child=child.name):
                self.assertIn(child.connectors, ((), []))
                self.assertEqual(child.mcps, {})
                self.assertEqual(child.sandbox_access, "files")
                self.assertIsNone(child.model)
                self.assertIn(child.subagents, ((), []))
                self.assertFalse(child.builtins.subagents)
                self.assertFalse(child.builtins.programmatic_tool_calling)
                self.assertEqual(child.auto_compact_threshold, web_studio.CHILD_AUTO_COMPACT_THRESHOLD)
                self.assertEqual(
                    child.instructions,
                    web_studio.load_prompt(child.name) + web_studio.SHARED_CONTEXT_INSTRUCTIONS,
                )
        self.assertEqual(web_studio.agent.max_iterations, web_studio.ROOT_MAX_ITERATIONS)
        self.assertEqual(web_studio.agent.auto_compact_threshold, web_studio.ROOT_AUTO_COMPACT_THRESHOLD)
        self.assertEqual(
            {tool.name for tool in web_studio.coordinator_tools()},
            {"director_read", "director_write", "director_edit", "director_bash"},
        )

    def test_tool_routing_and_disjoint_zones(self) -> None:
        for child in web_studio.agent.subagents:
            with self.subTest(child=child.name):
                self.assertEqual(tool_names(child), EXPECTED_TOOLS[child.name])
        self.assertNotEqual(FRONTEND_ZONE, MOTION_ZONE)
        self.assertNotEqual(FRONTEND_ZONE, QA_ZONE)
        self.assertNotEqual(MOTION_ZONE, QA_ZONE)
        validate_project_path(f"{FRONTEND_ZONE}/index.html", zone=FRONTEND_ZONE)
        validate_project_path(f"{MOTION_ZONE}/motion.css", zone=MOTION_ZONE)
        with self.assertRaises(agents.ToolError):
            validate_project_path(f"{MOTION_ZONE}/motion.css", zone=FRONTEND_ZONE)
        with self.assertRaises(agents.ToolError):
            validate_project_path(f"{FRONTEND_ZONE}/index.html", zone=MOTION_ZONE)

    def test_skill_frontmatter_and_prompt_coverage(self) -> None:
        expected_skills = {
            "web-orchestration",
            "ux-strategy",
            "art-direction",
            "content-seo",
            "frontend-production",
            "motion-assets",
            "visual-qa",
        }
        actual_skills = {path.parent.name for path in (PROJECT_DIR / "skills").glob("*/SKILL.md")}
        self.assertEqual(actual_skills, expected_skills)
        for name in expected_skills:
            with self.subTest(skill=name):
                text = (PROJECT_DIR / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\n"))
                frontmatter = text.split("---", 2)[1]
                match = re.search(r"(?m)^name:\s*([a-z0-9-]+)\s*$", frontmatter)
                self.assertIsNotNone(match)
                self.assertEqual(match.group(1), name)
                self.assertIn("description:", frontmatter)
        self.assertEqual(len(web_studio.load_skill("web-orchestration").files), 1)
        for child in web_studio.agent.subagents:
            self.assertEqual(len(child.skills), 1)

    def test_controlled_autonomy_permissions(self) -> None:
        automatic_tools = (
            "client.read_project_file",
            "client.director_read",
            "agents.spawn",
            "agents.send_message",
            "web_search.search",
            "github_app.get_file_contents",
            "github_app.list_branches",
            "client.frontend_write",
            "client.frontend_edit",
            "client.motion_write",
            "client.motion_edit",
            "client.qa_run",
        )
        for tool_id in automatic_tools:
            with self.subTest(automatic=tool_id):
                self.assertEqual(permission_decision(tool_id), "allow")
        denied_tools = (
            "file_system.read_file",
            "file_system.write_file",
            "file_system.edit",
            "file_system.bash",
        )
        for tool_id in denied_tools:
            with self.subTest(denied=tool_id):
                self.assertEqual(permission_decision(tool_id), "deny")
        approval_tools = (
            "client.director_write",
            "client.director_edit",
            "client.director_bash",
            "client.frontend_bash",
            "client.motion_bash",
            "github_app.create_branch",
            "github_app.create_or_update_file",
            "github_app.push_files",
            "github_app.create_pull_request",
            "github_app.update_pull_request",
            "github_app.merge_pull_request",
            "github_app.delete_file",
            "client.unknown_action",
        )
        for tool_id in approval_tools:
            with self.subTest(approval=tool_id):
                self.assertEqual(permission_decision(tool_id), "ask")
        restrictive = build_permission_policy(include_skills=False, auto_scoped_writes=False)
        self.assertEqual(permission_decision("client.frontend_write", restrictive), "ask")
        self.assertEqual(permission_decision("client.read_project_file", restrictive), "allow")
        qa_rule = next(rule for rule in PERMISSION_POLICY.rules if rule.tools == ("client.qa_run",))
        self.assertIn('"full_page": true', qa_rule.sensitive[0])
        self.assertTrue(qa_rule.sensitive[0].startswith("*"))
        self.assertTrue(qa_rule.sensitive[0].endswith("*"))
        self.assertEqual(PERMISSION_POLICY.default, "ask")

    def test_centralized_art_and_capture_rules(self) -> None:
        skills = {
            path.parent.name: path.read_text(encoding="utf-8")
            for path in (PROJECT_DIR / "skills").glob("*/SKILL.md")
        }
        for phrase in (
            "dégradés violets ou bleus génériques",
            "glassmorphism systématique",
            "trois cartes identiques",
            "interligne cible d’au moins 1,5",
        ):
            self.assertIn(phrase, skills["art-direction"])
            for name, text in skills.items():
                if name != "art-direction":
                    self.assertNotIn(phrase, text)
        for phrase in ("1440×900", "768×900", "390×844", "4000 px", "1200 px", "6 images"):
            self.assertIn(phrase, skills["visual-qa"])
        self.assertEqual(qa_runner.VIEWPORTS, ((1440, 900), (768, 900), (390, 844)))
        self.assertEqual(qa_runner.JPEG_QUALITY, 70)
        self.assertEqual(qa_runner.MAX_FULL_PAGE_HEIGHT, 4000)
        self.assertEqual(qa_runner.MAX_SLICE_HEIGHT, 1200)
        self.assertEqual(qa_runner.MAX_IMAGE_ANALYSIS_PER_TURN, 6)

    def test_workflow_guards_in_prompts(self) -> None:
        director = web_studio.load_prompt("web-director")
        self.assertIn("exactement trois directions", director)
        self.assertIn("attends son choix explicite", director)
        self.assertIn("trois boucles de correction", director)
        self.assertIn(FRONTEND_ZONE, director)
        self.assertIn(MOTION_ZONE, director)
        self.assertIn("Ne pousse aucune branche", director)
        self.assertIn("exactement trois concepts", web_studio.load_prompt("art-director"))
        self.assertIn("non exécuté", web_studio.load_prompt("qa-reviewer"))


class SecurityTests(unittest.TestCase):
    def test_paths_and_secrets_are_refused(self) -> None:
        invalid_paths = (
            "/tmp/file.txt",
            "../file.txt",
            f"{FRONTEND_ZONE}/../secret.txt",
            f"{FRONTEND_ZONE}/.env",
            f"{FRONTEND_ZONE}/.git/config",
            f"{FRONTEND_ZONE}/private.pem",
            f"{FRONTEND_ZONE}//index.html",
        )
        for path in invalid_paths:
            with self.subTest(path=path), self.assertRaises(agents.ToolError):
                validate_project_path(path, zone=FRONTEND_ZONE)
        self.assertFalse(contains_secret("Bonjour, ceci est un texte ordinaire."))
        self.assertTrue(contains_secret("-----BEGIN " + "PRIVATE KEY-----"))
        self.assertTrue(contains_secret("token = '" + "x" * 24 + "'"))

    def test_public_exposure_is_refused(self) -> None:
        blocked = (
            "python -m http.server 8000",
            "python -m http.server 8000 --bind 0.0.0.0",
            "ngrok http 8000",
            "cloudflared tunnel --url http://localhost:8000",
            "npm run dev --host 0.0.0.0",
        )
        for command in blocked:
            with self.subTest(command=command):
                self.assertIsNotNone(public_exposure_reason(command))
        self.assertIsNone(public_exposure_reason("python -m http.server 8000 --bind 127.0.0.1"))
        self.assertIsNone(public_exposure_reason("python -m http.server 8000 --bind ::1"))

    def test_zone_commands_are_narrow(self) -> None:
        for command in ("pwd", "git status --short", "git diff -- .", "python -m pytest", "npm run build"):
            self.assertTrue(validate_zone_command(command))
        blocked = (
            "git push",
            "npm install",
            "python -m pytest; git push",
            "python -m pytest ../../outside",
            "curl https://example.com",
            "python -m pytest --rootdir=/tmp",
        )
        for command in blocked:
            with self.subTest(command=command), self.assertRaises(agents.ToolError):
                validate_zone_command(command)

    def test_qa_url_is_loopback_only(self) -> None:
        for url in ("http://127.0.0.1:8000/", "http://[::1]:8000/", "http://localhost:3000/site"):
            validate_qa_url(url)
        blocked = (
            "https://example.com",
            "http://0.0.0.0:8000",
            "http://user:password@localhost:8000",
            "http://localhost:8000/?token=secret",
            "ftp://localhost:8000",
        )
        for url in blocked:
            with self.subTest(url=url), self.assertRaises(agents.ToolError):
                validate_qa_url(url)

    def test_spawn_guardrail_allows_only_declared_specialists(self) -> None:
        guardrail = SafetyGuardrail()

        def call(tool_id: str, arguments: dict[str, object]) -> object:
            return agents.hook.PreToolCall(
                turn_id="turn",
                tool_name=tool_id,
                tool_id=tool_id,
                tool_call_id="call",
                arguments=arguments,
            )

        self.assertIsNone(guardrail.pre_tool_call(None, call("agents.spawn", {"config_name": "ux-strategist"})))
        self.assertIsNotNone(guardrail.pre_tool_call(None, call("agents.spawn", {"config_name": None})))
        self.assertIsNotNone(guardrail.pre_tool_call(None, call("agents.spawn", {"config_name": "generic"})))
        self.assertIsNotNone(
            guardrail.pre_tool_call(None, call("file_system.bash", {"command": "ngrok http 8000"}))
        )
        self.assertIsNone(
            guardrail.pre_tool_call(
                None,
                call("file_system.bash", {"command": "python -m http.server 8000 --bind 127.0.0.1"}),
            )
        )
        self.assertIsNotNone(
            guardrail.pre_tool_call(None, call("client.director_read", {"path": "capture.jpg"}))
        )
        self.assertIsNone(
            guardrail.pre_tool_call(None, call("client.director_read", {"path": "report.json"}))
        )


class FileToolTests(unittest.TestCase):
    def test_write_zones_and_idempotence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            context = FakeContext(Path(directory))
            path = f"{FRONTEND_ZONE}/index.html"
            first = asyncio.run(frontend_write.__wrapped__(context, path, "<h1>Bonjour</h1>"))
            second = asyncio.run(frontend_write.__wrapped__(context, path, "<h1>Bonjour</h1>"))
            self.assertTrue(first["changed"])
            self.assertFalse(second["changed"])
            self.assertEqual((Path(directory) / path).read_text(encoding="utf-8"), "<h1>Bonjour</h1>")
            with self.assertRaises(agents.ToolError):
                asyncio.run(motion_write.__wrapped__(context, path, "interdit"))
            with self.assertRaises(agents.ToolError):
                asyncio.run(frontend_write.__wrapped__(context, f"{MOTION_ZONE}/motion.css", "interdit"))
            with self.assertRaises(agents.ToolError):
                asyncio.run(frontend_write.__wrapped__(context, f"{FRONTEND_ZONE}/.env", "interdit"))

    def test_edit_is_idempotent_and_stays_in_zone(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            context = FakeContext(Path(directory))
            path = f"{FRONTEND_ZONE}/index.html"
            asyncio.run(frontend_write.__wrapped__(context, path, "<h1>Avant</h1>"))
            first = asyncio.run(frontend_edit.__wrapped__(context, path, "Avant", "Après"))
            second = asyncio.run(frontend_edit.__wrapped__(context, path, "Avant", "Après"))
            self.assertTrue(first["changed"])
            self.assertFalse(second["changed"])
            self.assertTrue(second["already_applied"])
            self.assertEqual((Path(directory) / path).read_text(encoding="utf-8"), "<h1>Après</h1>")
            with self.assertRaises(agents.ToolError):
                asyncio.run(frontend_edit.__wrapped__(context, f"{MOTION_ZONE}/motion.css", "a", "b"))

    def test_read_refuses_secret_and_binary_content(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = FakeContext(root)
            secret_path = root / "secret.txt"
            secret_path.write_text("token = '" + "x" * 24 + "'", encoding="utf-8")
            with self.assertRaises(agents.ToolError):
                asyncio.run(read_project_file.__wrapped__(context, "secret.txt"))
            (root / "binary.dat").write_bytes(b"\xff\xfe\x00")
            with self.assertRaises(agents.ToolError):
                asyncio.run(read_project_file.__wrapped__(context, "binary.dat"))
            (root / "capture.jpg").write_text("texte déguisé", encoding="utf-8")
            with self.assertRaises(agents.ToolError):
                asyncio.run(read_project_file.__wrapped__(context, "capture.jpg"))

    def test_read_windows_are_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            context = FakeContext(root)
            (root / "long.txt").write_text("0123456789" * 20, encoding="utf-8")
            first = asyncio.run(read_project_file.__wrapped__(context, "long.txt", 0, 25))
            second = asyncio.run(read_project_file.__wrapped__(context, "long.txt", 25, 25))
            self.assertEqual(first["content"], "0123456789" * 2 + "01234")
            self.assertTrue(first["truncated"])
            self.assertEqual(first["next_offset"], 25)
            self.assertEqual(second["content"], "5678901234" * 2 + "56789")
            self.assertEqual(second["offset"], 25)
            with self.assertRaises(agents.ToolError):
                asyncio.run(read_project_file.__wrapped__(context, "long.txt", 0, 40_000))

    def test_director_tools_are_bounded_and_checked(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            context = FakeContext(Path(directory))
            written = asyncio.run(director_write.__wrapped__(context, "index.html", "<h1>Intégration</h1>"))
            self.assertTrue(written["changed"])
            edited = asyncio.run(director_edit.__wrapped__(context, "index.html", "Intégration", "Validée"))
            self.assertTrue(edited["changed"])
            read = asyncio.run(director_read.__wrapped__(context, "index.html", 0, 100))
            self.assertIn("Validée", read["content"])
            command = asyncio.run(run_director_command(context, "pwd"))
            self.assertEqual(command["exit_code"], 0)
            count = len(context.sandbox.commands)
            with self.assertRaises(agents.ToolError):
                asyncio.run(run_director_command(context, "ngrok http 8000"))
            self.assertEqual(len(context.sandbox.commands), count)
            self.assertEqual(director_bash.name, "director_bash")

    def test_zone_command_executes_only_after_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            context = FakeContext(Path(directory))
            (Path(directory) / FRONTEND_ZONE).mkdir(parents=True)
            result = asyncio.run(run_zone_command(context, FRONTEND_ZONE, "pwd"))
            self.assertEqual(result["exit_code"], 0)
            self.assertIn(FRONTEND_ZONE, result["stdout"])
            count = len(context.sandbox.commands)
            with self.assertRaises(agents.ToolError):
                asyncio.run(run_zone_command(context, FRONTEND_ZONE, "git push"))
            self.assertEqual(len(context.sandbox.commands), count)

    def test_qa_without_playwright_returns_not_executed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            context = FakeContext(Path(directory))
            result = asyncio.run(qa_run.__wrapped__(context, "http://127.0.0.1:9000", "avant"))
            self.assertEqual(result["exit_code"], 78)
            self.assertEqual(result["result"]["status"], "not_executed")
            self.assertTrue((Path(directory) / QA_ZONE / "runner.py").exists())
            self.assertIn("aucune installation automatique", result["result"]["reason"])

    def test_qa_rejects_public_url_before_execution(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            context = FakeContext(Path(directory))
            with self.assertRaises(agents.ToolError):
                asyncio.run(qa_run.__wrapped__(context, "https://example.com", "avant"))
            self.assertEqual(context.sandbox.commands, [])


class ScriptedDelegationTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_sdk_subagent_delegation(self) -> None:
        test_agent = web_studio.build_agent(
            environment=agents.NoSandbox(),
            connectors=[],
            include_skills=False,
            subagent_sandbox_access="none",
        )
        scripted = agents.testing.ScriptedModel(
            [
                agents.testing.run_typescript(
                    "return await tools.agents.spawn({name: 'ux-test', message: 'Produis le rapport UX de test.', config_name: 'ux-strategist'});"
                ),
                agents.testing.reply("Rapport UX de test."),
                agents.testing.reply("Rapport UX de test."),
                agents.testing.reply("Rapport UX de test."),
            ]
        )
        session = await test_agent.override(model=scripted).start_session()
        try:
            state = await session.run("Délègue le rapport UX de test.")
            self.assertIsInstance(state, agents.Completed, state)
            children = await session.subagents()
            self.assertEqual(len(children), 1)

            async def wait_for_child() -> object:
                async for event in children[0].iter_events():
                    if isinstance(event, agents.TurnEnded):
                        return event.state

            child_state = await asyncio.wait_for(wait_for_child(), timeout=10)
            self.assertIsInstance(child_state, agents.Completed, child_state)
            scripted.assert_consumed()
        finally:
            await session.cancel()

    async def test_generic_subagent_is_blocked(self) -> None:
        test_agent = web_studio.build_agent(
            environment=agents.NoSandbox(),
            connectors=[],
            include_skills=False,
            subagent_sandbox_access="none",
        )
        scripted = agents.testing.ScriptedModel(
            [
                agents.testing.run_typescript(
                    "return await tools.agents.spawn({name: 'generic-test', message: 'Tente une délégation générique.'});"
                ),
                agents.testing.reply("Délégation générique refusée."),
            ]
        )
        session = await test_agent.override(model=scripted).start_session()
        try:
            state = await session.run("Tente une délégation générique.")
            self.assertIsInstance(state, agents.Completed, state)
            self.assertEqual(await session.subagents(), [])
            scripted.assert_consumed()
        finally:
            await session.cancel()


if __name__ == "__main__":
    unittest.main()
