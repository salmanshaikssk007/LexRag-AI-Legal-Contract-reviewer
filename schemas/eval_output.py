from pydantic import BaseModel, Field, field_validator

class EvalOutput(BaseModel):
    """validates grader output for single test case """

    strengths: list[str] = Field(..., min_length=1, max_length=3)
    weaknesses: list[str] = Field(..., min_length=1, max_length=3)
    reasoning: str = Field(..., min_length=20, description="Detailed reasoning behind the grading")
    score: int = Field(..., description="Score between 1 and 10")

    @field_validator("score")
    @classmethod
    def score_in_range(cls, v: int) -> int:
        if not 1 <= v <= 10:
            raise ValueError(f"Score must be between 1 and 10, got {v}")
        return v