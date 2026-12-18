# Data Delta: `engine-adapter-advisor`

> Identificador: `004-engine-adapter-advisor`
> Data: `2026-12-17`

## 1. Extensão retrocompatível em `.gameforge/state.json`

```json
{
  "selected_engine": "web-html5",
  "engine_commands": {
    "setup": "npm install",
    "verify": "node --version && npm --version",
    "run": "npm run dev",
    "test": "npm test",
    "build": "npm run build && npm run package:desktop"
  }
}
```

## 2. Artefato gerado `docs/game/tech-stack.md`

Contém engine selecionada, justificativa do *Technical Director*, plataformas de exportação, comandos padronizados (`setup`, `verify`, `run`, `test`, `build`), notas de empacotamento desktop (quando `web-html5`) e instruções de instalação para o SO detectado. Registrado automaticamente em `state.artifacts["tech-stack"]`.
