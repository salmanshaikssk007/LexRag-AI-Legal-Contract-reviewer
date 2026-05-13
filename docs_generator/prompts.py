from textwrap import dedent
from langchain_core.prompts import PromptTemplate


# ── Contract generation ───────────────────────────────────────────────────────

CONTRACT_GENERATION_PROMPT = PromptTemplate(
    input_variables=[
        "company_name",
        "employee_name",
        "role",
        "salary",
        "risk_clauses",
    ],
    template=dedent("""
        Generate a realistic employment agreement between:
        - Company:  {company_name}
        - Employee: {employee_name}
        - Role:     {role}
        - Salary:   {salary}

        The contract must include these numbered sections:
        1. Parties and Effective Date
        2. Position and Duties
        3. Compensation
        4. Confidentiality and Non-Disclosure
        5. Intellectual Property Assignment
        6. Non-Compete
        7. Termination
        8. Arbitration
        9. Governing Law

        Embed these specific high-risk clauses: {risk_clauses}

        Write in authentic legal language with specific dates, dollar amounts,
        and clause numbers. Minimum 800 words.

        After the contract text, append a JSON block in this exact format:
        ---METADATA---
        {{
            "company_name": "{company_name}",
            "employee_name": "{employee_name}",
            "role": "{role}",
            "sections_found": ["list", "of", "section", "headers"],
            "risk_clauses": ["list", "of", "risk", "clauses", "embedded"],
            "word_count": 1200
        }}
    """),
)


# ── Evaluation / grading ──────────────────────────────────────────────────────

EVAL_PROMPT = PromptTemplate(
    input_variables=[
        "task_description",
        "prompt_inputs",
        "output",
        "solution_criteria",
        "extra_criteria_section",
    ],
    template=dedent("""
        Evaluate this AI-generated contract with EXTREME RIGOR.

        Task: {task_description}

        Inputs used: {prompt_inputs}

        Contract output:
        {output}

        Evaluation criteria:
        {solution_criteria}

        {extra_criteria_section}

        Scoring:
        1-3: Fails mandatory requirements
        4-6: Meets mandatory but has significant gaps
        7-8: Meets most criteria with minor issues
        9-10: Meets all criteria fully

        Respond ONLY with valid JSON:
        {{
            "strengths": ["strength 1", "strength 2"],
            "weaknesses": ["weakness 1", "weakness 2"],
            "reasoning": "concise explanation",
            "score": 8
        }}
    """),
)


# ── Test case generation (used internally by PromptEvaluator) ─────────────────

TEST_CASE_PROMPT = PromptTemplate(
    input_variables=["idea", "allowed_keys", "prompt_inputs_spec"],
    template=dedent("""
        Generate a single test case for this idea: {idea}

        The test case must use ONLY these input keys: {allowed_keys}
        Input descriptions: {prompt_inputs_spec}

        Respond ONLY with valid JSON:
        {{
            "prompt_inputs": {{
                "company_name": "example value",
                "employee_name": "example value",
                "role": "example value",
                "salary": "example value",
                "risk_clauses": "example value"
            }},
            "solution_criteria": ["criterion 1", "criterion 2"]
        }}
    """),
)


# ── Idea generation (used internally by PromptEvaluator) ─────────────────────

IDEAS_PROMPT = PromptTemplate(
    input_variables=["task_description", "num_cases"],
    template=dedent("""
        Generate {num_cases} unique, diverse ideas for testing this task:
        {task_description}

        Each idea = a distinct contract scenario (different industry,
        risk profile, seniority level, clause combination).

        Respond ONLY with a JSON array of strings:
        ["idea 1", "idea 2", "idea 3"]
    """),
)