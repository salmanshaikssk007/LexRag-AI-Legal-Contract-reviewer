import os

from config import ModelRegistry
from docs_generator.evals.prompt_eval import PromptEvaluator
from docs_generator.prompts import CONTRACT_GENERATION_PROMPT


ENV = "development"  # switch to "production" when ready
os.makedirs("docs", exist_ok=True)


def run_prompt(prompt_inputs: dict) -> str:
    """The prompt under test. Swap this out to test a different prompt."""
    model  = ModelRegistry.get_model(ENV, "reasoning")
    chain  = CONTRACT_GENERATION_PROMPT | model
    result = chain.invoke(prompt_inputs)
    return result.content


if __name__ == "__main__":
    evaluator = PromptEvaluator(env=ENV, max_concurrent_tasks=3)

    # Step 1 — generate test dataset
    evaluator.generate_dataset(
        task_description="""
            Generate a realistic employment contract between a fictional tech
            company and employee. Embed high-risk clauses that a contract
            reviewer AI should be able to detect and flag.
        """,
        prompt_inputs_spec={
            "company_name": "Name of the fictional tech company",
            "employee_name": "Name of the fictional employee",
            "role":          "Job title and seniority level",
            "salary":        "Annual salary in USD",
            "risk_clauses":  "Comma-separated list of risky clauses to embed",
        },
        num_cases=3,
        output_file="docs/dataset.json",
    )

    # Step 2 — evaluate
    evaluator.run_evaluation(
        run_prompt_function=run_prompt,
        dataset_file="docs/dataset.json",
        extra_criteria="""
            - Must contain at least 4 numbered sections
            - All specified risk clauses must be present and identifiable
            - Language must be formal legal English
            - Minimum 800 words
        """,
        json_output_file="docs/contract_eval_results.json",
    )