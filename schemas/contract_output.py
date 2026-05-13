from pydantic import BaseModel, Field,  field_validator

class ContractOutput(BaseModel):
    "Validates the output of generated contract document"
    compnay_name: str = Field(description="Name of the company")
    employee_name: str = Field(description="Name of the employee")
    role:str = Field(description="Role of the employee in the company")
    full_text:str = Field(description="Full text of the generated contract")
    sections_found: list[str] = Field(description="sections headers detected in the generated contract")
    risk_clauses: list[str] = Field(description="High-risk claude uses embedded")
    word_count: int = Field(description="Total word count of the generated contract")

    @field_validator("word_count")
    @classmethod
    def must_be_long_enough(cls, v: int)->int:
        if v < 800:
            raise ValueError(f"Contract too short for RAG testing ; {v} words found, at least 800 expected")
        return v
    
    @field_validator("sections_found")
    @classmethod
    def must_have_enough_sections(cls,v: list[str])->list[str]:
        if len(v) < 5:
            raise ValueError(f"Contract too short for RAG testing ; only {len(v)} sections found, at least 5 expected")
        return v
    
    