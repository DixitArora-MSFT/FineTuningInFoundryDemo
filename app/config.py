import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    project_endpoint: str = os.getenv("AZURE_AI_PROJECT_ENDPOINT", "").strip()
    base_deployment: str = os.getenv("BASE_MODEL_DEPLOYMENT", "gpt-4-1-mini-base")
    fine_tuned_deployment: str = os.getenv("FINE_TUNED_MODEL_DEPLOYMENT", "bfsi-disputes-ft")
    teacher_deployment: str = os.getenv("TEACHER_MODEL_DEPLOYMENT", "gpt-4-1-teacher")

    def require_project_endpoint(self) -> str:
        if not self.project_endpoint:
            raise RuntimeError(
                "AZURE_AI_PROJECT_ENDPOINT is required. "
                "Run '. .\\scripts\\load_azd_env.ps1' from the repository root."
            )
        return self.project_endpoint


settings = Settings()
