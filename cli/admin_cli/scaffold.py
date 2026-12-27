"""Scaffolds a new frontend module and registers it in the shell.

python admin.py module new reports --icon mdi-file-chart --order 5
  -> frontend/modules/m03-reports (@app/module-reports)
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from admin_cli.messages import MessageKey, t
from admin_cli.paths import ProjectPaths

# Words are separated by single hyphens, so that the id converts to a valid identifier
MODULE_ID = re.compile(r"^(?=.{2,41}$)[a-z][a-z0-9]*(-[a-z][a-z0-9]*)*$")
ICON = re.compile(r"^mdi-[a-z0-9-]+$")
FOLDER = re.compile(r"^m(\d{2})-(.+)$")
TEMPLATE = "m00-dashboard"  # tooling versions are copied from this module
IMPORT_MARKER = "// @module-imports"
LIST_MARKER = "  // @module-list"
# Cannot be used as import names in modules.ts
RESERVED = frozenset(
    "await break case catch class const continue debugger default delete do else enum export extends false finally "
    "for function if implements import in instanceof interface let modules new null package private protected "
    "public return static super switch this throw true try typeof var void while with yield".split()  # noqa: SIM905
)


class ScaffoldError(ValueError):
    pass


@dataclass(frozen=True)
class CreatedModule:
    folder: Path
    package: str
    order: int


def create_module(
    paths: ProjectPaths, module_id: str, icon: str = "mdi-puzzle-outline", order: int | None = None
) -> CreatedModule:
    if not MODULE_ID.match(module_id):
        raise ScaffoldError(
            "Ungültige Modul-ID: Kleinbuchstaben, Ziffern, Bindestriche; 2-41 Zeichen, Beginn mit Buchstabe"
        )
    if not ICON.match(icon):
        raise ScaffoldError(t(MessageKey.INVALID_ICON))

    modules_dir = paths.root / "frontend" / "modules"
    shell_dir = paths.root / "frontend" / "app"
    registry_path = shell_dir / "src" / "modules.ts"
    registry = registry_path.read_text(encoding="utf-8")
    if IMPORT_MARKER not in registry or LIST_MARKER not in registry:
        raise ScaffoldError(f"Markierungen fehlen in {registry_path.relative_to(paths.root)}")

    existing = {
        m.group(2): int(m.group(1)) for d in modules_dir.iterdir() if d.is_dir() and (m := FOLDER.match(d.name))
    }
    if module_id in existing:
        raise ScaffoldError(f"Modul »{module_id}« existiert bereits")
    number = max(existing.values(), default=-1) + 1
    order = number if order is None else order

    folder = modules_dir / f"m{number:02d}-{module_id}"
    package = f"@app/module-{module_id}"
    camel = re.sub(r"-([a-z])", lambda m: m.group(1).upper(), module_id)
    pascal = camel[0].upper() + camel[1:]
    title = " ".join(w.capitalize() for w in module_id.split("-"))
    if camel in RESERVED or re.search(rf"^import {camel} from ", registry, re.MULTILINE):
        raise ScaffoldError(f"Modul-ID »{module_id}« ergibt den bereits belegten Namen »{camel}«")

    template_dir = modules_dir / TEMPLATE
    template = json.loads((template_dir / "package.json").read_text(encoding="utf-8"))
    package_json = {
        **template,
        "name": package,
        "dependencies": {
            "@app/components": "workspace:*",
            "@app/core": "workspace:*",
            "vue-i18n": template["dependencies"]["vue-i18n"],
            "vue-router": template["dependencies"]["vue-router"],
        },
    }

    files = {
        "package.json": json.dumps(package_json, indent=2, ensure_ascii=False) + "\n",
        "tsconfig.json": (template_dir / "tsconfig.json").read_text(encoding="utf-8"),
        "vite.config.ts": (
            "import { createLibConfig } from '@app/tooling/vite-lib'\n\n"
            f"export default createLibConfig(import.meta.dirname, 'Module{pascal}')\n"
        ),
        "src/env.d.ts": '/// <reference types="vite/client" />\n',
        "src/locales.ts": (
            f"const de = {{ title: '{title}', hello: 'Neues Modul «{{id}}» ist bereit.' }}\n\n"
            f"const en: typeof de = {{ title: '{title}', hello: 'New module \"{{id}}\" is ready.' }}\n\n"
            "export default { de, en }\n"
        ),
        "src/index.ts": f"""import {{ defineAppModule }} from '@app/core'
import messages from './locales'

export default defineAppModule({{
  id: '{module_id}',
  order: {order},
  titleKey: '{module_id}.title',
  icon: '{icon}',
  messages,
  routes: [{{ path: '', name: '{module_id}', component: () => import('./views/{pascal}View.vue') }}],
}})
""",
        f"src/views/{pascal}View.vue": f"""<script setup lang="ts">
import {{ useI18n }} from 'vue-i18n'

const {{ t }} = useI18n()
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <h1 class="text-headline-small mb-4">{{{{ t('{module_id}.title') }}}}</h1>
    <v-card border flat>
      <v-card-text>{{{{ t('{module_id}.hello', {{ id: '{module_id}' }}) }}}}</v-card-text>
    </v-card>
  </v-container>
</template>
""",
        "test/module.test.ts": f"""import {{ describe, expect, it }} from 'vitest'
import mod from '../src'

describe('{module_id} module', () => {{
  it('exposes a valid module definition', () => {{
    expect(mod.id).toBe('{module_id}')
    expect(mod.routes.length).toBeGreaterThan(0)
    expect(mod.messages?.de).toHaveProperty('title')
  }})
}})
""",
    }
    for relative, content in files.items():
        target = folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="\n") as handle:  # never overwrite
            handle.write(content)

    # Register in the shell: workspace dependency + module registry
    shell_package_path = shell_dir / "package.json"
    shell_package = json.loads(shell_package_path.read_text(encoding="utf-8"))
    shell_package["dependencies"][package] = "workspace:*"
    shell_package["dependencies"] = dict(sorted(shell_package["dependencies"].items()))
    shell_package_path.write_text(json.dumps(shell_package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    registry = registry.replace(IMPORT_MARKER, f"import {camel} from '{package}'\n{IMPORT_MARKER}", 1)
    registry = registry.replace(LIST_MARKER, f"  {camel},\n{LIST_MARKER}", 1)
    registry_path.write_text(registry, encoding="utf-8")
    return CreatedModule(folder, package, order)
