"""Exceções de domínio e códigos de saída padronizados do GameForge."""

from __future__ import annotations

EXIT_OK = 0
EXIT_USER_ERROR = 1
EXIT_IO_ERROR = 2
EXIT_ENV_ERROR = 3


class GameForgeError(Exception):
    """Erro base amigável do GameForge, sempre com mensagem clara e sugestão de ação."""

    exit_code: int = EXIT_USER_ERROR

    def __init__(self, message: str, *, suggestion: str | None = None, exit_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.suggestion = suggestion
        if exit_code is not None:
            self.exit_code = exit_code

    def format_human(self) -> str:
        if self.suggestion:
            return f"ERRO: {self.message}\nComo resolver: {self.suggestion}"
        return f"ERRO: {self.message}"


class ProjectNotFoundError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class ProjectAlreadyExistsError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class CorruptedStateError(GameForgeError):
    exit_code = EXIT_USER_ERROR

    def __init__(
        self,
        message: str,
        *,
        latest_valid_checkpoint: str | None = None,
        suggestion: str | None = None,
    ) -> None:
        self.latest_valid_checkpoint = latest_valid_checkpoint
        if suggestion is None:
            if latest_valid_checkpoint:
                suggestion = f"Execute `gameforge rollback {latest_valid_checkpoint}` para restaurar o último checkpoint válido."
            else:
                suggestion = "Verifique o arquivo `.gameforge/state.json` manualmente; não há checkpoints válidos disponíveis para restauração."
        super().__init__(message, suggestion=suggestion, exit_code=EXIT_USER_ERROR)


class CheckpointNotFoundError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class InvalidPhaseError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class TemplateNotFoundError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class ArtifactAlreadyExistsError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class InvalidArtifactTypeError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class SkillInstallConflictError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class UnknownTargetEngineError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class EngineNotConfiguredError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class UnknownEngineProfileError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class EngineCommandError(GameForgeError):
    exit_code = EXIT_IO_ERROR


class PhaseGateBlockedError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class FeatureQueueError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class ScaffoldConflictError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class AssetPresetNotFoundError(GameForgeError):
    exit_code = EXIT_USER_ERROR


class GameForgeIOError(GameForgeError):
    exit_code = EXIT_IO_ERROR


class PathSecurityError(GameForgeIOError):
    exit_code = EXIT_IO_ERROR


class EnvironmentRuntimeError(GameForgeError):
    exit_code = EXIT_ENV_ERROR
