#!/usr/bin/env python3
"""Run every check in scripts/checks/ and print a bilingual report.

Exit codes: 0 — all checks passed, 1 — at least one check failed,
2 — the runner itself could not complete. The report header is printed by
`make check`, so the script starts with the check lines.
"""

from __future__ import annotations

import importlib
import os
import pkgutil
import re
import sys
import tempfile
from pathlib import Path

import checks
from messages import localize

MESSAGES = {
    "en": {
        "check_total": "Result: {passed}/{total}",
        "check_details": "Details for failed checks:",
        "check_crashed": "check {name} crashed: {exc}",
    },
    "ru": {
        "check_total": "Итог: {passed}/{total}",
        "check_details": "Полное описание непрошедших проверок:",
        "check_crashed": "проверка {name} упала: {exc}",
    },
}
t = localize(MESSAGES)

ROOT = Path(__file__).resolve().parent.parent


def _modules() -> list:
    found = []
    for module in pkgutil.iter_modules(checks.__path__, "checks."):
        if module.name.rsplit(".", 1)[-1].startswith("check_"):
            found.append(importlib.import_module(module.name))
    return sorted(found, key=lambda module: module.ORDER)


def main(argv: list[str]) -> int:
    if "--self-test" in argv:
        return _self_test()

    results = []
    for module in _modules():
        try:
            problems = module.run(ROOT)
        except Exception as exc:  # noqa: BLE001 - a crash must not look like a failed check
            print(t("check_crashed", name=module.__name__, exc=exc), file=sys.stderr)
            return 2
        results.append((module, problems))

    for module, problems in results:
        print(f"{'❌' if problems else '✅'} {module.t('title')}")
    passed = sum(1 for _, problems in results if not problems)
    print()
    print(t("check_total", passed=passed, total=len(results)))

    failed = [(module, problems) for module, problems in results if problems]
    if failed:
        print()
        print(t("check_details"))
        for module, problems in failed:
            print(f"❌ {module.t('title')}")
            for problem in problems:
                for line in problem.splitlines():
                    print(f"   {line}")
    return 0 if not failed else 1


def _self_test() -> int:
    """Check the parsers and the target checks on inline fixtures."""
    os.environ["UI_LANG"] = "en"
    from checks import _yaml, check_bindings, check_targets
    from matrix import expand
    from messages import SHARED, localize

    failures: list[str] = []
    # Every catalog entry must format: a {name} or {key} placeholder used to
    # collide with the localizer's own positional argument.
    catalogs = [(module.__name__, module.t, module.MESSAGES) for module in _modules()]
    catalogs.append(("messages.SHARED", localize(SHARED), SHARED))
    for label, translate, catalog in catalogs:
        for name, text in catalog["en"].items():
            fields = {field: "x" for field in re.findall(r"\{(\w+)", text)}
            try:
                translate(name, **fields)
            except Exception as exc:
                failures.append(f"{label}.{name} does not format: {exc}")

    good = """\
/ {
    behaviors {
        my: my { compatible = "zmk,behavior-macro"; #binding-cells = <0>; };
    };
    keymap {
        compatible = "zmk,keymap";
        base_layer {
            bindings = <&kp A &my>;
        };
    };
};
"""
    bad = """\
/ {
    keymap {
        compatible = "zmk,keymap";
        base_layer {
            bindings = <&kp A &nope &mo 7>;
        };
    };
};
"""
    layout = "/ { t: t { map = < RC(0,0) RC(0,1) >; }; };\n"
    yaml = "include:\n  - board: b\n    shield: s\n"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "config").mkdir()
        (root / "boards" / "shields" / "sofle_mod").mkdir(parents=True)
        (root / check_bindings.LAYOUT).write_text(layout, encoding="utf-8")
        keymap = root / check_bindings.KEYMAP

        keymap.write_text(good, encoding="utf-8")
        if check_bindings.run(root):
            failures.append(f"valid keymap reported problems: {check_bindings.run(root)}")

        keymap.write_text(bad, encoding="utf-8")
        problems = " ".join(check_bindings.run(root))
        for expected in ("&nope", "&mo", "base_layer", "line", "instead of"):
            if expected not in problems:
                failures.append(f"broken keymap missed {expected!r}: {problems}")

        sample = root / "sample.yaml"
        sample.write_text(yaml, encoding="utf-8")
        if _yaml.load(sample) != {"include": [{"board": "b", "shield": "s"}]}:
            failures.append(f"yaml reader returned {_yaml.load(sample)!r}")

        # Top-level board/shield lists expand to a cross product.
        sample.write_text("board: [a, b]\nshield: [s]\n", encoding="utf-8")
        if _yaml.load(sample) != {"board": ["a", "b"], "shield": ["s"]}:
            failures.append(f"inline lists returned {_yaml.load(sample)!r}")
        elif len(expand(_yaml.load(sample))) != 2:
            failures.append("inline lists did not expand to two targets")

    # A board-specific shield (boards/ and no generic overlay) and a duplicate name.
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "config").mkdir()
        (repo / "build.yaml").write_text(
            "include:\n  - board: other\n    shield: boardonly\n", encoding="utf-8"
        )
        for name, overlay in (("boardonly", "boards/nice_nano_v2.overlay"), ("generic", "generic.overlay")):
            folder = repo / "boards" / "shields" / name
            folder.mkdir(parents=True)
            (folder / "Kconfig.shield").write_text(
                f"config SHIELD_X\n    def_bool $(shields_list_contains,{name})\n",
                encoding="utf-8",
            )
            target = folder / overlay
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("", encoding="utf-8")
        (repo / "boards" / "shields" / "copy").mkdir()
        (repo / "boards" / "shields" / "copy" / "Kconfig.shield").write_text(
            "config SHIELD_Y\n    def_bool $(shields_list_contains,boardonly)\n",
            encoding="utf-8",
        )

        problems = " ".join(check_targets.run(repo))
        for expected in ("boardonly", "no boards/other", "declared in"):
            if expected not in problems:
                failures.append(f"target checks missed {expected!r}: {problems}")

    if failures:
        for failure in failures:
            print(f"❌ self-test: {failure}", file=sys.stderr)
        return 1
    print("✅ self-test")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
