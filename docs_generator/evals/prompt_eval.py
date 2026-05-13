import json
import concurrent.futures
from statistics import mean

from langchain_core.output_parsers import JsonOutputParser

from config import ModelRegistry
from schemas import EvalOutput
from docs_generator.prompts import EVAL_PROMPT, TEST_CASE_PROMPT, IDEAS_PROMPT


class PromptEvaluator:
    """
    Orchestrates dataset generation and prompt evaluation.

    Responsibilities:
    - Generate diverse test cases for a given task
    - Run the prompt under test against each case
    - Grade each output using the reasoning model
    - Aggregate and persist results

    Does NOT own: model config (config.py), schemas (schemas/), prompts (prompts.py)
    """

    def __init__(
        self,
        env: str = "development",
        max_concurrent_tasks: int = 3,
    ):
        self.env = env
        self.max_concurrent_tasks = max_concurrent_tasks
        self.parser = JsonOutputParser()

        # Models are fetched lazily via registry — temperature comes from TASK_DEFAULTS
        # Override at the call site if a specific task needs different behaviour
        self._extraction_model = None
        self._reasoning_model  = None

    # ── Lazy model accessors 
    # Models are created once and reused. Avoids re-initialising on every call.

    @property
    def extraction_model(self):
        if self._extraction_model is None:
            self._extraction_model = ModelRegistry.get_model(self.env, "extraction")
        return self._extraction_model

    @property
    def reasoning_model(self):
        if self._reasoning_model is None:
            self._reasoning_model = ModelRegistry.get_model(self.env, "reasoning")
        return self._reasoning_model

    # ── Internal invoke helper 

    def _invoke(self, model, prompt_template, variables: dict) -> dict:
        chain = prompt_template | model | self.parser
        return chain.invoke(variables)

    # ── Test case generation 

    def generate_test_case(self, idea: str, prompt_inputs_spec: dict) -> dict:
        result = self._invoke(
            self.extraction_model,
            TEST_CASE_PROMPT,
            {
                "idea": idea,
                "allowed_keys": str(list(prompt_inputs_spec.keys())),
                "prompt_inputs_spec": str(prompt_inputs_spec),
            },
        )
        result["scenario"] = idea
        return result

    def generate_dataset(
        self,
        task_description: str,
        prompt_inputs_spec: dict,
        num_cases: int = 3,
        output_file: str = "dataset.json",
    ) -> list:
        ideas = self._invoke(
            self.extraction_model,
            IDEAS_PROMPT,
            {"task_description": task_description, "num_cases": num_cases},
        )

        dataset = []
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=self.max_concurrent_tasks
        ) as executor:
            futures = {
                executor.submit(self.generate_test_case, idea, prompt_inputs_spec): idea
                for idea in ideas
            }
            for future in concurrent.futures.as_completed(futures):
                try:
                    dataset.append(future.result())
                except Exception as e:
                    print(f"Test case generation failed: {e}")

        with open(output_file, "w") as f:
            json.dump(dataset, f, indent=2)

        print(f"Dataset saved → {output_file} ({len(dataset)} cases)")
        return dataset

    # ── Grading 

    def grade_output(
        self,
        test_case: dict,
        output: str,
        extra_criteria: str = "",
    ) -> EvalOutput:
        extra_section = ""
        if extra_criteria:
            extra_section = f"MANDATORY — any violation = score 3 or lower:\n{extra_criteria}"

        raw = self._invoke(
            self.reasoning_model,
            EVAL_PROMPT,
            {
                "task_description":    test_case.get("task_description", ""),
                "prompt_inputs":       json.dumps(test_case.get("prompt_inputs", {})),
                "output":              output,
                "solution_criteria":   "\n".join(test_case.get("solution_criteria", [])),
                "extra_criteria_section": extra_section,
            },
        )

        return EvalOutput(**raw)

    # ── Evaluation runner 

    def run_test_case(
        self,
        test_case: dict,
        run_prompt_function,
        extra_criteria: str = "",
    ) -> dict:
        output = run_prompt_function(test_case["prompt_inputs"])
        grade  = self.grade_output(test_case, output, extra_criteria)

        return {
            "output":     output,
            "test_case":  test_case,
            "score":      grade.score,
            "reasoning":  grade.reasoning,
            "strengths":  grade.strengths,
            "weaknesses": grade.weaknesses,
        }

    def run_evaluation(
        self,
        run_prompt_function,
        dataset_file: str,
        extra_criteria: str = "",
        json_output_file: str = "output.json",
    ) -> list:
        with open(dataset_file) as f:
            dataset = json.load(f)

        results = []
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=self.max_concurrent_tasks
        ) as executor:
            futures = {
                executor.submit(
                    self.run_test_case,
                    test_case,
                    run_prompt_function,
                    extra_criteria,
                ): test_case
                for test_case in dataset
            }
            for future in concurrent.futures.as_completed(futures):
                results.append(future.result())

        avg = mean([r["score"] for r in results])
        print(f"\nAverage score: {avg:.1f}/10")

        with open(json_output_file, "w") as f:
            json.dump(results, f, indent=2)

        return results